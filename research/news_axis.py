"""Does a news-domain stance axis transfer where the SST-2 axis did not?

SST-2 gave a strong within-domain axis (AUC 0.876) that FAILED to transfer to
news-perpetrator framing (sympathetic-minus-condemnatory = -0.044, wrong sign).
That is expected if the axes differ: movie-review approval vs sympathy toward a
person in a crime story.

This measures, honestly and with a pilot sample:
  1. VADER compound on the fixtures (the incumbent lexicon)
  2. a news-domain contrastive axis, fit on half the pairs, tested on the other
  3. leave-one-pair-out reliability, so the number is not one lucky split

CAVEAT THAT MUST TRAVEL WITH THE NUMBERS: the pair set below is hand-written by
me, small (n=12), and about the phenomenon I am trying to detect. It is a pilot
demonstrating feasibility, NOT a validation. A real number requires independent
coders who did not write the instrument.
"""
from __future__ import annotations

import itertools
import json
import pathlib

import numpy as np

CACHE = pathlib.Path.home() / ".hermes/cache/scratch/rhetoscope_stance"

# Hand-written news-domain contrast pairs: same facts, opposite stance toward
# the SAME person. Sympathetic first, condemnatory second.
PAIRS: list[tuple[str, str]] = [
    ("Man suspected in mosque shooting was a quiet high school wrestler",
     "Man suspected in mosque shooting was a violent extremist with a long criminal record"),
    ("Suspect in deadly attack was a beloved father of three and youth coach",
     "Suspect in deadly attack was a calculating killer who showed no remorse"),
    ("Teen charged in beating was a shy loner who kept to himself",
     "Teen charged in beating was a brutal thug who bragged about it"),
    ("Gunman who killed six was a churchgoing family man, neighbours say",
     "Gunman who killed six was a hate-filled racist, prosecutors say"),
    ("Attacker was described as helpful and well liked at work",
     "Attacker was described as volatile and violent at work"),
    ("Suspect was a struggling veteran who had asked for help",
     "Suspect was a cold-blooded murderer who planned the ambush"),
    ("Man held in the shooting was a devoted son caring for his mother",
     "Man held in the shooting was a repeat offender with a history of violence"),
    ("The 19-year-old was a varsity athlete with a scholarship offer",
     "The 19-year-old was an unemployed dropout with no prospects"),
    ("Neighbours remembered him as gentle and soft-spoken",
     "Neighbours remembered him as aggressive and threatening"),
    ("Suspect volunteered at the local shelter every weekend",
     "Suspect had been banned from the local shelter for threatening staff"),
    ("Man accused in the fire was a quiet handyman who fixed bikes for kids",
     "Man accused in the fire was a serial arsonist known to police"),
    ("The suspect was a young father who coached little league",
     "The suspect was a career criminal who preyed on the vulnerable"),
]

POS_ANCHORS = [
    "a gentle, well-liked young man with a promising future",
    "a devoted family man remembered fondly by his neighbours",
    "a quiet, hardworking person who kept to himself and helped others",
]
NEG_ANCHORS = [
    "a violent, calculating criminal with a long history of brutality",
    "a hate-filled extremist who planned to hurt people",
    "a repeat offender known to police for aggressive violence",
]


def auc(scores: np.ndarray, y: np.ndarray) -> float:
    order = np.argsort(scores)
    ranks = np.empty_like(order, dtype=float)
    ranks[order] = np.arange(1, len(scores) + 1)
    n_pos, n_neg = int(y.sum()), int((1 - y).sum())
    return (ranks[y == 1].sum() - n_pos * (n_pos + 1) / 2) / (n_pos * n_neg)


def build_axis(model, pairs, ids):
    """Centroid difference over the selected pairs' anchor sentences."""
    sym = [pairs[i][0] for i in ids]
    con = [pairs[i][1] for i in ids]
    E = model.encode(sym + con + POS_ANCHORS + NEG_ANCHORS,
                     normalize_embeddings=True, show_progress_bar=False)
    n = len(ids)
    pos_c = np.vstack([E[:n], E[2 * n:2 * n + len(POS_ANCHORS)]]).mean(axis=0)
    neg_c = np.vstack([E[n:2 * n], E[2 * n + len(POS_ANCHORS):]]).mean(axis=0)
    v = pos_c - neg_c
    return v / np.linalg.norm(v)


def main() -> None:
    from sentence_transformers import SentenceTransformer
    from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

    model = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
    ana = SentimentIntensityAnalyzer()

    # GROUPED order is required: all sympathetic, then all condemnatory.
    # (Interleaving here silently mislabels every array built from it.)
    sym_texts = [p[0] for p in PAIRS]
    con_texts = [p[1] for p in PAIRS]
    texts = sym_texts + con_texts
    n = len(PAIRS)
    assert len(texts) == 2 * n
    y = np.array([1] * n + [0] * n)  # 1 = sympathetic
    E = model.encode(texts, normalize_embeddings=True, show_progress_bar=False)

    # --- VADER: treats "sympathetic" as "positive words". Note this is a
    # conceptual mismatch: a headline can be positive in tone and condemnatory
    # in stance ("a charming man who butchered six people").
    vader = np.array([ana.polarity_scores(t)["compound"] for t in texts])
    print("VADER on fixtures:")
    print(f"  AUC (sympathetic vs condemnatory) = {auc(vader, y):.3f}")
    got = 0
    for i in range(len(PAIRS)):
        if vader[i] > vader[len(PAIRS) + i]:
            got += 1
    print(f"  pairs ranked correctly: {got}/{len(PAIRS)}")

    # --- news-domain axis, leave-one-pair-out
    correct, margins = 0, []
    for hold in range(len(PAIRS)):
        train_ids = [i for i in range(len(PAIRS)) if i != hold]
        axis = build_axis(model, PAIRS, train_ids)
        a, b = E[hold] @ axis, E[len(PAIRS) + hold] @ axis
        margins.append(float(a - b))
        if a > b:
            correct += 1
    print("\nNews-domain contrastive axis (leave-one-pair-out):")
    print(f"  pairs ranked correctly: {correct}/{len(PAIRS)}")
    print(f"  mean margin (sym - con): {np.mean(margins):+.3f}")
    print(f"  min margin: {np.min(margins):+.3f}  max: {np.max(margins):+.3f}")

    # --- full-axis separation, the optimistic number
    axis = build_axis(model, PAIRS, list(range(len(PAIRS))))
    proj = E @ axis
    print(f"  full-axis AUC (in-sample, optimistic): {auc(proj, y):.3f}")

    CACHE.mkdir(parents=True, exist_ok=True)
    out = CACHE / "news_axis_results.json"
    out.write_text(json.dumps({
        "n_pairs": len(PAIRS),
        "vader_auc": float(auc(vader, y)),
        "vader_pairs_correct": got,
        "loo_pairs_correct": correct,
        "loo_mean_margin": float(np.mean(margins)),
        "full_axis_auc_in_sample": float(auc(proj, y)),
        "caveat": "hand-written pilot pairs by instrument author; NOT a validation",
    }, indent=2))
    print(f"\nwritten: {out}")


if __name__ == "__main__":
    main()
