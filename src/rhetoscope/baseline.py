"""AP baseline store: the neutral reference distribution (DESIGN.md §2).

Persists a rolling corpus of AP headline scores and answers the only
question metric 5 needs: how far is a given outlet's score from what AP
writes? Storage is JSONL, deduped by content id, pruned by retention.

z is deliberately conservative: it is None (not infinite, not zero) when
the baseline has fewer than 2 samples or zero spread. A degenerate
reference distribution cannot support a claim, and returning a number
anyway would manufacture significance out of nothing.
"""
from __future__ import annotations

import json
import statistics
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .ingest import Headline
from .lexicon import Lexicon
from .metrics import score_headline

BASELINE_OUTLET = "AP"


@dataclass(frozen=True)
class MetricBaseline:
    metric: str
    n: int
    mean: float
    stdev: float

    def z(self, value: float) -> float | None:
        """Standard score, or None when the reference cannot support one."""
        if self.n < 2 or self.stdev == 0:
            return None
        return (value - self.mean) / self.stdev


class BaselineStore:
    """Append-only JSONL store of AP headline samples."""

    def __init__(self, path: str | Path):
        self.path = Path(path)

    # ---- persistence -------------------------------------------------

    def append(self, headlines: list[Headline]) -> int:
        """Append non-duplicate AP headlines. Returns count actually written."""
        if any(h.outlet != BASELINE_OUTLET for h in headlines):
            bad = sorted({h.outlet for h in headlines if h.outlet != BASELINE_OUTLET})
            raise ValueError(f"baseline store accepts only {BASELINE_OUTLET}; got {bad}")

        existing = {h.id for h in self.load()}
        new = [h for h in headlines if h.id not in existing]
        if not new:
            return 0
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open("a", encoding="utf-8") as f:
            for h in new:
                f.write(json.dumps({
                    "id": h.id,
                    "title": h.title,
                    "outlet": h.outlet,
                    "link": h.link,
                    "published": h.published.isoformat() if h.published else None,
                }) + "\n")
        return len(new)

    def load(self) -> list[Headline]:
        """Read samples, skipping unparseable lines rather than dying."""
        if not self.path.exists():
            return []
        out: list[Headline] = []
        seen: set[str] = set()
        for line in self.path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
                published = (
                    datetime.fromisoformat(rec["published"]) if rec.get("published") else None
                )
                h = Headline(
                    title=rec["title"],
                    outlet=rec["outlet"],
                    link=rec.get("link", ""),
                    published=published,
                )
            except (json.JSONDecodeError, KeyError, TypeError, ValueError):
                continue
            if h.id in seen:
                continue
            seen.add(h.id)
            out.append(h)
        return out

    def prune(self, retain_days: int) -> int:
        """Drop samples older than retain_days; returns survivors."""
        cutoff = datetime.now(timezone.utc) - timedelta(days=retain_days)
        kept = []
        for h in self.load():
            if h.published is None or h.published >= cutoff:
                kept.append(h)
        self.path.write_text(
            "".join(
                json.dumps({
                    "id": h.id,
                    "title": h.title,
                    "outlet": h.outlet,
                    "link": h.link,
                    "published": h.published.isoformat() if h.published else None,
                }) + "\n"
                for h in kept
            ),
            encoding="utf-8",
        )
        return len(kept)

    # ---- measurement -------------------------------------------------

    def sample_count(self) -> int:
        return len(self.load())

    def baseline(self, metric: str, lexicon: Lexicon) -> MetricBaseline:
        """Distribution of one metric across stored AP samples."""
        values: list[float] = []
        for h in self.load():
            score = score_headline(h.title, lexicon)
            raw = getattr(score, metric)
            if raw is None:
                continue
            values.append(float(raw))
        n = len(values)
        mean = statistics.fmean(values) if values else 0.0
        stdev = statistics.stdev(values) if n >= 2 else 0.0
        return MetricBaseline(metric=metric, n=n, mean=mean, stdev=stdev)
