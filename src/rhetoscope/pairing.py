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


def pair_headlines(
    headlines: list[Headline],
    min_overlap: float = 0.34,
    window_hours: int = 36,
) -> list[Pair]:
    """All cross-outlet same-event candidate pairs, sorted by overlap desc."""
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
