"""What relationships are actually derivable from embeddings?

Measures five candidate relations on the LIVE corpus, not on fixtures:
  1. near-duplication / syndication clustering   (unsupervised)
  2. outlet style fingerprint (centroid geometry) (unsupervised)
  3. typicality / outlier score                   (unsupervised)
  4. topic retrieval (kNN for a probe headline)    (unsupervised)
  5. framing axis from bare word lists            (weakly supervised)

Rule: report the measured number. If a relation does not hold, say so.
"""
import sys, json, collections
import numpy as np

sys.path.insert(0, "/home/papa/src/rhetoscope/src")
from rhetoscope.ingest import dedupe, fetch_feed, load_outlets
from sentence_transformers import SentenceTransformer

MODEL = "sentence-transformers/all-MiniLM-L6-v2"
out = {}

print("loading corpus...", file=sys.stderr)
outlets, baseline = load_outlets("/home/papa/src/rhetoscope/config/feeds.yaml")
heads = []
for name, of in list(outlets.items()) + [(baseline.outlet, baseline)]:
    for url in of.urls:
        try:
            heads.extend(fetch_feed(url, outlet=name))
        except Exception:
            pass
heads = dedupe(heads)
texts = [h.title for h in heads]
labels = [h.outlet for h in heads]
print(f"corpus: {len(texts)} headlines, outlets={collections.Counter(labels).most_common()}",
      file=sys.stderr)

m = SentenceTransformer(MODEL)
E = m.encode(texts, normalize_embeddings=True, show_progress_bar=False, batch_size=64)
S = E @ E.T
np.fill_diagonal(S, np.nan)
out["n"] = len(texts)

print("\n=== 1. cosine scale / anisotropy ===")
off = S[~np.isnan(S)]
qs = {q: float(np.percentile(off, q)) for q in (50, 90, 99, 99.9)}
print(f"pairwise cos: median={qs[50]:.3f} p90={qs[90]:.3f} p99={qs[99]:.3f} p99.9={qs[99.9]:.3f} max={off.max():.3f}")
print(f"mean={off.mean():.3f} sd={off.std():.3f}  <- high mean = anisotropic space, abs cos is uninformative")
out["cos"] = {**qs, "mean": float(off.mean()), "sd": float(off.std()), "max": float(off.max())}

print("\n=== 2. near-duplicate / syndication clusters ===")
np.fill_diagonal(S, 0.0)
for thr in (0.95, 0.90, 0.85, 0.80, 0.75):
    parent = list(range(len(texts)))
    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]; x = parent[x]
        return x
    def union(a, b):
        ra, rb = find(a), find(b)
        if ra != rb: parent[rb] = ra
    for i in range(len(texts)):
        for j in range(i+1, len(texts)):
            if S[i, j] >= thr: union(i, j)
    groups = collections.Counter(find(i) for i in range(len(texts)))
    multi = {k: v for k, v in groups.items() if v > 1}
    covered = sum(multi.values())
    print(f"  cos>={thr:.2f}: {len(multi):4d} clusters covering {covered:4d}/{len(texts)} headlines ({100*covered/len(texts):.0f}%)")
    out.setdefault("dup", {})[thr] = {"clusters": len(multi), "covered": covered}

print("\n  --- widest cluster at cos>=0.85 ---")
parent = list(range(len(texts)))
def find2(x):
    while parent[x] != x: parent[x]=parent[parent[x]]; x=parent[x]
    return x
for i in range(len(texts)):
    for j in range(i+1, len(texts)):
        if S[i,j] >= 0.85:
            ra, rb = find2(i), find2(j)
            if ra != rb: parent[rb] = ra
groups = collections.defaultdict(list)
for i in range(len(texts)): groups[find2(i)].append(i)
big = max(groups.values(), key=len)
for i in big[:5]:
    best = max(((S[i,j], j) for j in range(len(texts)) if j != i))
    print(f"    [{labels[i]:<14}] {texts[i][:72]}")
    print(f"        closest -> {texts[best[1]][:64]} ({best[0]:.3f})")

print("\n=== 3. outlet fingerprint: is within-outlet similarity > between-outlet? ===")
labs = np.array(labels)
same_mask = (labs[:, None] == labs[None, :])
np.fill_diagonal(same_mask, False)
np.fill_diagonal(S, np.nan)
same = S[same_mask & ~np.isnan(S)]
diff = S[~same_mask & ~np.isnan(S)]
print(f"  within-outlet  mean cos = {np.nanmean(same):.4f}  (n={len(same)})")
print(f"  between-outlet mean cos = {np.nanmean(diff):.4f}  (n={len(diff)})")
lift = float(np.nanmean(same) - np.nanmean(diff))
print(f"  lift = {lift:+.4f}  -> {'REAL outlet style signal' if lift > 0.01 else 'weak/absent; outlet style is not in the embedding'}")
out["outlet_lift"] = lift

print("\n  per-outlet centroid vs. corpus centroid:")
ok = [(l, np.nanmean(E[labs == l], axis=0)) for l in set(labels) if (labs == l).sum() >= 5]
cent = np.nanmean(E, axis=0)
cent /= np.linalg.norm(cent)
for l, c in sorted(ok, key=lambda t: -(np.dot(t[1]/np.linalg.norm(t[1]), cent))):
    c = c / np.linalg.norm(c)
    # typicality spread: mean cos of members to their own centroid
    mem = E[labs == l]
    typ = float(np.mean(mem @ c))
    print(f"    {l:<16} n={(labs==l).sum():3d} cos-to-corpus-centroid={np.dot(c,cent):+.3f} mean-member-typ={typ:.3f}")

print("\n=== 4. topic retrieval: what does a probe headline pull? ===")
probes = [
    "Man suspected in mosque shooting was a quiet high school wrestler",
    "ICE claims authority to investigate its own shootings",
]
for p in probes:
    pe = m.encode([p], normalize_embeddings=True)[0]
    sims = E @ pe
    top = np.argsort(-sims)[:6]
    print(f"\n  PROBE: {p[:70]}")
    for i in top:
        print(f"    {sims[i]:.3f} [{labels[i]:<12}] {texts[i][:68]}")

json.dump(out, open("/home/papa/.hermes/cache/scratch/embed_relations.json", "w"), indent=1)
print("\nwrote embed_relations.json")
