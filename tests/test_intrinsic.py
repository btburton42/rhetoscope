"""Intrinsic reading: a headline interpreted standing alone.

ARCHITECTURAL CONSTRAINT (user directive 2026-12-13): every score must be a
pure function of a single headline string. No baseline, no reference corpus,
no comparison to another outlet. A reading the reader cannot reproduce from
the headline itself is not a finding.

The two things this measures that a lexicon count could not:
  1. agent structure  — is responsibility grammatically recoverable?
  2. attention allocation — what did the headline spend its words on, and
     attached to whom (suspect or victim)?
"""
from datetime import datetime, timezone

import pytest

from rhetoscope.intrinsic import IntrinsicReading, read_headline

# ---- the two user fixtures, read in isolation -------------------------

ICE = "ICE claims authority to investigate its own shootings"
WRESTLER = "Man suspected in mosque shooting was a quiet high school wrestler"
VICTIM_GUARD = "Mosque shooting victim was working his first day as a volunteer security guard"


def test_reading_is_a_pure_function_of_one_string():
    a = read_headline(WRESTLER)
    b = read_headline(WRESTLER)
    assert a == b
    assert a.text == WRESTLER


def test_reading_needs_no_corpus_or_second_headline():
    """The signature itself is the guarantee: one argument, no context."""
    import inspect

    params = list(inspect.signature(read_headline).parameters)
    assert params == ["text"], f"read_headline must take only the headline, got {params}"


def test_ice_agent_is_present_and_active():
    r = read_headline(ICE)
    assert r.agent_present is True
    assert r.passive is False
    assert r.agent_type == "institution"


def test_ice_flags_self_referential_authority():
    """'its own' is an intrinsic marker: the actor claims jurisdiction over itself."""
    r = read_headline(ICE)
    assert r.self_reference is True


def test_wrestler_agent_is_softened_not_asserted():
    r = read_headline(WRESTLER)
    assert r.agent_type == "softened"      # 'suspected in', not 'did'
    assert r.agent_present is True


def test_wrestler_devotes_most_detail_to_the_person():
    r = read_headline(WRESTLER)
    assert r.person_detail_words >= 3       # quiet, high school, wrestler
    assert r.event_detail_words == 1        # 'shooting' — the event is named once
    assert r.person_share > 0.7             # 3 person terms vs 1 event term


def test_wrestler_detail_attaches_to_suspect_not_victim():
    r = read_headline(WRESTLER)
    assert r.detail_subject == "suspect"
    assert "occupation" in r.slots
    assert "affect" in r.slots


def test_victim_guard_detail_attaches_to_victim():
    """The humanizing words here belong to the victim — must not be read as
    sympathetic treatment of an offender."""
    r = read_headline(VICTIM_GUARD)
    assert r.detail_subject == "victim"
    assert "occupation" in r.slots


def test_bare_violence_has_no_recoverable_agent():
    r = read_headline("One killed in overnight shooting")
    assert r.agent_present is False
    assert r.passive is True
    assert r.obfuscation_flags


def test_active_agent_needs_no_obfuscation_flag():
    r = read_headline("Man opens fire at Milwaukee mosque, killing two")
    assert r.agent_present is True
    assert r.passive is False
    assert r.agent_type == "named_actor"


def test_nominalization_detected():
    r = read_headline("The destruction of the mosque followed months of threats")
    assert r.nominalized is True


def test_intransitive_violence_detected():
    r = read_headline("Violence erupted outside the courthouse")
    assert r.intransitive is True
    assert r.agent_present is False


def test_obfuscation_index_is_zero_for_transparent_headline():
    r = read_headline("Man opens fire at Milwaukee mosque, killing two")
    assert r.obfuscation_index == 0


def test_obfuscation_index_counts_distinct_devices():
    r = read_headline("One killed in overnight shooting")   # passive/no-agent
    assert r.obfuscation_index >= 1


def test_reading_is_deterministic_across_process_state(tmp_path, monkeypatch):
    """No hidden dependence on cwd, clock, or files."""
    first = read_headline(ICE)
    monkeypatch.chdir(tmp_path)
    assert read_headline(ICE) == first


def test_reading_serialises_for_the_stat_card():
    d = read_headline(WRESTLER).as_dict()
    assert d["text"] == WRESTLER
    assert isinstance(d["slots"], list)
    assert "obfuscation_index" in d


def test_every_reading_carries_its_own_evidence():
    """A finding must cite the words that produced it, not just a number."""
    r = read_headline(WRESTLER)
    assert r.person_detail_terms                # the actual matched words
    assert "quiet" in r.person_detail_terms


def test_empty_and_whitespace_input_do_not_crash():
    for bad in ("", "   ", "\n"):
        r = read_headline(bad)
        assert r.agent_present is False
        assert r.person_share == 0.0
