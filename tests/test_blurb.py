"""Blurb composer: Comparison -> tweet-shaped measurement post.

The rhetorical contract (DESIGN.md §6): report the measurement, link both
texts, never accuse. The juxtaposition does the arguing.
"""
from pathlib import Path

import pytest

from rhetoscope.blurb import compose, compose_pair
from rhetoscope.lexicon import Lexicon
from rhetoscope.metrics import compare, score_headline

CORE = Path(__file__).resolve().parents[1] / "lexicons" / "core.yaml"


@pytest.fixture
def lex() -> Lexicon:
    return Lexicon.load(CORE)


WRESTLER = "Man suspected in mosque shooting was a quiet high school wrestler"
NEUTRAL = "Suspect charged in attack on worshippers"
CONTROL_PAIR = "Suspect charged in fatal shooting at a mosque"


def test_compose_pair_is_under_500_chars(lex):
    d = compare(score_headline(WRESTLER, lex), score_headline(CONTROL_PAIR, lex))
    post = compose_pair(outlet_a="Test Times", headline_a=WRESTLER,
                        outlet_b="AP", headline_b=CONTROL_PAIR, delta=d, link="https://example.org/card")
    assert 0 < len(post) <= 500, f"{len(post)} chars"


def test_compose_pair_uses_measured_language(lex):
    d = compare(score_headline(WRESTLER, lex), score_headline(CONTROL_PAIR, lex))
    post = compose_pair(outlet_a="Test Times", headline_a=WRESTLER,
                        outlet_b="AP", headline_b=CONTROL_PAIR, delta=d, link="https://example.org/card")
    banned = ["racist", "bigot", "bias outlet", "hate"]
    for word in banned:
        assert word not in post.lower(), f"accusation language leaked: {word}"
    assert "humaniz" in post.lower()
    assert WRESTLER in post and CONTROL_PAIR in post


def test_compose_pair_includes_link(lex):
    d = compare(score_headline(WRESTLER, lex), score_headline(CONTROL_PAIR, lex))
    post = compose_pair(outlet_a="Test Times", headline_a=WRESTLER,
                        outlet_b="AP", headline_b=CONTROL_PAIR, delta=d, link="https://example.org/card")
    assert "https://example.org/card" in post


def test_compose_pair_when_no_signal(lex):
    """Identical treatment → bot returns None, not an accusation-shaped nothing."""
    a = score_headline(NEUTRAL, lex)
    d = compare(a, score_headline(NEUTRAL, lex))
    post = compose_pair(outlet_a="A", headline_a=NEUTRAL,
                        outlet_b="B", headline_b=NEUTRAL, delta=d, link="https://example.org/card")
    assert post is None


def test_compose_pair_agency_only_signal(lex):
    """When humanization is equal but agency differs, the blurb reports agency."""
    a = score_headline("Man opens fire at a mosque, kills two", lex)
    b = score_headline("Shooting at a mosque leaves two dead", lex)
    d = compare(a, b)
    assert d.humanization_delta == 0
    post = compose_pair(outlet_a="A", headline_a=a.text,
                        outlet_b="B", headline_b=b.text, delta=d, link="https://example.org/card")
    assert post is not None
    assert any(k in post.lower() for k in ("agency", "passive", "fram"))


def test_compose_pair_small_signal_still_composes(lex):
    """compose_pair composes; publication gating happens upstream."""
    a = score_headline("Beloved quiet wrestler accused in deadly attack", lex)  # 3 humanizing
    b = score_headline("Popular coach accused in deadly attack", lex)  # 2 humanizing
    d = compare(a, b)
    post = compose_pair(outlet_a="A", headline_a=a.text,
                        outlet_b="B", headline_b=b.text, delta=d, link="https://x.co/1")
    assert post is not None


def test_compose_single_not_exposed(lex):
    """v1 surface is pair-only; single-headline compose is internal."""
    s = score_headline(WRESTLER, lex)
    with pytest.raises(NotImplementedError):
        compose(s)
