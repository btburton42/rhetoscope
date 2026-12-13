"""AP baseline store: the neutral reference distribution (DESIGN.md §2).

The store persists a rolling corpus of AP headline scores so that
"outlet vs AP" becomes a measured z-score rather than a caller-supplied
integer. Persistence is local JSONL (gitignored: scraped wire copy is not
redistributed through the public repo).
"""
import json
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from rhetoscope.baseline import BaselineStore, MetricBaseline
from rhetoscope.ingest import Headline
from rhetoscope.lexicon import Lexicon

REPO = Path(__file__).resolve().parents[1]
CORE = REPO / "lexicons" / "core.yaml"
T = datetime(2026, 12, 12, 10, 0, tzinfo=timezone.utc)


@pytest.fixture
def lex() -> Lexicon:
    return Lexicon.load(CORE)


@pytest.fixture
def store(tmp_path) -> BaselineStore:
    return BaselineStore(tmp_path / "ap.jsonl")


def h(title, outlet="AP", offset_days=0):
    return Headline(title=title, outlet=outlet, published=T - timedelta(days=offset_days))


def test_append_then_load_round_trips(store):
    n = store.append([h("Suspect charged in fatal shooting at a mosque")])
    assert n == 1
    loaded = store.load()
    assert len(loaded) == 1
    assert loaded[0].title == "Suspect charged in fatal shooting at a mosque"
    assert loaded[0].published == T


def test_append_dedupes_by_content_id(store):
    first = store.append([h("One killed in targeted attack at mosque")])
    second = store.append([h("One killed in targeted attack at mosque")])
    assert first == 1
    assert second == 0     # nothing new added
    assert len(store.load()) == 1


def test_append_survives_reopen(tmp_path):
    p = tmp_path / "ap.jsonl"
    BaselineStore(p).append([h("Trade deal reached between Canada and India")])
    reopened = BaselineStore(p)
    assert reopened.sample_count() == 1


def test_non_ap_headlines_are_rejected(store):
    with pytest.raises(ValueError):
        store.append([h("Some headline", outlet="NYT")])


def test_corrupt_line_is_skipped_not_fatal(tmp_path):
    p = tmp_path / "ap.jsonl"
    s = BaselineStore(p)
    s.append([h("Valid headline about a shooting")])
    with p.open("a", encoding="utf-8") as f:
        f.write("{not json\n")
    assert len(s.load()) == 1


def test_retention_prunes_old_samples(store):
    store.append([h("Old headline about a shooting", offset_days=200)])
    store.append([h("Fresh headline about a mosque attack", offset_days=1)])
    kept = store.prune(retain_days=90)
    assert kept == 1
    assert "Fresh" in store.load()[0].title


def test_metric_baseline_statistics(lex, store):
    store.append([
        h("Suspect charged in fatal shooting at a mosque"),          # 0
        h("Beloved quiet wrestler accused in deadly attack"),        # 3 (beloved, quiet, wrestler)
        h("Popular coach accused in deadly attack"),                 # 2 (popular, coach)
    ])
    bl = store.baseline("humanization_count", lex)
    assert isinstance(bl, MetricBaseline)
    assert bl.n == 3
    assert bl.mean == pytest.approx(5 / 3)


def test_zscore_is_none_below_two_samples(lex, store):
    store.append([h("Suspect charged in fatal shooting at a mosque")])
    bl = store.baseline("humanization_count", lex)
    assert bl.z(5) is None


def test_zscore_is_none_when_distribution_has_no_spread(lex, store):
    store.append([
        h("Suspect charged in fatal shooting at a mosque"),
        h("Suspect charged in attack on worshippers"),
        h("Suspect charged in deadly mosque attack"),
    ])
    bl = store.baseline("humanization_count", lex)
    assert bl.stdev == 0.0
    assert bl.z(3) is None       # undefined, not infinite


def test_zscore_math(lex, store):
    store.append([
        h("Suspect charged in fatal shooting at a mosque"),                 # 0
        h("Beloved quiet wrestler accused in deadly attack"),               # 2
        h("Popular coach accused in deadly attack"),                        # 1
        h("Suspect charged in deadly mosque attack"),
    ])
    bl = store.baseline("humanization_count", lex)
    z = bl.z(bl.mean)
    assert z == pytest.approx(0.0)
    assert bl.z(bl.mean + bl.stdev) == pytest.approx(1.0)


def test_agency_baseline_ignores_unscoreable(lex, store):
    store.append([
        h("Shootings rose across the city"),                    # agency None
        h("Man opens fire at a mosque, kills two"),              # +1.0
        h("Violence erupted after the parade"),                  # -1.0
    ])
    bl = store.baseline("agency_score", lex)
    assert bl.n == 2                                             # None excluded
