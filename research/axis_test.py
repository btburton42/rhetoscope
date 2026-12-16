"""Can an axis be built WITHOUT hand-written sentence pairs, and does it
separate real same-event headlines by outlet?

Two axis constructions compared on the LIVE Pretti cluster:
  A. 12 hand-written contrast pairs (current stance.py approach)
  B. bare word lists projected into embedding space (scales; no author)
"""
import sys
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

# ---- the real same-event cluster
KEYS = ("pretti", "ochoa", "ice agent", "minneapol")
cluster = [h for h in heads if any(k in h.title.lower() for k in KEYS)]
print(f"=== live same-event cluster: {len(cluster)} headlines ===")
for h in cluster:
    print(f"  [{h.outlet:<10}] {h.title}")

# ---- A. hand-written pairs
HUMAN = ["a quiet man who kept to himself",
         "a devoted father and volunteer",
         "a hardworking student with a promising future",
         "a neighbor remembered for his kindness"]
CONDEMN = ["a violent extremist with a long criminal record",
           "a known agitator with a history of violence",
           "a dangerous fanatic who had been radicalized",
           "a repeat offender with prior convictions"]

# ---- B. bare word lists: personality/background vs threat/agency
W_SOFT = ["quiet", "kind", "gentle", "devoted", "hardworking", "volunteer",
          "student", "father", "mother", "neighbor", "family", "beloved",
          "promising", "troubled", "struggling", "lonely", "shy", "polite"]
W_HARD = ["violent", "extremist", "radicalized", "fanatic", "agitator",
          "criminal", "gang", "terrorist", "threat", "dangerous", "militant",
          "suspect", "perpetrator", "assailant", "conspiracy", "plot"]

def axis_from_pairs(pos, neg):
    P = m.encode(pos, normalize_embeddings=True, show_progress_bar=False)
    N = m.encode(neg, normalize_embeddings=True, show_progress_bar=False)
    d = P.mean(0) - N.mean(0)
    return d / np.linalg.norm(d)

def axis_from_words(pos, neg):
    P = m.encode(pos, normalize_embeddings=True, show_progress_bar=False)
    N = m.encode(neg, normalize_embeddings=True, show_progress_bar=False)
    d = P.mean(0) - N.mean(0)
    return d / np.linalg.norm(d)

axA = axis_from_pairs(HUMAN, CONDEMN)
axB = axis_from_words(W_SOFT, W_HARD)
print(f"\ncos(axisA_pairs, axisB_words) = {float(axA @ axB):+.3f}  "
      f"<- 1.0 means word lists reproduce the hand-written axis")

# ---- the fixture must sit positive on both
FIX = "Man suspected in mosque shooting was a quiet high school wrestler"
ICE = "ICE claims authority to investigate its own shootings"
for name, ax in (("A pairs", axA), ("B words", axB)):
    fv = float(m.encode([FIX], normalize_embeddings=True)[0] @ ax)
    iv = float(m.encode([ICE], normalize_embeddings=True)[0] @ ax)
    print(f"  axis {name}: fixture={fv:+.3f}  ICE={iv:+.3f}")

# ---- the real test: do the cluster members separate?
if len(cluster) >= 4:
    E = m.encode([h.title for h in cluster], normalize_embeddings=True,
                 show_progress_bar=False)
    print("\n=== stance on the real cluster (higher = more humanizing) ===")
    rows = []
    for h, e in zip(cluster, E):
        rows.append((float(e @ axA), float(e @ axB), h.outlet, h.title))
    for a, b, o, t in sorted(rows, reverse=True):
        print(f"  pairs={a:+.3f} words={b:+.3f} [{o:<10}] {t[:62]}")
    # rank correlation between the two axes
    ra = np.argsort(np.argsort([r[0] for r in rows]))
    rb = np.argsort(np.argsort([r[1] for r in rows]))
    print(f"\n  spearman(A,B) on cluster = {np.corrcoef(ra, rb)[0,1]:+.3f}")

print("\n=== pluralistic-ignorance probe: victim vs perpetrator asymmetry ===")
pairs = [
    ("Mosque shooting victim was working his first day as a volunteer security guard",
     "Mosque shooting suspect was a quiet high school wrestler"),
    ("Woman killed in shooting was a nurse and mother of two",
     "Man charged in shooting had a long criminal record"),
]
for v, p in pairs:
    Ev = m.encode([v], normalize_embeddings=True)[0]
    Ep = m.encode([p], normalize_embeddings=True)[0]
    print(f"  cos(victim, perp framing) = {float(Ev @ Ep):+.3f}")
    print(f"    V: {v[:70]}")
    print(f"    P: {p[:70]}")
