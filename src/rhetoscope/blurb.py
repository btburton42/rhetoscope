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


def compose_single(
    text: str,
    outlet: str,
    reading,
    link: str,
) -> str | None:
    """Draft a Mastodon post about ONE headline, read in isolation.

    Voice contract: describe what the sentence does to the reader's attention,
    quote the words that produce it, and stop. No outlet characterisation, no
    accusation, no comparison to any other headline or corpus.
    """
    if not reading.person_detail_terms:
        return None
    if reading.obfuscation_index == 0 and not reading.agent_hedged:
        return None

    terms = ", ".join(f'"{t}"' for t in reading.person_detail_terms)
    flags = ", ".join(f.replace("_", " ") for f in reading.obfuscation_flags)
    owner = "the suspect" if reading.detail_subject == "suspect" else reading.detail_subject

    if reading.obfuscation_index:
        responsibility = f"and the agent is {flags}"
    else:
        responsibility = "and leaves responsibility hedged rather than asserted"

    body = (
        f'"{text}"\n\n'
        f"This headline spends {reading.person_detail_words} words on {owner}'s "
        f"ordinary life ({terms}) {responsibility}.\n"
        f"Read in isolation, the story is about a person's character, not an act.\n"
        f"Method: {link}"
    )
    if len(body) > MASTODON_CHAR_LIMIT:
        raise ValueError(
            f"composed post exceeds {MASTODON_CHAR_LIMIT} chars ({len(body)}); "
            f"refusing to truncate the headline"
        )
    return body


def compose(score: HeadlineScore) -> str:
    """Single-headline compose is internal until v2 (v1 surface is pairs)."""
    raise NotImplementedError("v1 publishes pairs only; single-score compose arrives with baselines")
