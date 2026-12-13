"""Pair headlines across outlets by same-event heuristic (DESIGN.md §7, §8).

Confidence is published, not assumed: `title_overlap` is a token Jaccard
over content words, and the false-pair rate of this heuristic must be
measured before pairing-derived claims ship (research/notes.md §7).
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from datetime import datetime, timedelta

from .ingest import Headline

STOPWORDS = frozenset(
    """a an the and or but if of to in on at for from with by as is are was were be been
    being this that these those it its his her their they them he she we you i what who
    whom which when where why how about after before over under into out up down not no
    say says said new news report reports according top latest more most than then there
    here also just one two three""".split()
)

_WORD = re.compile(r"[a-z0-9']+")
_QUOTES = str.maketrans({"\u2018": "", "\u2019": "", "\u201c": "", "\u201d": "", '"': ""})


def tokenize(title: str) -> frozenset[str]:
    low = title.lower().translate(_QUOTES)
    return frozenset(t for t in _WORD.findall(low) if t not in STOPWORDS and len(t) > 1)


def title_overlap(a: str, b: str) -> float:
    """Token Jaccard over content words; 0 when either side is empty."""
    ta, tb = tokenize(a), tokenize(b)
    if not ta or not tb:
        return 0.0
    return len(ta & tb) / len(ta | tb)


@dataclass(frozen=True)
class Pair:
    a: Headline
    b: Headline
    overlap: float
    shared: int = 0


@dataclass(frozen=True)
class Entities:
    """Framing-invariant keys for same-event matching."""

    places: frozenset[str]          # all gazetteer hits (geo + venue)
    numbers: frozenset[str]
    proper: frozenset[str]
    venues: frozenset[str] = frozenset()   # discriminative subset of places

    def keys(self, min_number_len: int = 1) -> frozenset[str]:
        nums = frozenset(n for n in self.numbers if len(n) >= min_number_len)
        return (
            frozenset(f"p:{x}" for x in self.places)
            | frozenset(f"n:{x}" for x in nums)
            | frozenset(f"r:{x}" for x in self.proper)
            | frozenset(f"v:{x}" for x in self.venues)
        )


# A deliberately small gazetteer of high-frequency US/crime-adjacent place
# names. Not an NER system: a word list whose recall is measured, not assumed.
# Gazetteer split by discriminative power. A city/state/country is far too
# coarse to identify an event (two unrelated stories share "Michigan"); a
# specific venue is not. Only venue keys may match on their own.
_GEO = frozenset(
    """milwaukee chicago york nyc california texas florida michigan iowa ohio
    georgia arizona nevada boston philadelphia houston dallas seattle portland
    denver atlanta miami detroit cleveland baltimore memphis nashville orlando
    tampa pittsburgh cincinnati kansas louisiana alabama mississippi arkansas
    oklahoma oregon washington virginia carolina dakota canada mexico israel
    gaza ukraine russia china india iran iraq pakistan afghanistan syria lebanon
    serbia france germany britain europe africa asia""".split()
)

_VENUE = frozenset(
    """mosque church school synagogue temple cathedral campus stadium arena
    airport subway pentagon congress capitol parliament courthouse prison jail
    hospital university college factory refinery plant""".split()
)

_PLACES = _GEO | _VENUE

# Demonyms and nationality adjectives are as coarse as bare geography: two
# unrelated stories are both "Israeli". They may contribute but never carry a
# pair alone (see the evidence tiers in pair_by_entities).
_DEMONYM = frozenset(
    """israeli palestinian american british french german russian chinese indian
    iranian iraqi afghan pakistani syrian lebanese serbian ukrainian european
    african asian mexican canadian australian italian spanish japanese korean
    muslim christian jewish catholic""".split()
)

# Multi-word gazetteer entries that must match as a phrase, never as a bare
# word ("new" alone is not a place).
_PLACE_PHRASES = ("new york", "white house", "supreme court", "united states")

_NUM = re.compile(r"\b\d{1,4}\b")
_CAP = re.compile(r"\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b")

# Capitalized words that are sentence-initial or generic, never proper nouns
# for matching purposes. "One" is the notorious one: capital-O as the first
# word of count headlines ("One killed in...") and would otherwise become a
# shared key between unrelated stories.
_CAP_STOP = frozenset(
    """a an the this that these those it he she they we you i what who how why when
    where one two three four five six seven eight nine ten new here there his her
    their our your my its after before despite amid as at in on for from with and
    but or if police officials authorities report reports update live video watch
    opinion analysis review photos podcast mother father day week year""".split()
)


def _gaz_hits(title_low: str, words: frozenset[str]) -> frozenset[str]:
    """Gazetteer hits allowing common derivational suffixes (Serbia/Serbian)."""
    out = set()
    for w in words:
        if re.search(rf"(?<![a-z]){w}(?:n|ns|s|an|ese|ian)?(?![a-z])", title_low):
            out.add(w)
    return frozenset(out)


def extract_entities(title: str) -> Entities:
    low = title.lower()
    places = set(_gaz_hits(low, _PLACES))
    places |= {p for p in _PLACE_PHRASES if p in low}
    venues = _gaz_hits(low, _VENUE)
    numbers = frozenset(_NUM.findall(title))

    proper: set[str] = set()
    for m in _CAP.finditer(title):
        span = m.group(0)
        # emit each capitalized word separately so morphological variants
        # ("Serbian" vs "Serbia") share a key; drop generic words entirely
        for word in span.lower().split():
            if word in _CAP_STOP or word in _PLACES or word in _DEMONYM:
                continue
            if len(word) > 2:
                proper.add(word)
        # demonyms are tracked separately: they are evidence, never a sole key
        for word in span.lower().split():
            if word in _DEMONYM:
                proper.add(f"~{word}")

    return Entities(
        places=frozenset(places), numbers=numbers, proper=frozenset(proper), venues=venues
    )


def pair_by_entities(
    headlines: list[Headline],
    min_shared: int = 1,
    window_hours: int = 36,
) -> list[Pair]:
    """Pair cross-outlet headlines sharing framing-invariant keys.

    Guard against the classic false positive (shared city + coincidental
    digit, e.g. a mosque shooting vs a basketball score): a numeric-only or
    place-only match with no proper-noun support does not pair unless the
    overlap is at least two keys.
    """
    ents = [(h, extract_entities(h.title)) for h in headlines]
    pairs: list[Pair] = []
    seen: set[tuple[str, str]] = set()
    for i, (a, ea) in enumerate(ents):
        for b, eb in ents[i + 1 :]:
            if a.outlet == b.outlet:
                continue
            lo, hi = (a.id, b.id) if a.id <= b.id else (b.id, a.id)
            key = (lo, hi)
            if key in seen:
                continue
            if a.published and b.published:
                if abs(a.published - b.published) > timedelta(hours=window_hours):
                    continue
            shared_keys = ea.keys() & eb.keys()
            n_shared = len(shared_keys)
            if n_shared < min_shared:
                continue
            # Evidence tiers, calibrated against hand-labeled pairs
            # (tests/test_pairing_precision.py):
            #  - venue ("mosque") or proper noun ("milwaukee islamic") can carry a pair
            #  - bare geography ("michigan") cannot: two unrelated stories share it
            #  - geography + >=2 shared content words can: same place *and*
            #    overlapping substance. This is what rescues a true pair where
            #    outlets picked different venue words ("mosque" vs "Islamic center").
            #  - numbers alone never can.
            has_strong = any(
                k.startswith(("v:", "r:")) and not k.startswith("r:~") for k in shared_keys
            )
            geo_plus_substance = (
                any(k.startswith("p:") for k in shared_keys)
                and len(tokenize(a.title) & tokenize(b.title)) >= 2
            )
            if not (has_strong or geo_plus_substance):
                continue
            seen.add(key)
            pairs.append(
                Pair(a=a, b=b, overlap=title_overlap(a.title, b.title), shared=n_shared)
            )
    pairs.sort(key=lambda p: (p.shared, p.overlap), reverse=True)
    return pairs


def pair_headlines(
    headlines: list[Headline],
    min_overlap: float = 0.34,
    window_hours: int = 36,
    strategy: str = "tokens",
    min_shared: int = 1,
) -> list[Pair]:
    """Dispatch to the token or entity pairing strategy."""
    if strategy == "entities":
        return pair_by_entities(headlines, min_shared=min_shared, window_hours=window_hours)
    if strategy != "tokens":
        raise ValueError(f"unknown pairing strategy: {strategy!r}")
    return _pair_by_tokens(headlines, min_overlap=min_overlap, window_hours=window_hours)


def _pair_by_tokens(
    headlines: list[Headline],
    min_overlap: float = 0.34,
    window_hours: int = 36,
) -> list[Pair]:
    """Legacy token-Jaccard pairing. Fails when framing diverges by design."""
    pairs: list[Pair] = []
    seen: set[tuple[str, str]] = set()
    for i, a in enumerate(headlines):
        for b in headlines[i + 1 :]:
            if a.outlet == b.outlet:
                continue
            lo, hi = (a.id, b.id) if a.id <= b.id else (b.id, a.id)
            key: tuple[str, str] = (lo, hi)
            if key in seen:
                continue
            if a.published and b.published:
                if abs((a.published - b.published)) > timedelta(hours=window_hours):
                    continue
            ov = title_overlap(a.title, b.title)
            if ov >= min_overlap:
                seen.add(key)
                pairs.append(Pair(a=a, b=b, overlap=ov))
    pairs.sort(key=lambda p: p.overlap, reverse=True)
    return pairs
