# Sentiment extraction via token analysis — verified synthesis

Four parallel literature searches were run and then **re-verified against primary
sources by the parent**. This document supersedes the four raw `fan-*.md` files
wherever they disagree: several child claims did not survive checking, and the
corrections are listed explicitly at the end.

Every claim below carries a tag:
- `[VERIFIED]` — string confirmed on a primary source this session, fetched by the parent.
- `[MEASURED]` — produced by executing code on this host; reproducible.
- `[NOT VERIFIED]` — plausible but could not be confirmed; may not anchor a claim.
- `[REJECTED]` — contradicted by the primary source.

---

## 1. The headline finding: raw cosine similarity cannot measure framing

This was the central question — the original thesis mentioned word2vec, so the
obvious plan was "embed the headline, compare vectors, score the difference."
**That plan does not work, and now has a number attached.**

`[MEASURED]` Five headlines, MiniLM-L6-v2, normalised embeddings, cosine:

| pair | cosine |
|---|---|
| "quiet high school wrestler" vs "**violent extremist, long criminal record**" (same event, opposite stance) | **0.5236** |
| "quiet high school wrestler" vs "man opens fire, killing two" (same event) | 0.4308 |
| "quiet high school wrestler" vs "One killed in overnight shooting" (same event, neutral) | 0.3201 |

The sympathetic framing is **most** similar to its own refutation and **least**
similar to the neutral report of the same event. Replicated across stance pairs:

| stance-opposite pair | cosine |
|---|---|
| "quiet wrestler who loved his mother" vs "violent extremist who beat his mother" | 0.5235 |
| "shy loner who kept to himself" vs "calculating killer who kept to himself" | 0.6322 |
| topic-different, stance-same: "quiet wrestler" vs "quiet teacher" | 0.7219 |

Cosine is tracking **topic**. A topic-different pair scores *higher* than a
stance-opposite pair. Any instrument built on raw embedding distance would rank
propaganda as similar to its opposite.

This is not a MiniLM quirk. It is the documented "sentiment specificity"
problem: embeddings are trained on distributional co-occurrence, so neighbours
are topical, not evaluative.

## 2. But a *labelled axis* does recover stance

`[MEASURED]` Project embeddings onto a direction fit from labelled data
(negative centroid → positive centroid), rather than using raw cosine.
SST-2 binary, 6,000 train / 1,800 held-out test, numpy only, no training:

| method | AUC on held-out SST-2 |
|---|---|
| raw cosine to one positive anchor | 0.588 |
| **VADER compound** (incumbent lexicon) | **0.763** |
| **labelled stance axis (probe)** | **0.876** |

The probe beats VADER by 0.113 AUC within domain.

## 3. …but it does **not** transfer across domains

`[MEASURED, and this is the important negative result]`

The SST-2 axis — a film-review approval axis — applied to crime headlines puts
"suspect was a quiet high school wrestler" **below** "suspect was a violent
extremist" (`sympathetic − condemnatory = −0.044`, wrong sign). Domain transfer
fails.

A **news-domain** contrastive axis, fit on 12 hand-written same-fact /
opposite-stance pairs, does work — on that pilot:

| method | result on 12 stance pairs |
|---|---|
| VADER compound | AUC 0.889, **11/12** pairs ranked correctly |
| news-domain axis, leave-one-pair-out | **12/12** pairs, mean margin +0.272 |
| news-domain axis, in-sample | AUC 0.965 (optimistic) |

**The honest reading:** VADER is much better at this than the embeddings
narrative suggests, and the embedding axis's 12/12 comes from **12 pairs the
instrument's author wrote**, with a thinnest margin of **+0.031**. That is a
feasibility demonstration, not a validation. It is exactly the kind of number
that looks impressive and means little.

## 4. What this implies for the instrument

**Two channels, not one.**

- **Channel A — valence, transparent and deterministic.** VADER (MIT licence
  `[VERIFIED]`, `github.com/cjhutto/vaderSentiment`). Published and measured
  performance is respectable on this exact task (AUC 0.889, 11/12). It handles
  negation, degree modifiers and ALL-CAPS `[VERIFIED]` from the repo README —
  which matters, since a headline's stance is often carried by an intensifier.
  Combine with the existing `intrinsic.py` structural reading, which VADER
  cannot supply at all (VADER cannot see that "Man **suspected in**" hedges
  agency).

- **Channel B — stance, needs labelled data.** An embedding axis is the only
  viable route to *stance* rather than *tone*, and it requires a labelled news
  corpus. Without one it is a hand-written pilot and must be described as such.

**Do not adopt static word2vec.** `[VERIFIED]` Bolukbasi et al. 2016
(arXiv:1607.06520) shows "even word embeddings trained on Google News articles
exhibit female/male gender stereotypes to a disturbing extent," with bias
"captured by a direction in the word embedding." An instrument that measures
racial framing cannot be built on an embedding space whose own bias requires a
separate debiasing literature. Verified abstract text.

**Licensing is a hard blocker on the best lexicons.** `[VERIFIED]`
NRC-VAD's terms of use: "All intellectual property rights in and to the lexicon
shall remain the property of NRC," made "freely available for **research**".
Same posture for NRC Emotion and SenticNet `[NOT VERIFIED for each individually]`.
A bot that publicly redistributes lexicons cannot use them. VADER (MIT) is the
one that survives that constraint.

