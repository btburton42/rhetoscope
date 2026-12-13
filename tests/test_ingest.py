"""Ingest: RSS -> Headline records. Offline tests use fixture XML;
one live test is marked and skippable so CI stays hermetic."""
from pathlib import Path

import pytest

from rhetoscope.ingest import Headline, parse_feed, load_outlets

REPO = Path(__file__).resolve().parents[1]

MINIMAL_RSS = """<?xml version="1.0" encoding="UTF-8"?>
<rss version="2.0"><channel>
<title>Test Feed &gt; Top Stories</title>
<item><title>Man suspected in mosque shooting was a quiet high school wrestler</title>
<link>https://example.org/a</link><pubDate>Tue, 12 Dec 2026 10:00:00 GMT</pubDate></item>
<item><title>ICE claims authority to investigate its own shootings</title>
<link>https://example.org/b</link><pubDate>Tue, 12 Dec 2026 11:00:00 GMT</pubDate></item>
</channel></rss>"""


def test_parse_feed_returns_headlines():
    hs = parse_feed(MINIMAL_RSS, outlet="Test Times")
    assert len(hs) == 2
    assert isinstance(hs[0], Headline)
    assert hs[0].outlet == "Test Times"


def test_html_entities_are_unescaped():
    hs = parse_feed(MINIMAL_RSS, outlet="Test Times")
    assert "quiet high school wrestler" in hs[0].title


def test_pubdate_parsed():
    hs = parse_feed(MINIMAL_RSS, outlet="Test Times")
    assert hs[0].published is not None
    assert hs[0].published.year == 2026


def test_malformed_xml_raises_ingest_error():
    from rhetoscope.ingest import IngestError
    with pytest.raises(IngestError):
        parse_feed("<rss><channel><item>NOT CLOSED", outlet="X")


def test_missing_title_item_skipped():
    rss = MINIMAL_RSS.replace(
        "<title>ICE claims authority to investigate its own shootings</title>", ""
    )
    hs = parse_feed(rss, outlet="Test Times")
    assert len(hs) == 1


def test_load_outlets_returns_four_plus_baseline():
    outlets, baseline = load_outlets(REPO / "config" / "feeds.yaml")
    assert baseline.outlet == "AP"
    assert set(outlets) == {"NYT", "Fox News", "Washington Post", "CNN"}


def test_headline_dedupe_by_title():
    from rhetoscope.ingest import dedupe
    hs = parse_feed(MINIMAL_RSS, outlet="Test Times")
    doubled = hs + hs
    assert len(dedupe(doubled)) == 2


def test_headline_has_stable_id():
    hs = parse_feed(MINIMAL_RSS, outlet="Test Times")
    assert hs[0].id and hs[0].id == hs[0].id
    same = parse_feed(MINIMAL_RSS, outlet="Test Times")[0]
    assert same.id == hs[0].id   # id derived from content, stable across runs


def test_title_suffix_stripped_from_google_news_ap():
    from rhetoscope.ingest import clean_title
    assert clean_title("Trade deal reached - AP News") == "Trade deal reached"
    assert clean_title("Trade deal reached \u2013 AP News") == "Trade deal reached"


def test_suffix_strip_does_not_eat_legit_dashes():
    from rhetoscope.ingest import clean_title
    assert clean_title("Man - 24 - charged in shooting") == "Man - 24 - charged in shooting"


def test_near_duplicate_titles_collapse():
    from rhetoscope.ingest import dedupe
    a = Headline(title="Ohio State's Jeremiah Smith wins Heisman Trophy", outlet="AP")
    b = Headline(title="Ohio State's Jeremiah Smith wins Heisman Trophy - AP News", outlet="AP")
    assert len(dedupe([a, b])) == 1


@pytest.mark.network
def test_live_nyt_feed_yields_headlines():
    from rhetoscope.ingest import fetch_feed
    hs = fetch_feed("https://rss.nytimes.com/services/xml/rss/nyt/US.xml", outlet="NYT")
    assert len(hs) >= 5
    assert all(h.title for h in hs)
