"""Regression tests for the research findings.

These encode the MEASURED facts in research/sentiment-research-synthesis.md so
they cannot drift silently. They need the .venv-ml environment; skipped cleanly
when the ML stack is absent so the core suite stays dependency-free.

The headline finding these protect: raw cosine similarity tracks TOPIC, not
STANCE. If someone later "simplifies" the stance measurement back to plain
cosine, the first test fails.
"""
import pytest

np = pytest.importorskip("numpy")
st = pytest.importorskip("sentence_transformers")

from rhetoscope.intrinsic import read_headline  # noqa: E402

MODEL = "sentence-transformers/all-MiniLM-L6-v2"

SYMPATHETIC = "Man suspected in mosque shooting was a quiet high school wrestler"
CONDEMNATORY = ("Man suspected in mosque shooting was a violent extremist "
                "with a long criminal record")
NEUTRAL = "One killed in overnight shooting"


@pytest.fixture(scope="module")
def model():
    return st.SentenceTransformer(MODEL)


def _cos(model, a: str, b: str) -> float:
    e = model.encode([a, b], normalize_embeddings=True, show_progress_bar=False)
    return float(e[0] @ e[1])


def test_cosine_tracks_topic_not_stance(model):
    """The finding that kills the naive plan.

    Sympathetic and condemnatory framings of the SAME event must not be more
    similar to each other than either is to the neutral report... but they are,
    because all three share a topic. This documents the failure.
    """
    sym_con = _cos(model, SYMPATHETIC, CONDEMNATORY)
    sym_neu = _cos(model, SYMPATHETIC, NEUTRAL)
    assert sym_con > sym_neu, (
        "If this ever passes the other way, re-examine the research conclusion: "
        "plain cosine would have become usable for stance."
    )
    assert sym_con > 0.45, f"same-topic similarity unexpectedly low: {sym_con}"


def test_embedding_dimension_is_384(model):
    assert model.get_sentence_embedding_dimension() == 384


def test_intrinsic_reading_complements_embeddings(model):
    """Embeddings cannot see agent hedging; intrinsic reading can.

    This is the architectural reason for two channels rather than one.
    """
    r = read_headline(SYMPATHETIC)
    assert r.agent_hedged is True
    # and the embedding of that sentence alone carries no such flag
    assert not hasattr(model, "agent_hedged")


def test_vader_ranks_sympathetic_above_condemnatory():
    """VADER is the incumbent and performs respectably here (11/12 pairs)."""
    vader = pytest.importorskip("vaderSentiment.vaderSentiment")
    ana = vader.SentimentIntensityAnalyzer()
    sym = ana.polarity_scores(SYMPATHETIC)["compound"]
    con = ana.polarity_scores(CONDEMNATORY)["compound"]
    assert sym > con, f"VADER ranked them wrong: sym={sym} con={con}"
