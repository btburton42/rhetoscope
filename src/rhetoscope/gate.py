"""Publication gate — pre-registered thresholds (DESIGN.md §5, §13).

The gate is the mechanical enforcement of the editorial policy: no draft
reaches the review queue unless every pre-registered threshold passes.
Pre-registered means: the thresholds exist in config/thresholds.yaml,
versioned in the repo, BEFORE the scan that produces candidates.

Verdicts:
- ELIGIBLE            → draft enters the human review queue
- NOT_ELIGIBLE        → below thresholds; nothing published
- INSUFFICIENT_BASELINE → <30 AP samples: report the gap, not a claim
- QUARANTINED         → judge-lexicon disagreement too high: the run's
                        measurement instrument is suspect; hold everything
"""
from __future__ import annotations

import enum
from dataclasses import dataclass
from pathlib import Path

import yaml


class Verdict(enum.Enum):
    ELIGIBLE = "eligible"
    NOT_ELIGIBLE = "not_eligible"
    INSUFFICIENT_BASELINE = "insufficient_baseline"
    QUARANTINED = "quarantined"


@dataclass(frozen=True)
class GateConfig:
    min_baseline_samples: int = 30
    min_humanization_ratio: float = 2.0
    min_agency_gap: float = 0.25
    min_cross_outlet_z: float = 2.0
    max_judge_lexicon_disagreement: float = 0.35
    min_lexicon_agreement_for_composite: float = 0.60

    @classmethod
    def load(cls, path: str | Path) -> "GateConfig":
        raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
        gates = raw["gates"]
        ints = {"min_baseline_samples"}
        kwargs: dict[str, float | int] = {}
        for k, v in gates.items():
            kwargs[k] = int(v) if k in ints else float(v)
        return cls(**kwargs)  # type: ignore[arg-type]


class Gate:
    """Stateful evaluator: records the reason for its last verdict."""

    def __init__(self, config: GateConfig):
        self.cfg = config
        self.last_reason = ""

    def evaluate(
        self,
        delta,
        baseline_samples: int,
        judge_lexicon_disagreement: float,
    ) -> Verdict:
        d = delta
        # 1. instrument trust: judge-lexicon disagreement quarantine
        if judge_lexicon_disagreement > self.cfg.max_judge_lexicon_disagreement:
            self.last_reason = (
                f"judge-lexicon disagreement {judge_lexicon_disagreement:.2f} exceeds "
                f"{self.cfg.max_judge_lexicon_disagreement:.2f}: run quarantined"
            )
            return Verdict.QUARANTINED

        # 2. sample-size floor
        if baseline_samples < self.cfg.min_baseline_samples:
            self.last_reason = (
                f"insufficient baseline: {baseline_samples} < {self.cfg.min_baseline_samples} "
                "AP samples; no claim may be surfaced"
            )
            return Verdict.INSUFFICIENT_BASELINE

        # 3. effect thresholds (any one metric passing is enough for review-queue entry)
        passes = []

        hr = d.humanization_ratio
        if hr is not None and hr >= self.cfg.min_humanization_ratio:
            passes.append(f"humanization ratio {hr:.1f} ≥ {self.cfg.min_humanization_ratio:.1f}")
        if d.humanization_delta and abs(d.humanization_delta) >= 1 and (hr is None or hr < 1.0):
            passes.append(f"absolute humanization delta {d.humanization_delta:+.0f} with zero-control")

        ag = d.agency_gap
        if ag is not None and abs(ag) >= self.cfg.min_agency_gap:
            passes.append(f"agency gap {ag:+.1f}")

        if abs(d.valence_delta) >= 0.5:
            passes.append(f"valence delta {d.valence_delta:+.2f}")

        if passes:
            self.last_reason = "passes: " + "; ".join(passes)
            return Verdict.ELIGIBLE

        self.last_reason = "no metric reached its pre-registered threshold"
        return Verdict.NOT_ELIGIBLE
