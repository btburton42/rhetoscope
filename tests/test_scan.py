"""Scan pipeline: headlines -> pairs -> scores -> gated drafts."""
import pytest
from datetime import datetime, timedelta, timezone

from rhetoscope.ingest import Headline
from rhetoscope.scan import Draft, run_scan

T = datetime(2026, 12, 12, 10, 0, tzinfo=timezone.utc)

NYT_W = Headline("What We Know About the Suspect in the Mosque Shooting Quiet Wrestler", "NYT", published=T)
AP_W = Headline("What We Know About the Suspect in the Mosque Shooting", "AP", published=T)
NYT_ICE = Headline("ICE Claims Authority to Investigate Its Own Shootings", "NYT", published=T)
AP_ICE = Headline("ICE says it will review its own shootings", "AP", published=T)
UNRELATED = Headline("Sarah Huckabee Sanders Says MAGA Isn't Dead", "NYT", published=T)

def test_run_scan_produces_drafts_for_signal_pairs():
    drafts = run_scan([NYT_W, AP_W], baseline_samples=50, judge_lexicon_disagreement=0.05)
    assert len(drafts) == 1
    d = drafts[0]
    assert isinstance(d, Draft)
    assert d.post and len(d.post) <= 500
    assert d.verdict.value == "eligible"


def test_insufficient_baseline_yields_no_draft():
    drafts = run_scan([NYT_W, AP_W], baseline_samples=5, judge_lexicon_disagreement=0.05)
    assert drafts == []


def test_quarantine_yields_no_draft():
    drafts = run_scan([NYT_W, AP_W], baseline_samples=50, judge_lexicon_disagreement=0.9)
    assert drafts == []


def test_unrelated_headlines_produce_no_pairs():
    other = Headline("Sarah Huckabee Sanders Says MAGA Isn't Dead", "CNN", published=T)
    assert run_scan([other, AP_W], baseline_samples=50, judge_lexicon_disagreement=0.05) == []


def test_draft_records_measurement_provenance():
    d = run_scan([NYT_W, AP_W], baseline_samples=50, judge_lexicon_disagreement=0.05)[0]
    assert d.outlet_a == "AP" and d.outlet_b == "NYT"   # canonical alphabetical orientation
    assert abs(d.humanization_delta) == 2.0
    assert d.lexicon_version == 1
    assert d.reason  # gate reason captured on the draft


def test_scan_is_deterministic():
    a = run_scan([NYT_W, AP_W], baseline_samples=50, judge_lexicon_disagreement=0.05)
    b = run_scan([AP_W, NYT_W], baseline_samples=50, judge_lexicon_disagreement=0.05)
    assert [d.post for d in a] == [d.post for d in b]


def test_drafts_sorted_by_signal_strength():
    drafts = run_scan(
        [NYT_W, AP_W, NYT_ICE, AP_ICE], baseline_samples=50, judge_lexicon_disagreement=0.05
    )
    assert len(drafts) >= 1
    strengths = [d.strength for d in drafts]
    assert strengths == sorted(strengths, reverse=True)
