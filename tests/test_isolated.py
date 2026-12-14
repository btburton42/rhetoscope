"""Isolated scan: one headline at a time, no corpus, no comparison."""
import pytest

from rhetoscope.ingest import Headline
from rhetoscope.intrinsic import read_headline
from rhetoscope.isolated import (
    DEFAULT,
    IsolatedThresholds,
    gate_funnel,
    notability,
    scan_isolated,
)

WRESTLER = "Man suspected in mosque shooting was a quiet high school wrestler"
VICTIM_GUARD = "Mosque shooting victim was working his first day as a volunteer security guard"
ICE = "ICE claims authority to investigate its own shootings"
BARE = "One killed in overnight shooting"


def hl(title, outlet="Test"):
    return Headline(title=title, outlet=outlet)


def test_wrestler_is_notable_standing_alone():
    score, reasons = notability(read_headline(WRESTLER))
    assert score > 0
    assert any("biographical detail" in r for r in reasons)
    assert any("suspect" in r for r in reasons)


def test_victim_headline_is_not_flagged():
    """Humanizing the victim is not the phenomenon under study."""
    score, _ = notability(read_headline(VICTIM_GUARD))
    assert score == 0.0


def test_institution_headline_is_not_flagged():
    score, _ = notability(read_headline(ICE))
    assert score == 0.0


def test_bare_headline_has_no_person_detail():
    score, _ = notability(read_headline(BARE))
    assert score == 0.0


def test_thresholds_are_hard_gates_not_weights():
    """One axis cannot compensate for another."""
    t = IsolatedThresholds(min_person_detail=1, min_person_share=0.5)
    r = read_headline(WRESTLER)
    assert notability(r, t)[0] > 0
    strict = IsolatedThresholds(min_person_detail=99)
    assert notability(r, strict)[0] == 0.0


def test_scan_returns_observations_sorted_by_notability():
    obs = scan_isolated([
        hl(WRESTLER), hl(VICTIM_GUARD), hl(ICE), hl(BARE),
    ])
    assert len(obs) == 1
    assert obs[0].text == WRESTLER
    assert obs[0].outlet == "Test"
    scores = [o.notability for o in obs]
    assert scores == sorted(scores, reverse=True)


def test_each_observation_carries_evidence_and_a_post():
    o = scan_isolated([hl(WRESTLER)])[0]
    assert o.reasons
    assert o.post and len(o.post) <= 500
    assert "quiet" in o.post
    assert WRESTLER in o.post


def test_post_names_no_outlet_and_no_accusation():
    o = scan_isolated([hl(WRESTLER, outlet="NYT")])[0]
    lowered = o.post.lower()
    for banned in ("racist", "white suprem", "bias", "propaganda", "nytimes", "nyt"):
        assert banned not in lowered


def test_scan_reads_headline_in_true_isolation():
    """Same headline, different corpus context: identical observation."""
    alone = scan_isolated([hl(WRESTLER)])[0]
    crowded = scan_isolated([
        hl(WRESTLER), hl(BARE), hl(ICE), hl(VICTIM_GUARD),
        hl("Canada and India reach sweeping trade deal"),
    ])
    same = [o for o in crowded if o.text == WRESTLER][0]
    assert same.notability == alone.notability
    assert same.post == alone.post


def test_empty_input():
    assert scan_isolated([]) == []

def test_gate_funnel_explains_an_empty_scan():
    """A silent zero must be attributable to a specific floor.

    Regression: the live scan returned 0 drafts of 244 headlines and reported
    success, because the five floors are a conjunction of rare conditions. The
    funnel makes the rejection legible instead of looking like a dead scanner.
    """
    corpus = [
        hl(BARE),                                    # no person detail at all
        hl("Canada and India reach sweeping trade deal"),
        hl(WRESTLER),                                # passes everything
    ]
    kills, passed = gate_funnel(corpus)
    assert passed == 1
    assert sum(kills.values()) + passed == len(corpus)
    assert any("person_detail" in g for g in kills)

def test_gate_funnel_accounts_for_every_headline():
    corpus = [hl(WRESTLER), hl(VICTIM_GUARD), hl(ICE), hl(BARE)]
    kills, passed = gate_funnel(corpus)
    assert sum(kills.values()) + passed == len(corpus)

def test_gate_funnel_names_the_victim_attachment_floor():
    """Victim humanization is real detail but must not pass the suspect gate."""
    kills, passed = gate_funnel([hl(VICTIM_GUARD)])
    assert passed == 0
    assert any("suspect" in g for g in kills)
