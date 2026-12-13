"""Entity/fact-based pairing: match on what framing cannot change.

Token-overlap pairing fails precisely when framing diverges (different words
for the same event), which is the phenomenon under study. Named entities,
numbers and place names are invariant to framing, so they are the correct
matching key (research/calibration-finding.md).
"""
from datetime import datetime, timedelta, timezone

import pytest

from rhetoscope.ingest import Headline
from rhetoscope.pairing import Entities, extract_entities, pair_by_entities, pair_headlines

T = datetime(2026, 12, 12, 10, 0, tzinfo=timezone.utc)

NYT_SUSPECT = "What We Know About the Suspect in the Mosque Shooting"
AP_ATTACK = "19-year-old man kills 1 and wounds another in a 'targeted attack' at a Milwaukee mosque"
NYT_MIL = "One Killed in 'Targeted Attack' at Milwaukee Mosque, Police Say"
AP_SERIAL = "Huge blasts level Serbian explosives factory, killing at least 11"


def h(title, outlet, offset_h=0):
    return Headline(title=title, outlet=outlet, published=T + timedelta(hours=offset_h))


def test_extract_entities_finds_place():
    e = extract_entities(NYT_MIL)
    assert "milwaukee" in e.places


def test_extract_entities_finds_numbers():
    e = extract_entities(AP_ATTACK)
    assert "19" in e.numbers and "1" in e.numbers


def test_entity_dataclass_is_frozen():
    e = Entities(places=frozenset({"a"}), numbers=frozenset(), proper=frozenset())
    with pytest.raises(Exception):
        e.places = frozenset({"b"})


def test_geo_alone_does_not_pair():
    """Two unrelated stories in Michigan must not pair on 'Michigan'."""
    hs = [
        h("Michigan coach fires his assistants after a losing season", "AP"),
        h("Brian Kelly returns to college football at Western Michigan", "Fox News"),
    ]
    assert pair_by_entities(hs, min_shared=1) == []


def test_venue_alone_can_pair():
    """A specific venue is discriminative enough to carry a match."""
    hs = [
        h("What We Know About the Suspect in the Mosque Shooting", "NYT"),
        h("19-year-old man kills 1 in attack at a Milwaukee mosque", "AP"),
    ]
    assert len(pair_by_entities(hs, min_shared=1)) == 1


def test_serbian_matches_serbia_by_stem_word():
    """'Serbian' as a capitalized word must reach the Serbia gazetteer entry."""
    hs = [
        h("Blasts at Serbian Explosives Factory Kill at Least 11", "NYT"),
        h("Huge blasts level Serbian explosives factory, killing at least 11", "AP"),
    ]
    assert len(pair_by_entities(hs, min_shared=1)) == 1


def test_capitalized_one_is_not_a_key():
    """'One killed in...' is a count headline, not a proper noun."""
    assert "one" not in extract_entities("One killed in targeted attack at mosque").proper


def test_unrelated_count_headlines_do_not_pair():
    """Regression: 'One ...' was pairing a country-music podcast with a shooting."""
    hs = [
        h("Podcast: One country musician is calling for other artists to oppose assault rifles", "CNN"),
        h("One killed in 'targeted attack' on Milwaukee Islamic center, police chief says", "Washington Post"),
    ]
    assert pair_by_entities(hs, min_shared=1) == []


def test_generic_capitalized_words_are_not_keys():
    e = extract_entities("Mother's Day is around the corner. Here are 50+ thoughtful gifts she'll love")
    assert "mother" not in e.proper and "day" not in e.proper and "here" not in e.proper


def test_same_event_pairs_despite_divergent_wording():
    """The live failure case: 'suspect' vs '19-year-old man kills 1'."""
    hs = [h(NYT_SUSPECT, "NYT"), h(AP_ATTACK, "AP")]
    pairs = pair_by_entities(hs, min_shared=1)
    assert len(pairs) == 1
    p = pairs[0]
    assert {p.a.outlet, p.b.outlet} == {"NYT", "AP"}


def test_different_events_do_not_pair():
    hs = [h(NYT_MIL, "NYT"), h(AP_SERIAL, "AP")]
    assert pair_by_entities(hs, min_shared=1) == []


def test_numbers_alone_never_pair():
    """A shared digit is not a same-event signal on its own."""
    hs = [
        h("Three killed in overnight storm", "NYT"),
        h("Market closes up 3 points", "AP"),
    ]
    assert pair_by_entities(hs, min_shared=1) == []


def test_place_collision_no_longer_pairs():
    """Regression: 'Michigan' once paired two unrelated football stories.

    Geography alone is not an event key. Rescued only by a venue, a proper
    noun, or overlapping substance (see pair_by_entities).
    """
    hs = [
        h("Milwaukee mosque shooting leaves one dead", "NYT"),
        h("Milwaukee Bucks win by 1 in overtime", "AP"),
    ]
    pairs = pair_by_entities(hs, min_shared=1)
    assert pairs == [], "shared city alone must not establish same-event"


def test_pair_includes_shared_key_count():
    hs = [h(NYT_MIL, "NYT"), h(AP_ATTACK, "AP")]
    p = pair_by_entities(hs, min_shared=1)[0]
    assert p.shared >= 1
    assert isinstance(p.shared, int)


def test_entity_pairing_respects_window_and_outlet():
    hs = [h(NYT_SUSPECT, "NYT", 0), h(AP_ATTACK, "AP", 80)]
    assert pair_by_entities(hs, min_shared=1, window_hours=36) == []
    same_outlet = [h(NYT_SUSPECT, "NYT"), h(AP_ATTACK, "NYT")]
    assert pair_by_entities(same_outlet, min_shared=1) == []


def test_pair_headlines_accepts_strategy():
    hs = [h(NYT_SUSPECT, "NYT"), h(AP_ATTACK, "AP")]
    assert pair_headlines(hs, strategy="tokens") == []          # current failure
    assert len(pair_headlines(hs, strategy="entities", min_shared=1)) == 1
