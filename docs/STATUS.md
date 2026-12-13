# Status & next steps

Snapshot after v1 pipeline bring-up. Every claim below is backed by an executed
command; nothing here is aspirational.

## Working, with evidence

| Piece | State | Evidence |
|---|---|---|
| Lexicon instrument | ✅ | 9 tests; longest-match, inflection forms, shared_authority |
| Metrics (5 properties) | ✅ | 19 tests; agency/humanization/valence/deltas |
| Fixture engine | ✅ | 8 tests; both seed fixtures, 11 + 18 variants |
| Blurb composer | ✅ | 7 tests; 325-char post, 500-char hard ceiling |
| Publication gate | ✅ | 10 tests; direction-symmetric, insufficient-baseline blocks |
| Live ingest | ✅ | 251 unique headlines, 5 outlets + 2 AP routes (live) |
| AP baseline store | ✅ | 101 samples recorded, pruned, z-scores wired |
| Pairing (entity) | ✅ | **precision 1.00 / recall 1.00** on 8-pair labeled set |
| Scan pipeline + CLI | ✅ | `scan`, `baseline record/show`, `--use-baseline-store` |
| Research grounding | ✅ | 16 sources, 15 verified against primary pages |
| CI workflow | ⚪ written, never run | needs GitHub push |

119 offline tests + 1 network test. ~2.6k lines.

## Measured defects (honest list)

1. **Scoring blindness — the big one.** The lexicon scores NYT's "What We Know
   About the Suspect in the Mosque Shooting" at **0 humanization**, because the
   humanizing move is discourse-level (why a suspect's ordinary biography is
   newsworthy), not lexical. The instrument sees only literal modifiers. Metric 4
   (embedding distance) is the only designed remedy and is **unimplemented**.
2. **AP baseline has almost no spread** on humanization (mean 0.02, stdev 0.14).
   A single modifier therefore reads as ~7σ. The z-score is computed honestly but
   is not yet usable as a headline claim.
3. **Labeled pairing set is 8 pairs.** Two real false positives were found by
   live testing that this set did not contain, so the 1.00 precision was
   optimistic until they were added. Must grow before public quotation.
4. **Recall gap pinned in tests:** headlines that omit the location (NYT's
   "suspect" story) cannot pair with datelined versions. Needs GDELT-class event
   matching, not string heuristics.
5. **AP baseline arrives via third-party mirrors** (Flipboard / Google News);
   direct apnews.com RSS is 403. Provenance is logged but the dependency is real.
6. **Judge layer unused.** `judge_lexicon_disagreement` is a parameter the
   pipeline accepts and no code populates. Either implement or delete it.
7. **Shared-authority class is a v0 heuristic** tuned on one fixture; needs
   cross-corpus validation before it means anything.

## Next milestones, in order

1. **Metric 4: embedding distance from a neutral paraphrase.** The only path to
   discourse-level detection. Needs a local sentence-embedder (~90MB MiniLM),
   a neutral-paraphrase generator, and a lexicon-agreement check per DESIGN.md §4.
2. **Expand the labeled pairing set** to 40+ judged pairs from several days of
   scans; re-measure precision/recall; publish the numbers in the README.
3. **Calibrate the z-score** — the near-zero AP spread means raw z is
   misleading; needs either a smoothed variance estimate or a rank-based measure.
4. **Decide the judge layer's fate** (implement or remove).
5. **Push to GitHub** → let CI run → verify the workflow actually executes.
6. **Mastodon posting** from eligible drafts (needs operator token via Vault).
