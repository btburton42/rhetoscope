"""The snowflake reading: a headline as a point in parameter space.

Directive (2026-12-14): evaluate the headline as a whole; a sentence's
sentiment is a *variation of parameters*, the way word2vec meaning arises from
relationships between words. The deliverable is a canonical list of dimensions.

THE COUNT IS NOT FIXED A PRIORI. The operator's directive is explicit: five
would be nice but fewer or more is fine. So the method here is:

  1. extract a CANDIDATE set of dimensions, each traceable to a measured
     channel (VADER valence; intrinsic agent/obfuscation structure; intrinsic
     detail allocation; event-scale registers; distributional cohesion);
  2. measure them on live headlines and check which candidates carry
     INDEPENDENT variance (rank-correlation matrix, research/snowflake_redundancy.py);
  3. merge or drop what is redundant; whatever survives is canonical.

THE CANONICAL DIMENSIONS (revised 2026-12-14 after redundancy analysis on 239
live headlines; see research/snowflake-dimensions.md):

  1. VALENCE      0..1   VADER compound remapped (0.5 neutral). Provenance:
                        public lexicon, AUC 0.763 held-out SST-2, 0.889 on
                        contrast pairs. Independent of meaning_link (rho 0.08).
  2. AGENCY       0..1   responsibility recoverable from the sentence alone;
                        anchor-calibrated linear map over hedging +
                        obfuscation devices.
  3. FOCAL       -1..1   whose ordinary life the sentence spends words on:
                        sign = suspect/victim, magnitude = share of detail.
                        ABSORBS 'intimacy' — the two shared their underlying
                        quantity by construction (both from person-detail);
                        rho 0.83 on the live corpus confirmed the merge.
  4. PROMINENCE   0..1   event-scale register, ordinal tiers. PROVISIONAL:
                        only 19 crime-register headlines in the live corpus,
                        within-crime correlations unstable at that n.
  5. MEANING-LINK 0..1/None  mean pairwise cosine among content words (MiniLM).
                        The literal word2vec link: meaning from relations
                        between words. Exploratory; no validated framing link.

WHAT THIS MODULE DOES NOT SHIP
- No composite "racism score". The instrument measures structure; testing the
  perpetrator-race asymmetry is downstream research with labelled data.
- No cross-outlet comparison. One headline at a time.
"""
from __future__ import annotations

import math
import re
from dataclasses import asdict, dataclass, field

from .intrinsic import IntrinsicReading, read_headline

# ---------------------------------------------------------- VALENCE

_VADER_OBJ = None       # lazy singleton; vaderSentiment is an optional extra
_VADER_MISSING = False  # degraded mode: don't crash, don't invent


def _valence(text: str) -> float | None:
    """VADER compound remapped to 0..1. None when the extra is absent."""
    global _VADER_OBJ, _VADER_MISSING
    if _VADER_MISSING:
        return None
    if _VADER_OBJ is None:
        try:
            from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer
        except ImportError:
            _VADER_MISSING = True
            return None
        _VADER_OBJ = SentimentIntensityAnalyzer()
    return (_VADER_OBJ.polarity_scores(text)["compound"] + 1) / 2


# ---------------------------------------------------------- AGENCY

# Recoverability of responsibility, from the sentence alone.
# Anchor-calibrated linear model (pre-registered; no tuning after seeing data):
#   active, no devices .................. 0.98
#   hedged only ('suspected in') ........ 0.72   a named person is still there
#   one device (e.g. nominalization) .... 0.58
#   hedged + one device ................. 0.30
#   two devices (agentless passive) ...... 0.16   reader cannot recover the actor
#   three or more ....................... <=0.02
# A sigmoid was tried first and REJECTED on live output: it scored an agentless
# passive at 0.60, inverting the pre-registered ordering (active > hedged >
# agentless). The linear map keeps anchors inspectable by eye.
_AGENCY_BASE = 1.0
_AGENCY_HEDGE_POINTS = 1.0
_AGENCY_DEVICE_POINTS = 1.5   # per obfuscation device, capped at 3 devices
_AGENCY_PER_POINT = 0.28
_AGENCY_FLOOR = 0.02


def _agency(r: IntrinsicReading) -> float:
    points = (_AGENCY_HEDGE_POINTS * (1.0 if r.agent_hedged else 0.0)
              + _AGENCY_DEVICE_POINTS * min(r.obfuscation_index, 3))
    return max(_AGENCY_BASE - _AGENCY_PER_POINT * points, _AGENCY_FLOOR)


# ---------------------------------------------------------- INTIMACY / FOCAL

_INTIMACY_MAX_TERMS = 6  # ~ the most biographical terms a headline carries


def _intimacy(r: IntrinsicReading) -> float:
    return math.log1p(min(r.person_detail_words, _INTIMACY_MAX_TERMS)) / math.log1p(
        _INTIMACY_MAX_TERMS
    )


