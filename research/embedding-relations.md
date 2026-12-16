# What relationships are actually derivable from embeddings?

Measured on the live corpus (283 headlines, 5 outlets: AP 107, CNN 69, NYT 53,
WaPo 29, Fox 25) using `all-MiniLM-L6-v2`, 384-dim, L2-normalised.
Every number below is measured, not estimated. Scripts: scratch only, results
reproduced in the tables.

The motivating context: the isolated scan returns zero hits on a live feed
because its five floors are a conjunction of rare conditions (242/245 fail at
`person_detail < 2`). If per-headline gates are starved of data, what can the
embedding space supply instead?

## Ranked by measured strength

| # | Relationship | Statistic | Verdict |
|---|---|---|---|
| 1 | Same-story / near-duplicate detection | **AUC 0.9744** | Strong — build on this |
| 2 | Topic retrieval (kNN by event) | top-1 0.44–0.48 cos, all on-event | Strong — build on this |
| 3 | Typicality / outlier ranking | within-outlet member cos 0.26–0.37 | Usable, needs calibration |
| 4 | Condemnatory framing *presence* | LOO 12/12, margin +0.20..+0.59 | Real but one-sided (see below) |
| 5 | Outlet style fingerprint | lift **+0.0013** | Absent — do not use |
| 6 | Ordering humanizing framings | victim −0.025 < perp +0.024 | **Fails** — do not use |

## 1. Same-story detection is the strongest signal in the space

Known same-event groups (Pretti/Ochoa shooting 13 headlines, MacKenzie Scott
donation 3, Minneapolis ICE 6) versus random pairs:

```
same-event pairs (n=96):   mean cos = 0.461
random pairs    (n=960):   mean cos = 0.066
AUC (same-event vs random) = 0.9744

threshold sweep:  cos>=0.5 TPR=0.417 FPR=0.001
                  cos>=0.6 TPR=0.167 FPR=0.000
                  cos>=0.7 TPR=0.062 FPR=0.000
```

AUC 0.974 with essentially zero false positives above 0.6. This is the one
relation that is decisively real. It is unsupervised, needs no labels, no
author, and no pilot data.

Note the corpus is *not* strongly anisotropic: pairwise cos median 0.057,
mean 0.068. Absolute cosine is therefore interpretable here — the usual
"everything is 0.8 similar" objection does not apply to MiniLM on headlines.

## 2. Topic retrieval works

Probe `"ICE claims authority to investigate its own shootings"` returns, in
order: *Alex Pretti Was a Nurse and Legal Gun Owner Who Had Protested ICE*
(0.481), *Minnesotans React to Murder Charges in Alex Pretti Shooting*
(0.388), *Justice Dept. Says It Continues to Investigate Pretti's Killing*
(0.352), *Prosecutors Say Jesus Ochoa, Agent Who Shot Alex Pretti, Fired
First* (0.333). Every hit is the same real event, correctly retrieved without
any keyword overlap with the probe string.

## 3. Outlet style is NOT in the embedding

The tempting hypothesis — that a paper's house style shows up as a centroid —
is false at this scale:

```
within-outlet  mean cos = 0.0694  (n=20202)
between-outlet mean cos = 0.0681  (n=59604)
lift = +0.0013
```

+0.001 is noise. All five outlet centroids sit at 0.78–0.95 cosine to the
corpus centroid, i.e. they are all pointing at "news" and differ by almost
nothing. Do **not** build a style-fingerprint feature on this representation.
It may work with a larger sample per outlet or a model trained for authorship,
but MiniLM on 25–107 headlines carries no outlet identity.

## 4. The framing axis detects condemnation, but does not order humanization

The 12 pilot pairs separate 12/12 leave-one-out. But look at where the mass is:

```
pilot fixtures on the full axis:
  condemnatory          -0.402
  neutral report        -0.236
  institutional (ICE)   -0.171
  victim humanized      -0.025   <-- lower than the perpetrator fixture
  fixture (perp, pilot wording)  +0.024
  fixture (paraphrased)          +0.003
```

The axis is a **one-sided condemnatory-vocabulary detector**, not a
humanization scale. Its negative side is well separated (margins +0.20 to
+0.59). Its positive side is compressed into ±0.03, where all four
"humanizing or neutral" cases collide — and the victim-humanized headline
scores *below* the perpetrator-humanized fixture.

Two consequences:

- The frozen fixture is fragile. Rewording it drops +0.024 → +0.003, a 7×
  loss, with no change in meaning. Any threshold on this axis is partly a
  threshold on the exact phrasing of the pilot data.
- The instrument cannot distinguish "humanized perpetrator" from "humanized
  victim" by projection. That distinction is the entire thesis, and the axis
  does not carry it. A verbatim record of this is in `stance.py`'s
  `AXIS_CAVEAT`; this measurement sharpens it.

Word lists are a partial substitute for hand-written pairs:
`cos(axis_from_12_pairs, axis_from_18_word_lists) = +0.687`. Reasonable
agreement, and they rank the live Pretti cluster at Spearman +0.854 against
each other — but since the underlying axis fails at the ordering task in (4),
agreement between two versions of the same weak thing is not validation.

## What this implies for the scan

The zero-hit result and this table point the same way: per-headline absolute
gates are the wrong instrument, because the phenomenon they encode is rare
per-headline and the lexical proxies are thin.

The relation that is measurably strong is **same-story detection**. That
supports a different scan shape — group the feed into events, then compare
framings *within* an event. Within the Pretti cluster the tool already has 13
real headlines covering one killing, with outlets choosing different
emphases, which is exactly the comparison the thesis needs and which no single
headline can supply on its own.

That is a change in architecture, not a threshold tweak, so it is recorded
here rather than acted on.
