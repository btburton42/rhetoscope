"""Scan pipeline: headlines -> same-event pairs -> scores -> gated drafts.

This is the v1 heart: nothing is published here. `run_scan` produces
Drafts that carry their own provenance, and only gate-eligible drafts are
returned at all — ineligible ones are discarded rather than queued.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .blurb import compose_pair
from .gate import Gate, GateConfig, Verdict
from .ingest import Headline
from .lexicon import Lexicon
from .metrics import Comparison, compare, score_headline
from .pairing import Pair, pair_headlines


@dataclass(frozen=True)
class Draft:
    post: str
    outlet_a: str
    outlet_b: str
    headline_a: str
    headline_b: str
    humanization_delta: float
    humanization_ratio: float | None
    agency_gap: float | None
    valence_delta: float
    strength: float
    verdict: Verdict
    reason: str
    lexicon_version: int
    overlap: float
    baseline_z: float | None = None
    baseline_n: int = 0


def _strength(d: Comparison) -> float:
    """Ranking signal: humanization delta dominates, then agency, then valence."""
    h = abs(d.humanization_delta)
    a = abs(d.agency_gap) if d.agency_gap is not None else 0.0
    v = abs(d.valence_delta)
    return h + a + v


def run_scan(
    headlines: list[Headline],
    lexicon: Lexicon | None = None,
    gate_config: GateConfig | None = None,
    baseline_samples: int = 0,
    judge_lexicon_disagreement: float = 0.0,
    min_overlap: float = 0.34,
    window_hours: int = 36,
    stat_card_base: str = "https://github.com/BURTON/rhetoscope",
    baseline_store=None,
    pairing_strategy: str = "entities",
) -> list[Draft]:
    """Score same-event pairs and return gate-eligible drafts, strongest first.

    When `baseline_store` is supplied, `baseline_samples` is taken from the
    store (overriding the argument) and each draft carries the z-score of its
    humanization delta against the stored AP distribution.
    """
    lex = lexicon or Lexicon.load(_repo_path("lexicons/core.yaml"))
    cfg = gate_config or GateConfig.load(_repo_path("config/thresholds.yaml"))
    gate = Gate(cfg)

    ap_baseline = None
    if baseline_store is not None:
        ap_baseline = baseline_store.baseline("humanization_count", lex)
        baseline_samples = ap_baseline.n

    drafts: list[Draft] = []
    for pair in pair_headlines(
        headlines,
        min_overlap=min_overlap,
        window_hours=window_hours,
        strategy=pairing_strategy,
    ):
        # Canonical orientation: alphabetical by outlet, so the same pair always
        # presents A/B the same way regardless of feed order. A published draft
        # that flips its subjects between runs is not reproducible.
        if pair.a.outlet > pair.b.outlet:
            first, second = pair.b, pair.a
        else:
            first, second = pair.a, pair.b
        sa = score_headline(first.title, lex)
        sb = score_headline(second.title, lex)
        delta = compare(sa, sb)

        verdict = gate.evaluate(
            delta=delta,
            baseline_samples=baseline_samples,
            judge_lexicon_disagreement=judge_lexicon_disagreement,
        )
        if verdict is not Verdict.ELIGIBLE:
            continue

        post = compose_pair(
            outlet_a=first.outlet,
            headline_a=first.title,
            outlet_b=second.outlet,
            headline_b=second.title,
            delta=delta,
            link=stat_card_base,
        )
        if post is None:
            continue

        drafts.append(
            Draft(
                post=post,
                outlet_a=first.outlet,
                outlet_b=second.outlet,
                headline_a=first.title,
                headline_b=second.title,
                humanization_delta=delta.humanization_delta,
                humanization_ratio=delta.humanization_ratio,
                agency_gap=delta.agency_gap,
                valence_delta=delta.valence_delta,
                strength=_strength(delta),
                verdict=verdict,
                reason=gate.last_reason,
                lexicon_version=lex.version,
                overlap=pair.overlap,
                baseline_z=(
                    ap_baseline.z(abs(delta.humanization_delta)) if ap_baseline else None
                ),
                baseline_n=ap_baseline.n if ap_baseline else baseline_samples,
            )
        )
    drafts.sort(key=lambda d: d.strength, reverse=True)
    return drafts


def _repo_path(rel: str) -> Path:
    """Find a data file relative to cwd or repo root (editable install)."""
    here = Path(__file__).resolve()
    for base in (Path.cwd(), here.parents[2]):
        p = base / rel
        if p.exists():
            return p
    raise FileNotFoundError(rel)