def _focal(r: IntrinsicReading) -> float:
    sign = {"suspect": 1.0, "victim": -1.0}.get(r.detail_subject, 0.0)
    return sign * r.person_share


# ---------------------------------------------------------- PROMINENCE

# Ordinal event-scale registers. A headline's tier is the highest tier whose
# marker it contains; anything unmarked is tier 0 (non-crime/baseline story).
_PROMINENCE_TIERS: tuple[re.Pattern, ...] = (
    re.compile(
        r"\b(mass (shooting|casualt\w*)|massacre|deadliest|rampage|"
        r"kills? \d|slays? \d)\b",
        re.I,
    ),                                        # tier 4: mass casualty
    re.compile(
        r"\bterror\w*|bombing|bombed|pipe bomb|school shooting|"
        r"hate crime|war crimes?\b",
        re.I,
    ),                                        # tier 3: attack register
    re.compile(
        r"\b(shooting|shot|stabbing|stabbed|killed|slain|murdered|"
        r"beaten|attack|assault)\b",
        re.I,
    ),                                        # tier 2: violent event
    re.compile(
        r"\b(arrested|charged|convicted|sentenced|indicted|"
        r"investigation|probe|raid|fire|crash)\b",
        re.I,
    ),                                        # tier 1: routine criminal/legal
)


def _prominence(text: str) -> float:
    for rank in range(len(_PROMINENCE_TIERS) - 1, -1, -1):
        if _PROMINENCE_TIERS[rank].search(text):
            return (rank + 1) / len(_PROMINENCE_TIERS)
    return 0.0


# ---------------------------------------------------------- MEANING-LINK

_STOP = {
    "the", "and", "for", "was", "were", "with", "that", "this", "from",
    "his", "her", "their", "its", "after", "into", "over", "amid", "who",
    "what", "when", "how", "why", "new", "says", "said", "say", "in", "on",
    "at", "of", "to", "a", "an", "as", "by", "is", "are", "be", "been",
}


def _content_words(text: str) -> list[str]:
    return [
        w for w in re.findall(r"[a-zA-Z][a-zA-Z'-]*", text.lower())
        if len(w) >= 3 and w not in _STOP
    ]


def meaning_link(text: str, model=None) -> float | None:
    """Mean pairwise cosine among content words. None if not computable.

    Returns None (never a fake 0) when the embedding stack is absent or the
    sentence has fewer than two content words — silence beats invention.
    """
    if model is None:
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError:
            return None
        model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
    words = _content_words(text)
    if len(words) < 2:
        return None
    import numpy as np

    E = model.encode(words, normalize_embeddings=True, show_progress_bar=False)
    n = E.shape[0]
    sim = E @ E.T
    return float((sim.sum() - n) / (n * (n - 1)))  # mean of off-diagonal


# ---------------------------------------------------------- the reading

@dataclass(frozen=True)
class Snowflake:
    text: str
    valence: float | None
    agency: float
    focal: float
    prominence: float
    meaning_link: float | None
    n_words: int
    reading: IntrinsicReading = field(repr=False, default=None)

    # NOTE: 'intimacy' is intentionally absent — absorbed into focal per the
    # redundancy analysis. Raw detail volume remains available at
    # self.reading.person_detail_words.

    def as_dict(self) -> dict:
        d = {k: v for k, v in asdict(self).items() if k != "reading"}
        d["reading"] = self.reading.as_dict() if self.reading else None
        return d

    def card(self, width: int = 40) -> str:
        def bar(x: float) -> str:
            filled = round(max(0.0, min(1.0, x)) * width)
            return "█" * filled + "·" * (width - filled)

        mid = width // 2
        f = self.focal
        fbar = (
            "·" * (mid - round(max(f, 0) * mid))
            + "█" * round(abs(f) * mid)
            + "·" * (mid - round(max(-f, 0) * mid))
        )
        val = "  n/a" if self.valence is None else f"{self.valence:5.2f}"
        vbar = " " * width if self.valence is None else bar(self.valence)
        lines = [
            f'"{self.text}"',
            f"valence    {val} |{vbar}|",
            f"agency     {self.agency:5.2f} |{bar(self.agency)}|",
            f"focal     {self.focal:+5.2f} |{fbar}|",
            f"prominence {self.prominence:5.2f} |{bar(self.prominence)}|",
        ]
        ml = "  n/a (stack absent / <2 content words)" if self.meaning_link is None \
            else f"{self.meaning_link:5.2f} |{bar(self.meaning_link)}|"
        lines.append(f"meaning    {ml}")
        return "\n".join(lines)


def read_snowflake(text: str, model=None, embed: bool = True) -> Snowflake:
    """One headline -> one point in parameter space. Nothing else is consulted."""
    r = read_headline(text)
    ml = meaning_link(text, model) if embed else None
    return Snowflake(
        text=text,
        valence=_valence(text),
        agency=_agency(r),
        focal=_focal(r),
        prominence=_prominence(text),
        meaning_link=ml,
        n_words=len(text.split()),
        reading=r,
    )
