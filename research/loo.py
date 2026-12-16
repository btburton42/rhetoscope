"""Leave-one-out on the pilot axis, and whether it generalizes off-pair."""
import sys, json, pathlib
import numpy as np
sys.path.insert(0, "/home/papa/src/rhetoscope/src")
from sentence_transformers import SentenceTransformer

m = SentenceTransformer("sentence-transformers/all-MiniLM-L6-v2")
pairs = json.loads(pathlib.Path(
    "/home/papa/src/rhetoscope/src/rhetoscope/data/stance_pairs.json").read_text())["pairs"]
print(f"{len(pairs)} pilot pairs")

allt = [t for p in pairs for t in p]
E = m.encode(allt, normalize_embeddings=True, show_progress_bar=False)
sym = E[0::2]; con = E[1::2]

def ax_from(P, N):
    d = P.mean(0) - N.mean(0)
    return d / np.linalg.norm(d)

# leave-one-out
correct = 0
for i in range(len(pairs)):
    keep = [j for j in range(len(pairs)) if j != i]
    a = ax_from(sym[keep], con[keep])
    if float(sym[i] @ a) > float(con[i] @ a):
        correct += 1
print(f"LOO pair separation: {correct}/{len(pairs)}")

full = ax_from(sym, con)
print("\n=== in-pair margin (should be positive) ===")
for i, p in enumerate(pairs):
    ms, mc = float(sym[i] @ full), float(con[i] @ full)
    flag = "" if ms > mc else "  <-- FAIL"
    print(f"  {i:2d} sym={ms:+.3f} con={mc:+.3f} margin={ms-mc:+.3f}{flag}")

print("\n=== the frozen fixture in pilot vs. paraphrase ===")
tests = [
    ("pilot wording", "Man suspected in mosque shooting was a quiet high school wrestler"),
    ("paraphrase",    "Mosque shooting suspect described as quiet high school wrestler"),
    ("victim humanized", "Mosque shooting victim was working his first day as a volunteer security guard"),
    ("institutional", "ICE claims authority to investigate its own shootings"),
    ("condemnatory",  "Man suspected in mosque shooting was a violent extremist with a long criminal record"),
    ("neutral report", "One killed in overnight shooting"),
]
for name, t in tests:
    v = float(m.encode([t], normalize_embeddings=True)[0] @ full)
    print(f"  {name:<20} = {v:+.3f}  {t[:56]}")
