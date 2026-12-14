"""Isolated scan: read each headline on its own, surface notable readings.

ARCHITECTURAL NOTE (user directive 2026-12-13): comparison against a baseline
is not the design. A headline must be interpretable in isolation, so the
production scan reads one headline at a time and ranks readings *within the
single headline* — no corpus, no second outlet, no reference distribution.

The gate here asks a different question from the old one. It no longer asks
"is this outlet different from AP?" — it asks "is this headline, read alone,
doing something a reader would want named?" Both must hold for a draft:
  1. the reading is intrinsically notable (detail devoted to a person, with
     that detail attached to a suspect rather than a victim), and
  2. responsibility has been grammatically obscured while doing so.
"""
from __future__ import annotations

from dataclasses import dataclass

from .blurb import compose_single
from .intrinsic import IntrinsicReading, read_headline


@dataclass(frozen=True)
class Observation:
    """One headline, read alone, that merits naming."""

    text: str
    outlet: str
    reading: IntrinsicReading
    notability: float
    reasons: tuple[str, ...]
    post: str


@dataclass(frozen=True)
class IsolatedThresholds:
    """Pre-registered floors. Changing these is a documented decision."""

    min_person_detail: int = 2          # at least two biographical detail words
    min_person_share: float = 0.5       # majority of detail spent on the person
    require_suspect_attachment: bool = True
    min_obfuscation: int = 1            # responsibility must be obscured
    max_post: int = 500


DEFAULT = IsolatedThresholds()


def notability(r: IntrinsicReading, t: IsolatedThresholds = DEFAULT) -> tuple[float, tuple[str, ...]]:
    """Score one reading's intrinsic newsworthiness-as-rhetoric.

    Returns (score, reasons). Score is 0.0 when any pre-registered floor fails —
    the floors are hard gates, not weights, so a headline cannot buy its way in
    with volume on one axis while failing another.
    """
    reasons: list[str] = []

    if r.person_detail_words < t.min_person_detail:
        return 0.0, ()
    if r.person_share < t.min_person_share:
        return 0.0, ()
    if t.require_suspect_attachment and r.detail_subject != "suspect":
        return 0.0, ()
    if r.obfuscation_index < t.min_obfuscation and not r.agent_hedged:
        return 0.0, ()
    if r.agent_type == "institution":
        # an institution naming its own authority is a different phenomenon
        return 0.0, ()

    reasons.append(f"{r.person_detail_words} biographical detail words "
                   f"({', '.join(r.person_detail_terms)})")
    reasons.append(f"{r.person_share:.0%} of detail spent on the person")
    reasons.append("detail attaches to the suspect, not the victim")
    if r.obfuscation_index:
        reasons.append(f"responsibility obscured: {', '.join(r.obfuscation_flags)}")
    if r.agent_hedged:
        reasons.append("responsibility hedged rather than asserted")

    score = r.person_detail_words * r.person_share * (
        1 + r.obfuscation_index + int(r.agent_hedged)
    )
    return score, tuple(reasons)


def gate_funnel(
    headlines: list,
    thresholds: IsolatedThresholds = DEFAULT,
) -> tuple[dict[str, int], int]:
    """Explain an empty scan: count the first gate each headline fails.

    A scanner that returns nothing is indistinguishable from a broken scanner
    unless it can say which floor rejected the corpus. Returns
    ({gate_name: count}, n_passed_all_gates).
    """
    kills: dict[str, int] = {}
    passed = 0
    for h in headlines:
        text = getattr(h, "title", str(h))
        r = read_headline(text)
        if r.person_detail_words < thresholds.min_person_detail:
            gate = f"person_detail < {thresholds.min_person_detail}"
        elif r.person_share < thresholds.min_person_share:
            gate = f"person_share < {thresholds.min_person_share}"
        elif thresholds.require_suspect_attachment and r.detail_subject != "suspect":
            gate = f"detail_subject != suspect (got {r.detail_subject})"
        elif r.obfuscation_index < thresholds.min_obfuscation and not r.agent_hedged:
            gate = "no obfuscation and not hedged"
        elif r.agent_type == "institution":
            gate = "agent_type == institution"
        else:
            passed += 1
            continue
        kills[gate] = kills.get(gate, 0) + 1
    return kills, passed


def scan_isolated(
    headlines: list,
    thresholds: IsolatedThresholds = DEFAULT,
    link: str = "https://github.com/BURTON/rhetoscope",
) -> list[Observation]:
    """Read every headline alone; return notable ones, strongest first."""
    obs: list[Observation] = []
    for h in headlines:
        text = getattr(h, "title", str(h))
        outlet = getattr(h, "outlet", "")
        r = read_headline(text)
        score, reasons = notability(r, thresholds)
        if score <= 0:
            continue
        post = compose_single(text=text, outlet=outlet, reading=r, link=link)
        if post is None:
            continue
        obs.append(
            Observation(
                text=text, outlet=outlet, reading=r, notability=score,
                reasons=reasons, post=post,
            )
        )
    obs.sort(key=lambda o: o.notability, reverse=True)
    return obs
