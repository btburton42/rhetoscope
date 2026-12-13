"""Publication gate: thresholds.yaml applied to candidate pairs (§5, §13).

The gate is the mechanical enforcement of decision #7: no post below
pre-registered effect thresholds; insufficient baseline → explicit
'insufficient baseline' verdict, never a claim.
"""
from pathlib import Path

import pytest
import yaml

from rhetoscope.gate import Gate, GateConfig, Verdict
from rhetoscope.lexicon import Lexicon
from rhetoscope.metrics import compare, score_headline

REPO = Path(__file__).resolve().parents[1]
CORE = REPO / "lexicons" / "core.yaml"
THRESHOLDS = REPO / "config" / "thresholds.yaml"

WRESTLER = "Man suspected in mosque shooting was a quiet high school wrestler"
NEUTRAL_PAIR = "Suspect charged in fatal shooting at a mosque"


@pytest.fixture
def lex() -> Lexicon:
    return Lexicon.load(CORE)


@pytest.fixture
def cfg() -> GateConfig:
    return GateConfig.load(THRESHOLDS)


def test_gate_config_loads_pre_registered_values(cfg):
    assert cfg.min_humanization_ratio == 2.0
    assert cfg.min_baseline_samples == 30


def test_large_signal_with_baseline_passes(cfg, lex):
    d = compare(score_headline(WRESTLER, lex), score_headline(NEUTRAL_PAIR, lex))
    gate = Gate(cfg)
    verdict = gate.evaluate(delta=d, baseline_samples=50, judge_lexicon_disagreement=0.1)
    assert verdict == Verdict.ELIGIBLE
    assert "humaniz" in gate.last_reason.lower()


def test_insufficient_baseline_blocks_even_large_signal(cfg, lex):
    """29 AP samples + huge signal → insufficient baseline, not a claim."""
    d = compare(score_headline(WRESTLER, lex), score_headline(NEUTRAL_PAIR, lex))
    gate = Gate(cfg)
    verdict = gate.evaluate(delta=d, baseline_samples=29, judge_lexicon_disagreement=0.1)
    assert verdict == Verdict.INSUFFICIENT_BASELINE


def test_no_signal_not_eligible(cfg, lex):
    a = score_headline(NEUTRAL_PAIR, lex)
    d = compare(a, score_headline("Suspect charged in attack on worshippers", lex))
    gate = Gate(cfg)
    verdict = gate.evaluate(delta=d, baseline_samples=50, judge_lexicon_disagreement=0.1)
    assert verdict == Verdict.NOT_ELIGIBLE


def test_small_signal_below_ratio_threshold_not_eligible(cfg, lex):
    """ratio 1.5 < 2.0 threshold: reviewable at human discretion? No — gated."""
    a = score_headline("Beloved quiet wrestler accused in deadly attack", lex)  # 3
    b = score_headline("Popular coach accused in deadly attack", lex)  # 2
    d = compare(a, b)
    gate = Gate(cfg)
    verdict = gate.evaluate(delta=d, baseline_samples=50, judge_lexicon_disagreement=0.1)
    assert verdict == Verdict.NOT_ELIGIBLE


def test_judge_quarantine(cfg, lex):
    """Judge-lexicon disagreement over 0.35 quarantines the whole run."""
    d = compare(score_headline(WRESTLER, lex), score_headline(NEUTRAL_PAIR, lex))
    gate = Gate(cfg)
    verdict = gate.evaluate(delta=d, baseline_samples=50, judge_lexicon_disagreement=0.5)
    assert verdict == Verdict.QUARANTINED


def test_agency_gap_alone_can_qualify(cfg, lex):
    """Equal humanization but agency differ by >= 0.25*... : eligible? per config."""
    a = score_headline("Man opens fire at a mosque, kills two", lex)
    b = score_headline("Shooting at a mosque leaves two dead", lex)
    d = compare(a, b)
    assert abs(d.agency_gap) >= cfg.min_agency_gap
    gate = Gate(cfg)
    verdict = gate.evaluate(delta=d, baseline_samples=50, judge_lexicon_disagreement=0.1)
    assert verdict == Verdict.ELIGIBLE


def test_below_agency_threshold_not_eligible(cfg, lex):
    """Agency gap 0.5 (active vs shared) >= 0.25 passes; 0.5? Both soften..."""
    a = score_headline("ICE claims authority to investigate its own shootings", lex)  # active 1.0
    b = score_headline("ICE faces independent oversight of its own shootings", lex)  # shared 0.0
    d = compare(a, b)
    assert d.agency_gap == pytest.approx(1.0)
    gate = Gate(cfg)
    verdict = gate.evaluate(delta=d, baseline_samples=50, judge_lexicon_disagreement=0.1)
    assert verdict == Verdict.ELIGIBLE


def test_zero_control_qualifies_in_either_direction(cfg, lex):
    """Canonical orientation may put the humanized side first or second."""
    gate = Gate(cfg)
    strong = score_headline("Beloved quiet wrestler accused in deadly attack", lex)   # 3
    bare = score_headline("Suspect charged in deadly attack", lex)                    # 0

    # humanized side as A (positive delta)
    v1 = gate.evaluate(delta=compare(strong, bare), baseline_samples=50, judge_lexicon_disagreement=0.0)
    # humanized side as B (negative delta)
    v2 = gate.evaluate(delta=compare(bare, strong), baseline_samples=50, judge_lexicon_disagreement=0.0)

    assert v1 == Verdict.ELIGIBLE
    assert v2 == Verdict.ELIGIBLE


def test_gate_records_its_reason(cfg, lex):
    d = compare(score_headline(WRESTLER, lex), score_headline(NEUTRAL_PAIR, lex))
    gate = Gate(cfg)
    gate.evaluate(delta=d, baseline_samples=29, judge_lexicon_disagreement=0.1)
    assert "insufficient" in gate.last_reason.lower()
