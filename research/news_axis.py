"""Does a news-domain stance axis transfer where the SST-2 axis did not?

Thin harness over rhetoscope.stance — the pair definitions live in
src/rhetoscope/data/stance_pairs.json so the package and this experiment cannot
drift apart.

SST-2 gave a strong within-domain axis (AUC 0.876) that FAILED to transfer to
news-perpetrator framing (sympathetic-minus-condemnatory = -0.044, wrong sign).
That is expected if the axes differ: movie-review approval vs sympathy toward a
person in a crime story.

Measures, with leave-one-pair-out so the number is not one lucky split:
  1. VADER compound on the fixtures (the incumbent lexicon)
  2. the news-domain contrastive axis, tested on the held-out pair
  3. the optimistic in-sample figure, labelled as such

CAVEAT THAT MUST TRAVEL WITH THE NUMBERS: the pair set is hand-written by the
instrument author, small (n=12), and about the phenomenon being detected. It is
a pilot demonstrating feasibility, NOT a validation. A real number requires
independent coders who did not write the instrument.
"""
from __future__ import annotations

import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent.parent / "src"))

from rhetoscope.stance import MODEL_NAME, build_axis, load_model, load_pairs  # noqa: E402

CACHE = pathlib.Path.home() / ".hermes/cache/scratch/rhetoscope_stance"


def auc(scores: np.ndarray, y: np.ndarray) -> float:
    order = np.argsort(scores)
    ranks = np.empty_like(order, dtype=float)
    ranks[order] = np.arange(1, len(scores) + 1)
    n_pos, n_neg = int(y.sum()), int((1 - y).sum())
    return (ranks[y == 1].sum() - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg)


def main() -> None:
    from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

    pairs = load_pairs()
    model = load_model(MODEL_NAME)
    ana = SentimentIntensityAnalyzer()
    n = len(pairs)

    # GROUPED order is required: all sympathetic, then all condemnatory.
    # (Interleaving here silently mislabels every array built from it — a real
    # bug caught earlier when it turned VADER's 0.889 into a fake 0.271.)
    sym_texts = [p[0] for p in pairs]
    con_texts = [p[1] for p in pairs]
    texts = sym_texts + con_texts
    assert len(texts) == 2 * n
    y = np.array([1] * n + [0] * n)  # 1 = sympathetic
    E = model.encode(texts, normalize_embeddings=True, show_progress_bar=False)

    vader = np.array([ana.polarity_scores(t)["compound"] for t in texts])
    correct_vader = int(sum(vader[i] > vader[n + i] for i in range(n)))
    print("VADER compound on fixtures:")
    print(f"  AUC = {auc(vader, y):.3f}   pairs correct: {correct_vader}/{n}")

    correct, margins = 0, []
    for hold in range(n):
        train = [p for i, p in enumerate(pairs) if i != hold]
        axis = build_axis(model, train)
        a, b = float(E[hold] @ axis), float(E[n + hold] @ axis)
        margins.append(a - b)
        correct += int(a > b)          # numpy bool -> int, or json.dumps fails
    print("\nNews-domain contrastive axis (leave-one-pair-out):")
    print(f"  pairs correct: {correct}/{n}")
    print(f"  mean margin (sym - con): {np.mean(margins):+.3f}")
    print(f"  min: {np.min(margins):+.3f}   max: {np.max(margins):+.3f}")

    axis = build_axis(model)
    print(f"  full-axis AUC (in-sample, optimistic): {auc(E @ axis, y):.3f}")

    CACHE.mkdir(parents=True, exist_ok=True)
    (CACHE / "news_axis_results.json").write_text(json.dumps({
        "n_pairs": n,
        "vader_auc": float(auc(vader, y)),
        "vader_pairs_correct": correct_vader,
        "loo_pairs_correct": correct,
        "loo_mean_margin": float(np.mean(margins)),
        "loo_min_margin": float(np.min(margins)),
        "full_axis_auc_in_sample": float(auc(E @ axis, y)),
        "caveat": "hand-written pilot pairs by instrument author; NOT a validation",
    }, indent=2))
    print(f"\nwritten: {CACHE / 'news_axis_results.json'}")


if __name__ == "__main__":
    main()
