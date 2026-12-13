"""Lexicon layer: the auditable ground-truth instrument (DESIGN.md §4).

Tests load the real seed file — fixtures for the instrument are the
lexicon itself, not a mock.
"""
from pathlib import Path

import pytest

from rhetoscope.lexicon import Lexicon

REPO = Path(__file__).resolve().parents[1]
CORE = REPO / "lexicons" / "core.yaml"


@pytest.fixture
def lex() -> Lexicon:
    return Lexicon.load(CORE)


def test_loads_seed_file_with_version(lex):
    assert lex.version == 1
    assert len(lex.person_modifiers) > 15


def test_lookup_is_case_insensitive(lex):
    hit = lex.find_modifiers("A QUIET man")
    assert any(h.term == "quiet" for h in hit)


def test_longest_term_wins(lex):
    """'honor student' must not also match 'student'."""
    hits = lex.find_modifiers("described as an honor student")
    terms = [h.term for h in hits]
    assert "honor student" in terms
    assert "student" not in terms


def test_modifier_carries_affect_fields(lex):
    hit = [m for m in lex.find_modifiers("the quiet wrestler") if m.term == "quiet"][0]
    assert hit.valence == pytest.approx(0.3)
    assert hit.humanizing is True


def test_no_match_on_clean_text(lex):
    assert lex.find_modifiers("Trial set for March") == []


def test_punctuation_adjacent_terms_still_match(lex):
    hits = lex.find_modifiers("a quiet, gentle neighbor")
    terms = {h.term for h in hits}
    assert {"quiet", "gentle"} <= terms


def test_individuation_markers_split(lex):
    assert "wrestler" in lex.personal_details
    assert "immigrant" in lex.category_labels
    assert not (set(lex.personal_details) & set(lex.category_labels))


def test_agency_verb_classification(lex):
    assert lex.agency_class("shoots") == "agent_active"
    assert lex.agency_class("suspected in") == "agent_softening"
    assert lex.agency_class("nothing here") is None
