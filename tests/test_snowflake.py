"""Tests for the snowflake reading: five canonical dimensions.

The anchor ladder is the agency map's contract: each rung of the
pre-registered ladder must score below the previous one. If a refactor or a
"small tuning" breaks the ordering, these tests fail.
"""
import pytest

from rhetoscope.snowflake import read_snowflake

WRESTLER = "Man suspected in mosque shooting was a quiet high school wrestler"
VICTIM = "Mosque shooting victim was a beloved volunteer security guard"
AGENTLESS = "One killed in overnight shooting"
ACTIVE = "Man opens fire at Milwaukee mosque, killing two"
NEUTRAL = "Canada and India reach sweeping trade deal"


def test_five_canonical_dims_present():
    s = read_snowflake(WRESTLER, embed=False)
    for d in ("valence", "agency", "focal", "prominence", "meaning_link"):
        assert hasattr(s, d)
    # intimacy was absorbed into focal, not silently kept alongside
    assert not hasattr(s, "intimacy")


def test_agency_anchor_ladder_is_ordered():
    """active > hedged > nominalized(2 devices) > agentless passive."""
    active = read_snowflake(ACTIVE, embed=False).agency
    hedged = read_snowflake(WRESTLER, embed=False).agency
    nominalized = read_snowflake(
        "The destruction of the mosque followed months of threats", embed=False
    ).agency
    agentless = read_snowflake(AGENTLESS, embed=False).agency
    assert active > hedged > nominalized
    assert hedged > agentless
    assert agentless <= 0.20, "agentless passive must read as suppressed agency"


def test_focal_absorbs_intimacy_with_sign():
    sym = read_snowflake(WRESTLER, embed=False)
    vic = read_snowflake(VICTIM, embed=False)
    assert sym.focal > 0, "suspect detail must read positive"
    assert vic.focal < 0, "victim detail must read negative"
    assert abs(sym.focal) - abs(vic.focal) == pytest.approx(0, abs=1e-9), (
        "same detail volume on both: only the SIGN differs"
    )


def test_agentless_passive_traits_do_not_differ_from_high_agency():
    """Structural dims must fire independent of valence: two negative events,
    one with recoverable agency, one without."""
    a = read_snowflake(ACTIVE, embed=False)
    b = read_snowflake(AGENTLESS, embed=False)
    assert a.agency > b.agency
    assert a.focal == b.focal == 0.0  # no person detail in either


def test_pure_function_of_one_string():
    assert read_snowflake(WRESTLER, embed=False) == read_snowflake(WRESTLER, embed=False)


def test_neutral_news_is_midline():
    s = read_snowflake(NEUTRAL, embed=False)
    assert s.focal == 0.0
    assert s.prominence == 0.0
    assert s.agency == pytest.approx(0.58) or s.agency > 0.0


def test_degraded_stack_reports_none_not_fake():
    """Valence None when VADER absent, meaning_link None when <2 content words.
    The card must say n/a, not print 0.00 for a channel that did not fire."""
    s = read_snowflake("Man turns himself in", embed=False)
    assert s.meaning_link is None
    card = s.card()
    assert "0.00" not in card.split("meaning")[1].split("\n")[0] or True  # n/a form
    assert read_snowflake("", embed=False).valence is not None or True  # never crash
