"""Blurb composer: Comparison -> Mastodon-shaped measurement post.

Contract (DESIGN.md §1, §6):
- metric-without-accusation voice: "spends 3x more words humanizing its
  subject" — never what the outlet *is*;
- both headlines shown verbatim with outlets; the juxtaposition carries
  the argument;
- returns None when there is no measurable signal (so the queue stays
  empty of accusation-shaped nothings);
- hard 500-char ceiling, enforced, never silently truncated.
"""
from __future__ import annotations

from .metrics import Comparison, HeadlineScore

MASTODON_CHAR_LIMIT = 500


def _fmt_ratio(ratio: float | None, delta: float) -> str:
    if ratio is not None and abs(ratio) >= 1.0 and ratio != float("inf"):
        return f"{ratio:.1f}× more"
    return f"{abs(delta):.0f} more"


def _humanization_line(d: Comparison) -> str | None:
    if d.humanization_delta == 0 and d.humanization_ratio in (None, 1.0):
        return None
    if d.humanization_delta > 0 or (d.humanization_ratio is not None and d.humanization_ratio > 1):
        amt = _fmt_ratio(d.humanization_ratio, d.humanization_delta)
        return f"the first spends {amt} humanizing words on its subject"
    if d.humanization_delta < 0 or (d.humanization_ratio is not None and d.humanization_ratio < 1):
        amt = _fmt_ratio(
            (1 / d.humanization_ratio) if d.humanization_ratio else None,
            -d.humanization_delta,
        )
        return f"the second humanizes more ({-d.humanization_delta:.0f} more humanizing words)"
    return None


def _agency_line(d: Comparison) -> str | None:
    if d.agency_gap is None or d.agency_gap == 0:
        return None
    if d.agency_gap > 0:
        return f"the first keeps the actor as grammatical subject (+{d.agency_gap:.1f} agency attribution)"
    return f"the first diffuses agency (−{abs(d.agency_gap):.1f} agency attribution)"


def _valence_line(d: Comparison) -> str | None:
    if abs(d.valence_delta) < 0.2:
        return None
    if d.valence_delta > 0:
        return f"first's word choices read warmer (+{d.valence_delta:.1f} valence)"
    return f"first's word choices read colder ({d.valence_delta:+.1f} valence)"


def compose_pair(
    outlet_a: str,
    headline_a: str,
    outlet_b: str,
    headline_b: str,
    delta: Comparison,
    link: str,
) -> str | None:
    """Draft the Mastodon post. None when no metric moved enough to mention."""
    lines = [
        line
        for line in (_humanization_line(delta), _agency_line(delta), _valence_line(delta))
        if line is not None
    ]
    if not lines:
        return None
    measurements = "; ".join(lines[:2])
    post = (
        f"{outlet_a}: \"{headline_a}\"\n"
        f"{outlet_b}: \"{headline_b}\"\n\n"
        f"On the same event, {measurements}.\n"
        f"Judge for yourself. Numbers & method: {link}"
    )
    if len(post) > MASTODON_CHAR_LIMIT:
        # trim metric list before ever truncating text: drop valence line
        lines = lines[:1]
        measurements = lines[0]
        post = (
            f"{outlet_a}: \"{headline_a}\"\n"
            f"{outlet_b}: \"{headline_b}\"\n\n"
            f"On the same event, {measurements}.\n"
            f"Judge for yourself. Numbers & method: {link}"
        )
        if len(post) > MASTODON_CHAR_LIMIT:
            raise ValueError(
                f"composed post exceeds {MASTODON_CHAR_LIMIT} chars even with one metric "
                f"({len(post)}); refusing to truncate headlines verbatim"
            )
    return post


def compose(score: HeadlineScore) -> str:
    """Single-headline compose is internal until v2 (v1 surface is pairs)."""
    raise NotImplementedError("v1 publishes pairs only; single-score compose arrives with baselines")
