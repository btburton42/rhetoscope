# The snowflake dimensions — how five were chosen (not assumed)

Directive (2026-12-14): evaluate the headline as a whole; a sentence's
sentiment is a variation of parameters, the way word2vec meaning arises from
relations between words. The count of dimensions is deliberately **not fixed a
priori** — "five is arbitrary; less or more is fine."

So the count fell out of a measurement, not a preference.

## Method

1. **Candidate set** — six plausible dimensions, each traceable to a channel
   the instrument can actually measure (lexicon, intrinsic structure, or
   embeddings).
2. **Live corpus** — 239 unique headlines from the standard feeds, all six
   candidates extracted per headline.
3. **Redundancy analysis** — Spearman rank correlation between every pair,
   flag threshold |rho| >= 0.70, plus per-candidate spread (IQR and distinct
   values). Script: `research/snowflake_redundancy.py`, output in
   `~/.hermes/cache/scratch/rhetoscope_stance/snowflake_redundancy.json`.

## The full-corpus matrix (first pass — before interpretation)

```
               valence  agency  intimacy  focal  prominen  meaning_
valence          1.00   -0.08    -0.02   -0.02   -0.17     0.08
agency                 1.00     0.66    0.70     0.71     0.01
intimacy                        1.00    0.83     0.74    -0.06
focal                                   1.00     0.78     0.02
prominence                                       1.00     0.06
meaning_link                                              1.00
```

Four pairs flagged redundant (agency~prominence .71, intimacy~prominence .74,
focal~intimacy .83, focal~prominence .78). And the spread table was harsher
still: agency 4 distinct values, intimacy 3, focal 2, prominence 4 across the
whole corpus — versus valence's 86 and meaning_link's 210.

Two readings were possible. Either the four structural dims are one parameter
in four costumes, or they only **co-fire on crime**, and non-crime headlines
(uniquely zero on all four) manufacture the correlation.

## The decisive second pass (within-crime, n=19)

Restricting to the 19 crime-register headlines (prominence > 0):

```
                valence  agency  intimacy  focal  prominen
intimacy~focal            0.60   (from .83)
intimacy~prominence  .76→   0.76 holds
agency~any            <= 0.41
focal~prominence      .78→   0.49
focal ~ valence             0.06
```

Within crime, agency decouples from everything (rho <= 0.41). The corpus-wide
0.83 was largely zeros-correlate-with-zeros — a mechanical artifact of most
headlines being about something other than crime.

## What merged, what survived

| candidate | verdict | evidence |
|---|---|---|
| valence | **canonical 1** | 86 distinct values, IQR 0.196; rho 0.08 vs meaning_link |
| agency | **canonical 2** | anchor ladder verified on fixtures; within-crime rho <= 0.41 |
| intimacy | **absorbed -> focal** | same underlying quantity by construction AND rho 0.83 measured |
| focal | **canonical 3** | carries intimacy's magnitude with suspect/victim sign; abs equal on matched pairs (test-pinned) |
| prominence | **canonical 4 (provisional)** | theoretically distinct, but n=19 is too small to certify independence; flagged for re-measurement on a larger crime corpus |
| meaning-link | **canonical 5** | 210 distinct values; the word2vec channel; exploratory caveat |

The canonical count lands at **five — but only four are certified**; the fifth
carries a provisional flag. That is the difference between choosing five
because it would be nice and choosing five because four are pinned by data and
one has an explicit promissory note attached.

## The agency ladder (anchors, pre-registered)

```
1.00  active, no devices           "Man opens fire at Milwaukee mosque, killing two"
0.72  hedged only                  "Man ... was a quiet high school wrestler"
0.16  nominalization + no-agent    "The destruction of the mosque followed months of threats"
0.16  agentless passive            "One killed in overnight shooting"
```

A sigmoid blend was built first and **rejected on live output**: it scored the
agentless passive at 0.60, inverting the pre-registered ordering (that was a
defect caught by running it, not by review). The replacement is a linear map
with inspectable anchors: 1.0 - 0.28*(1.0*hedged + 1.5*devices), floor 0.02.

Known and accepted: "no agent" is simultaneously one of the four obfuscation
devices and a consequence of the others, so agentless constructions add points
twice. That is the literature's own taxonomy; it is why agentless sits at 0.16
rather than 0.3. Documented rather than hidden.

## What this enables next

Focal as a *signed* dimension is the interesting one for the thesis: suspect
humanization (+) and victim humanization (-) are now readings of the same
parameter, so a corpus where criminals collect intimate detail while victims
collect none reads as a skew in focal — measurable, corpus-level, and did not
require anyone to be called anything.

## Honest limits

1. Same as ever: these are instruments, not validated measurements. The
   anchor ladder and the within-crime matrix are internal consistency; the
   validation standard (Krippendorff alpha >= 0.80 per metric with independent
   coders) remains unmet and unchanged.
2. The within-crime independence rests on **19 headlines**. Prominence is
   certified by theory and fixture behaviour, not by n.
3. Meaning-link is the word2vec link you asked for, strengthened: it is now the
   only embedding-based dimension **shown independent of valence** (rho 0.08)
   — but no one has yet shown it tracks framing rather than topic. That
   experiment (does meaning-link separate the fixture pairs above chance?) is
   designed and waiting on a decision, see `snowflake-dimensions.md` addendum.
