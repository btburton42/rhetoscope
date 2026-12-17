"""Voice is measured from a dependency parse, not a regex.

These tests pin the behaviour the regex could never produce: by-phrase
headlines (agent named, victim in subject position) and reduced passives.
The old `_PASSIVE` regex scored 0/18 by-phrase headlines; the parse-based
rule in grammar.py flags them.
"""
import pytest

from rhetoscope.grammar import voice_note
from rhetoscope.intrinsic import read_headline


@pytest.mark.parametrize(
    "headline,agent",
    [
        ("Man Shot by ICE Agent in Austin Pleads Guilty to Assaulting Officer", "Agent"),
        ("Driver shot by federal agent in San Francisco shouted death threats", "agent"),
        ("Repeated gunshots fired on live TV as ex-lawmaker shot by assassins", "assassins"),
        ("Suspect in Air Force base bombing attempt expelled from China, arrested by FBI", "FBI"),
    ],
)
def test_by_phrase_is_passive_and_names_the_agent(headline, agent):
    v = voice_note(headline)
    assert v.passive is True
    assert agent in v.agents, f"expected by-agent {agent!r}, got {v.agents}"


def test_agentless_reduced_passive_is_passive():
    v = voice_note("One killed in overnight shooting")
    assert v.passive is True
    assert v.agents == ()  # nothing names the actor: that is the point


def test_active_relative_clause_is_not_passive():
    """'claims Trump made' has nsubj Trump: active, must not flag as passive."""
    r = read_headline("FACT FOCUS: A look at false and misleading claims Trump made at the G20 summit")
    assert r.passive is False


def test_active_transitive_is_not_passive():
    r = read_headline("Man opens fire at Milwaukee mosque, killing two")
    assert r.passive is False
    assert r.agent_type == "named_actor"


def test_voice_agents_round_trip_through_as_dict():
    d = read_headline("Man Shot by ICE Agent in Austin Pleads Guilty to Assaulting Officer").as_dict()
    assert d["voice_agents"] == ["Agent"]


def test_by_phrase_marks_agent_present_even_without_active_verb():
    """'nurse killed by suspected drunken driver' names an actor via by-phrase.

    The subject is the victim, not the actor, so agent_present must come from
    the grammar, not from an _ACTIVE-style verb+person pattern.
    """
    r = read_headline(
        "Beloved California ER nurse, 28, killed by suspected drunken driver "
        "during Hawaii family visit: police"
    )
    assert r.passive is True
    assert r.agent_present is True
    assert r.voice_agents  # ('driver',)
    # trailing ': police' is a source tag, not an institution actor
    assert r.agent_type == "softened"


def test_missing_parser_fails_loudly_not_silently(monkeypatch):
    """A missing parser must raise, not read as 'not passive'.

    Silent False inflates snowflake._agency and inverts the pre-registered
    anchor ladder, so the failure mode is a hard error with a fix in the text.
    """
    import rhetoscope.grammar as g

    def boom():
        raise ImportError("no spacy")

    monkeypatch.setattr(g, "_load_model", boom)
    with pytest.raises(RuntimeError, match="spaCy"):
        g.voice_note("Man Shot by ICE Agent")
