"""Quantify the two relations that decide the architecture.

same-story detection: AUC of raw cosine on known same-event groups.
framing transfer: does an axis fit on generic phrases score the flagship
                  fixtures the way the pilot claimed?
"""
import sys, itertools
import numpy as np
sys.path.insert(0, "/home/papa/src/rhetoscope/src")
from rhetoscope.ingest import dedupe, fetch_feed, load_outlets
from sentence_transformers import SentenceTransformer

m = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
outlets, baseline = load_outlets("/home/papa/src/rhetoscope/config/feeds.yaml")
heads = []
for name, of in list(outlets.items()) + [(baseline.outlet, baseline)]:
    for url in of.urls:
        try: heads.extend(fetch_feed(url, outlet=name))
        except Exception: pass
heads = dedupe(heads)
texts = [h.title for h in heads]
E = m.encode(texts, normalize_embeddings=True, show_progress_bar=False, batch_size=64)
S = E @ E.T
np.fill_diagonal(S, 0.0)

GROUPS = {
    "pretti": ("pretti", "ochoa"),
    "mackenzie": ("mackenzie scott",),
    "minneapolis_ice": ("minneapol", "immigration"),
}
def members(keys):
    return [i for i, t in enumerate(texts) if any(k in t.lower() for k in keys)]

print("=== same-event groups ===")
pos, group_idx = [], {}
for g, keys in GROUPS.items():
    idx = members(keys)
    group_idx[g] = set(idx)
    print(f"  {g}: {len(idx)} headlines")
    pos += [S[i, j] for i, j in itertools.combinations(idx, 2)]

# negatives: pairs where the two headlines are in no shared group
allg = [group_idx[g] for g in GROUPS]
neg = []
rng = np.random.default_rng(0)
sample = rng.choice(len(texts), size=min(600, len(texts)), replace=False)
for i, j in itertools.combinations(sample, 2):
    if any(i in g and j in g for g in allg):
        continue
    neg.append(S[i, j])
neg = list(np.random.default_rng(1).choice(neg, size=min(len(pos)*10, len(neg)), replace=False))

pos, neg = np.array(pos), np.array(neg)
print(f"\n  same-event pairs: {len(pos)}  mean cos={pos.mean():.3f}")
print(f"  random pairs:     {len(neg)}  mean cos={neg.mean():.3f}")

# AUC = P(pos > neg)
auc = float((pos[:, None] > neg[None, :]).mean())
print(f"  AUC (same-event vs random) = {auc:.4f}")

for thr in (0.5, 0.6, 0.7, 0.8):
    tp = (pos >= thr).mean(); fp = (neg >= thr).mean()
    print(f"    cos>={thr:.1f}: TPR={tp:.3f} FPR={fp:.3f}")

print("\n=== does the pilot axis score the fixtures as claimed? ===")
import json, pathlib
p = pathlib.Path("/home/papa/src/rhetoscope/src/rhetoscope/data/stance_pairs.json")
pairs = json.loads(p.read_text())
print(f"  stance_pairs.json: {len(pairs)} pairs, keys={list(pairs[0])}")

def axis(pos_texts, neg_texts):
    P = m.encode(pos_texts, normalize_embeddings=True, show_progress_bar=False)
    N = m.encode(neg_texts, normalize_embeddings=True, show_progress_bar=False)
    d = P.mean(0) - N.mean(0)
    return d / np.linalg.norm(d)

# use the actual pilot pairs
sym = [q["sympathetic"] if "sympathetic" in q else q.get("humanizing") for q in pairs]
con = [q["condemnatory"] if "condemnatory" in q else q.get("condemning") for q in pairs]
ax = axis(sym, con)

FIX = "Man suspected in mosque shooting was a quiet high school wrestler"
VALID = "Mosque shooting victim was working his first day as a volunteer security guard"
ICE = "ICE claims authority to investigate its own shootings"
for name, t in (("fixture (perp humanized)", FIX), ("victim humanized", VALID), ("institutional", ICE)):
    v = float(m.encode([t], normalize_embeddings=True)[0] @ ax)
    print(f"  {name:<26} = {v:+.3f}")
