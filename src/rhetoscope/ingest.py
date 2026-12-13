"""Ingest: RSS feeds -> Headline records.

Hardened for the feeds verified in research/infrastructure.md: HTML
entities in titles, `rss` 2.0 and RDF/Atom-ish variants, malformed XML,
missing titles. Network failures raise IngestError rather than
returning partial silence.
"""
from __future__ import annotations

import hashlib
import html
import re
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

import yaml


class IngestError(RuntimeError):
    pass


@dataclass(frozen=True)
class Headline:
    title: str
    outlet: str
    link: str = ""
    published: datetime | None = None

    @property
    def id(self) -> str:
        """Stable content-derived id: same headline text -> same id across runs."""
        basis = f"{self.outlet}|{self.title}".encode("utf-8")
        return hashlib.sha1(basis).hexdigest()[:16]


@dataclass(frozen=True)
class OutletFeeds:
    outlet: str
    urls: tuple[str, ...]


def _localname(tag: str) -> str:
    return tag.rsplit("}", 1)[-1].lower()


def _parse_date(raw: str | None) -> datetime | None:
    if not raw:
        return None
    raw = raw.strip()
    try:
        dt = parsedate_to_datetime(raw)
    except (TypeError, ValueError):
        try:
            dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        except ValueError:
            return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt


_TITLE_SUFFIX = re.compile(r"\s+[-\u2013\u2014]\s+(?:AP News|AP|Associated Press|Reuters|CNN|NYT)\s*$", re.IGNORECASE)
_WORD = re.compile(r"[a-z0-9']+")


def clean_title(title: str) -> str:
    """Strip outlet suffixes Google News appends ('... - AP News')."""
    return _TITLE_SUFFIX.sub("", title).strip()


def parse_feed(xml_text: str, outlet: str) -> list[Headline]:
    """Parse RSS 2.0 / RDF feed text into Headlines. Malformed -> IngestError."""
    if not xml_text or not xml_text.strip():
        raise IngestError(f"{outlet}: empty feed body")
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as exc:
        raise IngestError(f"{outlet}: malformed XML: {exc}") from exc

    out: list[Headline] = []
    for item in root.iter():
        if _localname(item.tag) not in ("item", "entry"):
            continue
        title, link, pub = None, "", None
        for child in item:
            name = _localname(child.tag)
            text = (child.text or "").strip()
            if name == "title":
                title = html.unescape(text)
            elif name == "link":
                link = text or child.get("href", "") or ""
            elif name in ("pubdate", "published", "updated", "date"):
                pub = _parse_date(text) or pub
        if not title:
            continue  # a headline with no title is not a headline
        out.append(Headline(title=clean_title(title), outlet=outlet, link=link, published=pub))
    if not out:
        raise IngestError(f"{outlet}: parsed zero items — feed shape changed?")
    return out


def fetch_feed(url: str, outlet: str, timeout: int = 25, user_agent: str | None = None) -> list[Headline]:
    ua = user_agent or "rhetoscope/0.0.1 (headline measurement research)"
    req = urllib.request.Request(url, headers={"User-Agent": ua})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            body = resp.read()
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise IngestError(f"{outlet}: fetch failed for {url}: {exc}") from exc
    return parse_feed(body.decode("utf-8", errors="replace"), outlet=outlet)


def _norm_key(title: str) -> str:
    """Aggressive normalization for near-duplicate detection only."""
    return " ".join(_WORD.findall(clean_title(title).lower()))


def dedupe(headlines: list[Headline]) -> list[Headline]:
    """Collapse exact and near-duplicate titles within an outlet.

    Republishing through mirrors (Flipboard, Google News) yields the same
    story with cosmetic differences; a duplicate baseline sample would
    double-count AP's framing and skew every z-score.
    """
    seen_ids: set[str] = set()
    seen_norm: set[tuple[str, str]] = set()
    out: list[Headline] = []
    for h in headlines:
        norm = (_norm_key(h.title), h.outlet)
        if h.id in seen_ids or norm in seen_norm:
            continue
        seen_ids.add(h.id)
        seen_norm.add(norm)
        out.append(h)
    return out


def load_outlets(path: str | Path) -> tuple[dict[str, OutletFeeds], OutletFeeds]:
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    base = raw["baseline"]
    baseline = OutletFeeds(outlet=base["outlet"], urls=tuple(base["urls"]))
    outlets = {
        name: OutletFeeds(outlet=name, urls=tuple(spec["urls"]))
        for name, spec in raw["outlets"].items()
    }
    return outlets, baseline
