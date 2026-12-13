"""Headline scoring and paired deltas (DESIGN.md §4 metrics, §5 compare).

Design notes:
- agency_score: +1.0 agent_active, -0.5 agent_softening, -1.0 passive_event,
  None when no violence/agency clause is found. Softening is intermediate:
  the suspect is grammatically present but agency is hedged.
- inflection tolerance: verb entries stem-match inflected forms (documented
  crude suffix stripping) so 'investigate' matches lexicon 'investigates'.
- humanization_count: humanizing modifiers + individuating personal details.
  Every count is backed by the matched term list — nothing invented.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from .lexicon import Lexicon


def _verb_forms(entry: str) -> frozenset[str]:
    """Surface forms accepted for a single-word verb lexicon entry.

    Generated from the ENTRY (investigates → {investigates, investigate,
    investigated}), never from the headline word — so event nouns
    ('shooting', 'attack', 'killings') cannot surface-collide with verb
    entries the way naive stemming allows. Irregular pasts (shot, killed)
    are enumerated as their own lexicon entries instead.
    """
    base = entry
    stems = {base}
    if base.endswith("es") and len(base) > 4:
        stems.add(base[:-2])
    if base.endswith("s") and not base.endswith("ss") and len(base) > 3:
        stems.add(base[:-1])
    if base.endswith("ed") and len(base) > 4:
        stems.add(base[:-2])
    forms: set[str] = set()
    for stem in stems:
        forms |= {stem, stem + "s", stem + "es", stem + "ed"}
    return frozenset(forms)


@dataclass(frozen=True)
class HeadlineScore:
    text: str
    lexicon_version: int
    agency_class: str | None
    agency_score: float | None
    agency_hits: tuple[str, ...]
    passive_patterns: tuple[str, ...]
    humanization_count: int
    humanization_terms: tuple[str, ...]
    humanization_density: float
    valence_mean: float
    valence_terms: tuple[str, ...]

    @property
    def word_count(self) -> int:
        return len(self.text.split())


@dataclass(frozen=True)
class Comparison:
    a: HeadlineScore
    b: HeadlineScore
    humanization_delta: float
    humanization_ratio: float | None
    valence_delta: float
    agency_gap: float | None

    @property
    def headline_ratio_str(self) -> str | None:
        if self.humanization_ratio is None:
            return None
        return f"{self.humanization_ratio:.1f}×"


def _find_agency(text_lower: str, lex: Lexicon) -> tuple[str | None, list[str]]:
    """Return (class, hits) for the strongest agency signal found.

    Precedence: institutional > softening > active > passive-event. A
    softening pattern ('suspected in X', 'tied to X') outranks an event
    noun in the same headline: the suspect is grammatically a patient
    there, whatever the event is called.
    """
    hits_by_class: dict[str, list[str]] = {}
    for pattern in lex.institutional_passives:
        if pattern in text_lower:
            hits_by_class.setdefault("institutional", []).append(pattern)

    words = {w.strip(".,;:!?\"'()").lower() for w in text_lower.split()}
    for term, cls in lex._agency.items():
        if " " in term:
            if term in text_lower:
                hits_by_class.setdefault(cls, []).append(term)
            continue
        # single-word verb entries: match surface forms only
        if words & _verb_forms(term):
            hits_by_class.setdefault(cls, []).append(term)

    # precedence: institutional > softening > shared > active > passive-event
    for cls in ("institutional", "agent_softening", "shared_authority", "agent_active", "passive_event"):
        if cls in hits_by_class:
            return cls, hits_by_class[cls]
    return None, []


_AGENCY_SCORE = {
    "institutional": -1.0,
    "passive_event": -1.0,
    "shared_authority": 0.0,
    "agent_active": 1.0,
    "agent_softening": -0.5,
}


def score_headline(text: str, lex: Lexicon) -> HeadlineScore:
    low = text.lower()
    mods = lex.find_modifiers(low)

    agency_class, agency_hits = _find_agency(low, lex)
    agency_score = _AGENCY_SCORE[agency_class] if agency_class else None

    passive_pats = tuple(p for p in lex.institutional_passives if p in low)

    humanizing_terms: list[str] = []
    for m in mods:
        if m.humanizing:
            humanizing_terms.append(m.term)
    for detail in lex.personal_details:
        if re.search(r"(?<![a-z])" + re.escape(detail) + r"(?![a-z])", low):
            if detail not in humanizing_terms:
                humanizing_terms.append(detail)

    n_words = len(low.split())
    h_count = len(humanizing_terms)
    density = (h_count / n_words) if n_words else 0.0

    affective = [m for m in mods if m.humanizing or m.criminalizing]
    valence_terms = tuple(m.term for m in affective)
    valence_mean = (sum(m.valence for m in affective) / len(affective)) if affective else 0.0

    return HeadlineScore(
        text=text,
        lexicon_version=lex.version,
        agency_class=agency_class,
        agency_score=agency_score,
        agency_hits=tuple(agency_hits),
        passive_patterns=passive_pats,
        humanization_count=h_count,
        humanization_terms=tuple(humanizing_terms),
        humanization_density=round(density, 4),
        valence_mean=round(valence_mean, 4),
        valence_terms=tuple(valence_terms),
    )


def compare(a: HeadlineScore, b: HeadlineScore) -> Comparison:
    """Pairwise delta: A minus B. Ratio None when B has zero (absolute claim)."""
    hdelta = float(a.humanization_count - b.humanization_count)
    ratio = (a.humanization_count / b.humanization_count) if b.humanization_count else None
    agency_gap = (
        a.agency_score - b.agency_score
        if (a.agency_score is not None and b.agency_score is not None)
        else None
    )
    return Comparison(
        a=a,
        b=b,
        humanization_delta=hdelta,  # negative means A humanizes less than B
        humanization_ratio=ratio,
        valence_delta=round(a.valence_mean - b.valence_mean, 4),
        agency_gap=agency_gap,
    )
