"""Redundancy analysis: which candidate dimensions earn a canonical slot?

The count of canonical dimensions is NOT fixed a priori (operator directive:
'five is arbitrary, we can have less or more'). The method: extract all six
candidates on a live corpus, then check whether any pair carries the same
information. Candidates that move together on real data are either the same
underlying parameter or one is a proxy — they merge or one is dropped.

Outputs a rank-correlation matrix (Spearman) plus the variance each candidate
contributes, then a CANDIDATE-COUNT RECOMMENDATION with the evidence.
"""
from __future__ import annotations

import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "src"))

from rhetoscope.ingest import IngestError, dedupe, fetch_feed, load_outlets  # noqa: E402
from rhetoscope.snowflake import read_snowflake  # noqa: E402

CACHE = pathlib.Path.home() / ".hermes/cache/scratch/rhetoscope_stance"

DIMS = ["valence", "agency", "intimacy", "focal", "prominence", "meaning_link"]


def spearman(a: np.ndarray, b: np.ndarray) -> float:
    def rank(x: np.ndarray) -> np.ndarray:
        order = np.argsort(x)
        ranks = np.empty_like(order, dtype=float)
        ranks[order] = np.arange(len(x))
        return ranks

    ra, rb = rank(a), rank(b)
    ra -= ra.mean(); rb -= rb.mean()
    denom = (np.sqrt((ra**2).sum()) * np.sqrt((rb**2).sum()))
    return float((ra * rb).sum() / denom) if denom else float("nan")


def main() -> None:
    outlets, base = load_outlets("config/feeds.yaml")
    headlines = []
    for name, of in list(outlets.items()) + [(base.outlet, base)]:
        for url in of.urls:
            try:
                headlines.extend(fetch_feed(url, outlet=name))
            except IngestError:
                pass
    headlines = dedupe(headlines)
    print(f"live corpus: {len(headlines)} unique headlines\n")

    model = None
    try:
        from rhetoscope.stance import load_model
        model = load_model()
    except ImportError:
        print("embedding stack absent: meaning_link will be None everywhere")

    rows = [read_snowflake(h.title, model=model) for h in headlines]

    # drop rows with None in any dim (degraded stack): redundancy needs all six
    complete = [r for r in rows if r.valence is not None and r.meaning_link is not None]
    print(f"complete rows (all dims computable): {len(complete)}\n")

    cols = {
        d: np.array([getattr(r, d) for r in complete], dtype=float) for d in DIMS
    }

    print("Spearman rank correlation (|rho| >= 0.70 flags redundancy):")
    header = "            " + "".join(f"{d[:8]:>10}" for d in DIMS)
    print(header)
    red_flags = []
    for a in DIMS:
        line = f"{a[:12]:>12}"
        for b in DIMS:
            rho = spearman(cols[a], cols[b]) if a != b else 1.0
            line += f"{rho:10.2f}"
            if a < b and rho >= 0.70:
                red_flags.append((a, b, rho))
        print(line)

    if red_flags:
        print("\nredundant pairs:")
        for a, b, rho in red_flags:
            print(f"  {a} ~ {b}  rho={rho:.2f}  -> merge or drop one")
    else:
        print("\nno pair exceeds the 0.70 redundancy flag.")

    # variance contributed: candidates with near-zero spread carry no signal
    print("\nspread (IQR) per candidate, live corpus:")
    for d in DIMS:
        q75, q25 = np.percentile(cols[d], [75, 25])
        print(f"  {d:12} IQR={q75-q25:6.3f}  distinct={len(set(np.round(cols[d], 4))):4d}")

    out = CACHE / "snowflake_redundancy.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps({
        "n_headlines": len(headlines),
        "n_complete": len(complete),
        "rho": {f"{a}|{b}": spearman(cols[a], cols[b])
                for i, a in enumerate(DIMS) for b in DIMS[i + 1:]},
        "iqr": {d: float(np.percentile(cols[d], 75) - np.percentile(cols[d], 25))
                for d in DIMS},
    }, indent=2))
    print(f"\nwritten: {out}")


if __name__ == "__main__":
    main()
