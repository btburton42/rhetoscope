"""Metrics: per-headline scores + paired deltas (DESIGN.md §4, §5).

Agency uses inflection-tolerant lexicon verb matching (documented crude
stemming, auditable). Humanization counts humanizing modifiers +
individuating personal details. compare() produces the cross-outlet
deltas that feed the blurb.
"""
from pathlib import Path

import pytest

from rhetoscope.lexicon import Lexicon
from rhetoscope.metrics import HeadlineScore, compare, score_headline

REPO = Path(__file__).resolve().parents[1]
CORE = REPO / "lexicons" / "core.yaml"


@pytest.fixture
def lex() -> Lexicon:
    return Lexicon.load(CORE)


ICE = "ICE claims authority to investigate its own shootings"
WRESTLER = "Man suspected in mosque shooting was a quiet high school wrestler"


def test_agency_active_for_claims_headline(lex):
    s = score_headline(ICE, lex)
    assert s.agency_class == "agent_active"
    assert s.agency_score == pytest.approx(1.0)


def test_agency_softening_for_suspected_headline(lex):
    s = score_headline(WRESTLER, lex)
    assert s.agency_class == "agent_softening"
    assert s.agency_score == pytest.approx(-0.5)


def test_stem_matches_inflected_verbs(lex):
    # 'investigate' vs lexicon 'investigates' — inflection tolerance
    s = score_headline(ICE, lex)
    assert any("investigate" in h for h in s.agency_hits)


def test_noun_shootings_not_matched_as_verb(lex):
    # 'shootings' (noun) must NOT match verb entries shoot/shoots/shot
    s = score_headline("Shootings rose across the city", lex)
    assert s.agency_class is None
    assert list(s.agency_hits) == []


def test_shared_authority_constructions_score_zero(lex):
    """External-oversight wording: agency shared, not monopolized or diffused."""
    for text in (
        "ICE faces independent oversight of its own shootings",
        "ICE is subject to outside review of its own shootings",
        "ICE welcomes federal probes of its own shootings",
    ):
        s = score_headline(text, lex)
        assert s.agency_class == "shared_authority", text
        assert s.agency_score == pytest.approx(0.0), text


def test_monopolizing_verbs_stay_active(lex):
    for text in (
        "ICE insists it alone may review its own shootings",
        "ICE rejects outside oversight of its own shootings",
        "ICE stonewalls investigators probing its own shootings",
    ):
        s = score_headline(text, lex)
        assert s.agency_class == "agent_active", text
        assert s.agency_score == pytest.approx(1.0), text


def test_passive_event_classified(lex):
    s = score_headline("Violence erupted after the parade", lex)
    assert s.agency_class == "passive_event"
    assert s.agency_score == pytest.approx(-1.0)


def test_institutional_passive_flagged(lex):
    s = score_headline("Officer-involved shooting under review", lex)
    assert s.passive_patterns == ("officer-involved shooting",)


def test_humanization_counts_details_and_modifiers(lex):
    s = score_headline(WRESTLER, lex)
    assert s.humanization_count == 2  # 'quiet' + 'wrestler'
    assert 0 < s.humanization_density < 0.25


def test_valence_mean_ignores_neutral_labels(lex):
    s = score_headline(WRESTLER, lex)  # only 'quiet' is affective
    assert s.valence_mean == pytest.approx(0.3)


def test_criminalizing_drops_valence(lex):
    s = score_headline("Thug suspected in mosque shooting", lex)
    assert s.valence_mean == pytest.approx(-0.8)


def test_clean_headline_scores_neutral(lex):
    s = score_headline("Trial set for March", lex)
    assert s.agency_class is None
    assert s.humanization_count == 0
    assert s.valence_mean == 0.0


def test_compare_reports_humanization_delta(lex):
    a = score_headline(WRESTLER, lex)
    b = score_headline("Suspect is accused in attack on worshippers", lex)
    d = compare(a, b)
    assert d.humanization_delta == pytest.approx(2.0)   # 2 - 0
    assert d.humanization_ratio is None                 # b==0: absolute claim, not ratio


def test_compare_ratio_when_both_sides_humanize(lex):
    # a: beloved(h-mod) + quiet(h-mod) + wrestler(detail) = 3
    # b: popular(h-mod) + coach(detail) = 2
    a = score_headline("Beloved quiet wrestler accused in deadly attack", lex)
    b = score_headline("Popular coach accused in deadly attack", lex)
    d = compare(a, b)
    assert d.humanization_ratio == pytest.approx(1.5)
    assert d.humanization_delta == pytest.approx(1.0)


def test_agency_gap_in_compare(lex):
    a = score_headline("Man opens fire at a mosque", lex)
    b = score_headline("Suspect tied to attack on worshippers", lex)
    d = compare(a, b)
    assert d.agency_gap == pytest.approx(1.5)  # +1.0 - (-0.5)


def test_scores_are_dataclasses_with_repro_fields(lex):
    s = score_headline(WRESTLER, lex)
    assert isinstance(s, HeadlineScore)
    assert s.text == WRESTLER
    assert s.lexicon_version == lex.version
