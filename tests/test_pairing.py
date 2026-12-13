"""Pairing: group headlines across outlets describing the same event.

v1 heuristic (DESIGN.md §8, §7): title-token cosine/Jaccard overlap
above threshold + within a time window. Deliberately conservative and
its false-pair rate is a published number, not a hidden assumption.
"""
import pytest
from datetime import datetime, timedelta, timezone

from rhetoscope.ingest import Headline
from rhetoscope.pairing import Pair, pair_headlines, title_overlap, tokenize

T = datetime(2026, 12, 12, 10, 0, tzinfo=timezone.utc)


def mk(title, outlet, offset_h=0):
    return Headline(title=title, outlet=outlet, published=T + timedelta(hours=offset_h))


def test_tokenize_drops_stopwords_and_punct():
    toks = tokenize("What We Know About the Suspect in the Mosque Shooting")
    assert "the" not in toks and "about" not in toks
    assert "mosque" in toks and "suspect" in toks


def test_tokenize_handles_curly_quotes():
    toks = tokenize("One Killed in \u2018Targeted Attack\u2019 at Mosque")
    assert "targeted" in toks and "attack" in toks


def test_title_overlap_high_for_same_event():
    a = "What We Know About the Suspect in the Mosque Shooting"
    b = "Milwaukee Mosque Shooting: What to Know About the Suspect"
    assert title_overlap(a, b) >= 0.5


def test_title_overlap_low_for_different_events():
    a = "Man suspected in mosque shooting was a quiet high school wrestler"
    b = "Sarah Huckabee Sanders Says MAGA Isn't Dead"
    assert title_overlap(a, b) < 0.2


def test_pair_finds_same_event_across_outlets():
    hs = [
        mk("One Killed in 'Targeted Attack' at Milwaukee Mosque, Police Say", "NYT"),
        mk("One killed in 'targeted attack' on Milwaukee Islamic center, police chief says", "WaPo"),
        mk("Sarah Huckabee Sanders Says MAGA Isn't Dead", "NYT"),
    ]
    pairs = pair_headlines(hs)
    assert len(pairs) == 1
    p = pairs[0]
    assert {p.a.outlet, p.b.outlet} == {"NYT", "WaPo"}
    assert isinstance(p, Pair)


def test_pair_requires_different_outlets():
    hs = [
        mk("Mosque shooting suspect in custody", "NYT"),
        mk("Mosque shooting suspect is in custody", "NYT"),
    ]
    assert pair_headlines(hs) == []


def test_pair_respects_time_window():
    hs = [
        mk("Mosque shooting suspect in custody", "NYT", 0),
        mk("Mosque shooting suspect is in custody", "WaPo", 72),
    ]
    assert pair_headlines(hs, window_hours=36) == []


def test_pairs_sorted_by_overlap_desc():
    hs = [
        mk("Milwaukee mosque shooting one killed targeted attack", "NYT"),
        mk("Milwaukee mosque shooting one killed targeted attack police", "WaPo"),
        mk("Milwaukee mosque shooting", "CNN"),
    ]
    pairs = pair_headlines(hs)
    scores = [p.overlap for p in pairs]
    assert scores == sorted(scores, reverse=True)


def test_pair_is_hashable_and_deduped():
    hs = [
        mk("Milwaukee mosque shooting one killed", "NYT"),
        mk("Milwaukee mosque shooting one killed", "WaPo"),
    ]
    pairs = pair_headlines(hs)
    assert len({(p.a.id, p.b.id) for p in pairs}) == len(pairs)