**Host feasibility is settled.** `[MEASURED]` on this box (i5-2520M, Sandy
Bridge, **no AVX2**, 16 GB):
- torch 2.15.0+cpu imports and computes
- MiniLM loads in **3.6 s**, encodes **71 headlines/s**
- **553 MB** peak RSS, model **87.3 MB** on disk

So "does it run here" is answered yes. Compute is not the constraint; labelled
data is.

## 5. Ground truth from the framing literature

`[VERIFIED]` Dixon & Linz (2000), *Journal of Communication* 50(2), read from
the publisher text:

| comparison | all perpetrators | felony perpetrators |
|---|---|---|
| Black / White | 1.72 (69/40) | **2.46** (64/26) |
| Latino / White | 1.37 (55/40) | 1.92 (50/26) |

Blacks were "almost two and a half times more likely to be portrayed as felons
than Whites."

**A nuance the popular telling drops, and the instrument must not:** Latinos were
*under*represented relative to arrest rates — 29% of TV perpetrators vs 47% of
arrests, a −18 point differential outside the confidence interval. The effect is
**not** a uniform "minorities overrepresented." An instrument that assumes one
direction will misfire on Latino subjects. This is precisely why the
suspect/victim attachment logic in `intrinsic.py` matters more than a global
tone score.

`[NOT VERIFIED]` The "Wilkinson thug corpus" study could not be located. Treat
as non-existent until someone produces a citation.

**Where the thesis is weakest, stated plainly:** the *descriptive* asymmetry is
well established. The *causal* claim — that humanising language shifts public
sympathy toward a perpetrator — rests mostly on narrative and descriptive
evidence. No large experimental study was found. The bot should therefore report
**what the sentence does structurally**, not what it did to the public.

## 6. Validation standard the instrument must meet

`[VERIFIED]` Krippendorff's α thresholds, from Lacy, Watson, Riffe & Lovejoy
(2015), *Journalism & Mass Communication Quarterly*, quoting Krippendorff
(2004a): scholars should "rely on variables with alphas above .8 and use
variables with alphas between .667 and .8 for tentative conclusions."

Note this is *per variable*, not an overall average — "using the overall
intercoder reliability could disguise that some codes are far more unreliable
than others."

**Minimum honest report card before publishing a single score:**
1. Hand-code a subset with ≥2 independent coders who did not write the instrument.
2. Report Krippendorff's α **per metric**, with the threshold stated in advance.
3. Report recall and precision of the gate against that subset.
4. Publish the failure cases, not just the hits.
5. State the domain: the instrument is validated on news headlines only.

The current gate passes **0 of 251** live headlines `[MEASURED earlier]`. Until
step 1–3 exist, that zero cannot be distinguished from blindness.

---

## Corrections to the child reports

| child claim | status |
|---|---|
| MiniLM trained on "19B+ sentence pairs" | **`[REJECTED]`** card says "above 1 billion" |
| MiniLM "78.90 Spearman on STS-B" | **`[NOT VERIFIED]`** absent from model card; MTEB leaderboard timed out |
| MiniLM repo "~274 MB" | **`[REJECTED]`** measured **87.3 MB** on disk |
| MiniLM "runs CPU <1GB" | **`[MEASURED]`** correct — 553 MB peak, here |
| "22.7M params, 384-dim" | 384-dim `[MEASURED]`; param count `[NOT VERIFIED]` |
| VADER MIT licence | **`[VERIFIED]`** |
| NRC-VAD proprietary, research-only | **`[VERIFIED]`** |
| NRC-VAD "20,000 words" | v2 is "more than 55,000 English words and phrases" `[VERIFIED]` |
| Bolukbasi et al. gender-bias abstract | **`[VERIFIED]`** verbatim |
| Tang et al. arXiv:1612.03769 as evidence neighbours are topical not evaluative | **`[REJECTED]`** that paper is "sentiword2vec", about context-aware sentiment word identification; abstract makes no such claim. The phenomenon is real and is instead supported by our own measurement in §1. |
| Krippendorff α ≥ .80, .667–.80 tentative | **`[VERIFIED]`** via Lacy et al. 2015 / Krippendorff 2004a |
| Child 4 sourced that threshold to potatoannotator.com and worldai360.com | **`[REJECTED]`** as sources — a vendor blog and an SEO site. Replaced with the SAGE paper. |
| Dixon & Linz Black/White felony ratio 2.46 | **`[VERIFIED]`** from publisher table |
| "Latinos also overrepresented" trend | **`[REJECTED]`** — Latinos were *under*represented (29% vs 47%) |
| Wilkinson "thug" corpus | **`[NOT VERIFIED]`** — treat as non-existent |

## Reproduce

```bash
cd "🏗️ projects/rhetoscope"
uv venv .venv-ml --python 3.13 && . .venv-ml/bin/activate
uv pip install --index-url https://download.pytorch.org/whl/cpu torch
uv pip install sentence-transformers vaderSentiment
python research/stance_probe.py    # §1–2: cosine fails, probe works in-domain
python research/news_axis.py       # §3: transfer fails, news axis pilot
```
