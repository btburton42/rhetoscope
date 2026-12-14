"""Stance measurement: tone (VADER) and stance (embedding axis).

TWO CHANNELS, AND WHY THEY ARE DIFFERENT THINGS
-----------------------------------------------
`tone`   — VADER compound valence. Cheap, deterministic, MIT-licensed, and
           measured to perform well on this task (AUC 0.889, 11/12 pairs).
           But it measures how positive the WORDS are, not who they favour.
           A headline can be warm in tone and condemnatory in stance.

`stance` — projection onto a direction fit from contrastive pairs describing
           the same event with opposite attitudes toward the same person.
           Measured to separate our fixtures 12/12 leave-one-pair-out.

The critical measured caveat, which must travel with any stance number:
raw cosine similarity between two headlines tracks TOPIC, not stance.
"quiet high school wrestler" is CLOSER to "violent extremist, long criminal
record" (0.5236) than to the neutral report of the same event (0.3201).
Only the LABELLED axis fixes this. Never substitute raw cosine.

The axis is derived from a 12-pair pilot written by the instrument author. It
demonstrates feasibility. It is NOT a validation, and `AXIS_CAVEAT` says so in
machine-readable form so downstream output cannot quietly drop the warning.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path

import numpy as np

DATA = Path(__file__).parent / "data" / "stance_pairs.json"
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"

AXIS_CAVEAT = (
    "stance axis fit on 12 hand-written pilot pairs by the instrument author; "
    "feasibility demonstration, NOT a validated measurement"
)


@dataclass(frozen=True)
class StanceScore:
    text: str
    tone: float | None          # VADER compound, -1..1
    stance: float | None        # axis projection; >0 leans sympathetic
    model: str

    def as_dict(self) -> dict:
        d = {
            "text": self.text,
            "tone": None if self.tone is None else round(self.tone, 4),
            "stance": None if self.stance is None else round(self.stance, 4),
            "model": self.model,
        }
        if self.stance is not None:
            d["stance_caveat"] = AXIS_CAVEAT
        return d


@lru_cache(maxsize=1)
def load_pairs() -> tuple[tuple[str, str], ...]:
    return tuple(tuple(p) for p in json.loads(DATA.read_text())["pairs"])


def load_model(name: str = MODEL_NAME):
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(name)


def build_axis(model, pairs=None) -> np.ndarray:
    """Unit direction: mean(sympathetic) - mean(condemnatory), labelled."""
    pairs = pairs or load_pairs()
    sym = list({p[0] for p in pairs})
    con = list({p[1] for p in pairs})
    E = model.encode(sym + con, normalize_embeddings=True, show_progress_bar=False)
    n = len(sym)
    v = E[:n].mean(axis=0) - E[n:].mean(axis=0)
    norm = np.linalg.norm(v)
    if norm == 0:
        raise ValueError("degenerate stance axis (zero norm)")
    return v / norm


def score(texts: list[str], model=None, axis=None) -> list[StanceScore]:
    """Score headlines on both channels. VADER failure degrades to None."""
    if model is None:
        model = load_model()
    if axis is None:
        axis = build_axis(model)

    E = model.encode(texts, normalize_embeddings=True, show_progress_bar=False)
    proj = E @ axis

    try:
        from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

        ana = SentimentIntensityAnalyzer()
        tones = [ana.polarity_scores(t)["compound"] for t in texts]
    except ImportError:
        tones = [None] * len(texts)

    return [
        StanceScore(text=t, tone=to, stance=float(p), model=MODEL_NAME)
        for t, to, p in zip(texts, tones, proj)
    ]
