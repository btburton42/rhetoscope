"""Stance probe: can an embedding measure STANCE rather than TOPIC?

The negative result this must confirm: raw cosine similarity between two
headlines tracks their topic, not their evaluative stance. Demonstrated on our
own fixtures — "quiet high school wrestler" sits CLOSER to "violent extremist,
long criminal record" (0.5236) than to the neutral statement of the same event
(0.3201).

The positive result this must establish: a LABELED direction recovers stance.
Fit a projection on labelled sentence sentiment (SST-2), then measure the
projection of the neutral-minus-sympathetic difference on our fixtures.

Everything here runs on CPU with numpy only — no training, no fine-tuning.
"""
from __future__ import annotations

import json
import pathlib
import urllib.request

import numpy as np

CACHE = pathlib.Path.home() / ".hermes/cache/scratch/rhetoscope_stance"
CACHE.mkdir(parents=True, exist_ok=True)

GLUE_URLS = {
    "train": "https://raw.githubusercontent.com/PrincetonML/SIF/master/WordEmbeddings/data/sst2/train.txt",
}


# ---------------------------------------------------------------- data

def load_sst2() -> tuple[list[str], np.ndarray, list[str], np.ndarray]:
    """SST-2 binary. Uses the HF datasets-server JSON API, no auth needed."""
    base = ("https://datasets-server.huggingface.co/rows?dataset=SetFit%2Fsst2"
            "&config=default&split={split}&offset={off}&length=100")

    def fetch(split: str, want: int):
        texts, labels, off = [], [], 0
        while len(texts) < want:
            path = CACHE / f"sst2_{split}_{off}.json"
            if not path.exists():
                with urllib.request.urlopen(base.format(split=split, off=off),
                                            timeout=60) as r:
                    path.write_bytes(r.read())
            rows = json.loads(path.read_text())["rows"]
            if not rows:
                break
            for row in rows:
                texts.append(row["row"]["text"])
                labels.append(row["row"]["label"])
            off += 100
        return texts, np.array(labels)

    tr_t, tr_y = fetch("train", 6000)
    te_t, te_y = fetch("test", 1800)
    return tr_t, tr_y, te_t, te_y


# ---------------------------------------------------------------- probe

def stance_axis(emb: np.ndarray, y: np.ndarray) -> np.ndarray:
    """Unit direction from negative centroid to positive centroid. Labeled."""
    pos = emb[y == 1].mean(axis=0)
    neg = emb[y == 0].mean(axis=0)
    v = pos - neg
    return v / np.linalg.norm(v)


def auc(scores: np.ndarray, y: np.ndarray) -> float:
    """Rank-based AUC — no sklearn dependency."""
    order = np.argsort(scores)
    ranks = np.empty_like(order, dtype=float)
    ranks[order] = np.arange(1, len(scores) + 1)
    n_pos, n_neg = int(y.sum()), int((1 - y).sum())
    return (ranks[y == 1].sum() - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg)


def main() -> None:
    from sentence_transformers import SentenceTransformer

    model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
    tr_t, tr_y, te_t, te_y = load_sst2()
    print(f"SST-2: train={len(tr_t)} test={len(te_t)}")

    E_tr = model.encode(tr_t, normalize_embeddings=True, batch_size=32,
                        show_progress_bar=False)
    E_te = model.encode(te_t, normalize_embeddings=True, batch_size=32,
                        show_progress_bar=False)

    axis = stance_axis(E_tr, tr_y)

    # --- baseline 1: raw cosine to a single positive anchor sentence
    anchor = model.encode(
        ["a stirring, funny and transporting film"], normalize_embeddings=True
    )[0]
    raw_auc = auc(E_te @ anchor, te_y)

    # --- baseline 2: VADER compound (the incumbent lexicon)
    try:
        from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

        ana = SentimentIntensityAnalyzer()
        vader = np.array([ana.polarity_scores(t)["compound"] for t in te_t])
        vader_auc = auc(vader, te_y)
    except ImportError:
        vader_auc = float("nan")

    # --- probe
    probe_auc = auc(E_te @ axis, te_y)

    print(f"\nAUC on held-out SST-2 test ({len(te_t)} sentences):")
    print(f"  raw cosine to one positive anchor : {raw_auc:.3f}")
    print(f"  VADER compound                    : {vader_auc:.3f}")
    print(f"  labeled stance axis (probe)       : {probe_auc:.3f}")

    # --- the fixture test: does the probe see the difference raw cosine missed?
    print("\nFixture stance projections (higher = more approving of subject):")
    fixtures = {
        "quiet wrestler (sympathetic)":
            "Man suspected in mosque shooting was a quiet high school wrestler",
        "violent extremist (condemnatory)":
            "Man suspected in mosque shooting was a violent extremist with a long criminal record",
        "neutral same event":
            "One killed in overnight shooting",
        "buoyant neighbour (sympathetic)":
            "Suspect in deadly attack was a beloved father of three and youth coach",
        "cold killer (condemnatory)":
            "Suspect in deadly attack was a calculating killer who showed no remorse",
    }
    F = model.encode(list(fixtures.values()), normalize_embeddings=True)
    proj = F @ axis
    for (name, _), p, row in zip(fixtures.items(), proj, F):
        print(f"  {p:+.3f}  {name}")

    sym = proj[0] - proj[1]
    print(f"\n  sympathetic - condemnatory (same event): {sym:+.3f}")
    print("  sign should be POSITIVE if the axis recovers sympathy,")
    print("  and raw cosine got this backwards (0.524 same-topic).")

    out = CACHE / "stance_results.json"
    out.write_text(json.dumps({
        "n_train": len(tr_t), "n_test": len(te_t),
        "auc_raw_cosine": raw_auc, "auc_vader": vader_auc, "auc_probe": probe_auc,
        "fixture_projections": {k: float(v) for k, v in zip(fixtures, proj)},
    }, indent=2))
    print(f"\nwritten: {out}")


if __name__ == "__main__":
    main()
