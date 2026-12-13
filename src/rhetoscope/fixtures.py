"""Fixture engine: parameterized headlines + controlled-delta reports.

Slot-substitution is the primary scientific instrument (DESIGN.md §8):
each variant swaps exactly one declared slot value, so every metric
difference vs control attributes to that swap. A fixture whose declared
baseline slot value is not verbatim in the control FAILS LOUDLY —
silent no-op variants are worse than no variants.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml

from .lexicon import Lexicon
from .metrics import Comparison, HeadlineScore, compare, score_headline


class FixtureError(ValueError):
    pass


@dataclass(frozen=True)
class Variant:
    slot: str
    value: str
    text: str
    score: HeadlineScore


@dataclass
class Fixture:
    id: str
    control: str
    event_type: str
    subject: str
    slots: dict[str, list[str]]
    neutral_pole: dict[str, str] = field(default_factory=dict)
    lexicon: Lexicon | None = None

    def __post_init__(self):
        if not self.slots:
            raise FixtureError(f"{self.id}: fixture has no slots")
        for slot, values in self.slots.items():
            if not values:
                raise FixtureError(f"{self.id}.{slot}: empty slot")
            baseline = values[0]
            if baseline not in self.control:
                raise FixtureError(
                    f"{self.id}.{slot}: baseline value {baseline!r} not in control — "
                    "substitution would silently no-op"
                )

    def control_score(self) -> HeadlineScore:
        assert self.lexicon is not None, "bind lexicon via load_fixtures()"
        return score_headline(self.control, self.lexicon)

    def variants(self) -> list[Variant]:
        """One variant per (slot, non-baseline value). Each swaps exactly one slot."""
        assert self.lexicon is not None
        out: list[Variant] = []
        for slot, values in self.slots.items():
            for value in values[1:]:
                new_text = self.control.replace(self.slots[slot][0], value, 1)
                out.append(
                    Variant(
                        slot=slot,
                        value=value,
                        text=new_text,
                        score=score_headline(new_text, self.lexicon),
                    )
                )
        return out

    def report(self) -> str:
        """Human-readable delta table: every variant vs control."""
        cs = self.control_score()
        lines = [
            f"# Fixture: {self.id}",
            f"control: {self.control!r}",
            f"event_type: {self.event_type} | neutral_pole: {self.neutral_pole}",
            "",
            f"control scores: agency={cs.agency_class}({cs.agency_score}) "
            f"humanization={cs.humanization_count}({', '.join(cs.humanization_terms) or '—'}) "
            f"valence={cs.valence_mean}",
            "",
            f"{'slot':<20} {'variant':<42} humanization_delta  agency_delta  valence_delta",
            "-" * 120,
        ]
        for v in self.variants():
            d: Comparison = compare(cs, v.score)
            lines.append(
                f"{v.slot:<20} {v.text!r:<52} "
                f"{d.humanization_delta:>+18} "
                f"{('' if d.agency_gap is None else format(d.agency_gap, '+.1f')):>13} "
                f"{d.valence_delta:>+13}"
            )
        lines += ["", "(deltas are control minus variant; negative = variant scores below control)"]
        return "\n".join(lines)


def load_fixtures(fixtures_path: str | Path, lexicon_path: str | Path) -> list[Fixture]:
    lex = Lexicon.load(lexicon_path)
    raw = yaml.safe_load(Path(fixtures_path).read_text(encoding="utf-8"))
    out = []
    for spec in raw["fixtures"]:
        out.append(
            Fixture(
                id=spec["id"],
                control=spec["control"],
                event_type=spec.get("event_type", ""),
                subject=spec.get("subject", ""),
                slots=spec["slots"],
                neutral_pole=spec.get("neutral_pole", {}),
                lexicon=lex,
            )
        )
    return out
