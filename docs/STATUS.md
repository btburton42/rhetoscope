# Status & next steps

Snapshot after v0 + v1 pipeline bring-up, verified by execution.

## Working, with evidence

| Piece | State | Evidence |
|---|---|---|
| Lexicon instrument | ✅ | 9 tests; longest-match, inflection forms, shared_authority |
| Metrics (5 properties) | ✅ | 19 tests; agency/humanization/valence/deltas |
| Fixture engine | ✅ | 8 tests; both seed fixtures, 11 + 18 variants, honest zeros |
| Blurb composer | ✅ | 7 tests; 325-char post, no accusation language, 500-char hard ceiling |
| Publication gate | ✅ | 9 tests; insufficient-baseline and quarantine paths enforced |
| Live ingest | ✅ | 248 unique headlines from 5 outlets + 2 AP routes (live) |
| Same-event pairing | ✅ | 10 real pairs, Milwaukee mosque at top (live) |
| Scan pipeline + CLI | ✅ | `rhetoscope scan`, deterministic, gated |
| Research grounding | ✅ | 16 sources, 15 verified against primary pages |
| CI workflow | ⚪ written, not yet run | needs push to GitHub |

Total: 75 offline tests passing, 1 network test, ~1.8k lines.

## Known defects / open items (honest list)

1. **Pairing recall is the bottleneck.** The live scan's only *interesting*
   asymmetry (NYT humanizing the Milwaukee suspect vs AP's neutral wire copy)
   did not pair, because AP's parallel headline diverges lexically
   ("19-year-old man kills 1 and wounds another" vs "What We Know About the
   Suspect"). Recall, not scoring, is what blocks signal today.
2. **`--baseline-samples 0` blocks everything by design.** v0 has no stored AP
   baseline corpus, so every real run is `insufficient_baseline`. Populating
   the AP baseline store is the next real milestone (DESIGN.md §2).
3. **Gate now catches asymmetry only when the humanized side is A.** With
   canonical alphabetical orientation, a pair sorted AP-first yields a
   negative delta; the ratio branch handles it, but the "zero-control" branch
   is direction-sensitive. Should be made symmetric explicitly.
4. **Shared-authority class is a v0 heuristic** tuned on one fixture; it needs
   cross-corpus validation before it means anything.
5. **Embedding layer (metric 4) is unimplemented.** Fixture `affected_party`
   variants (euphemism distance) currently score 0.0 by design, which is
   honest but leaves a design gap.
6. **AP baseline routes are third-party mirrors** (Flipboard / Google News);
   direct apnews.com RSS returns 403. Baseline provenance must be logged.

## Next milestones, in order

1. AP baseline store: persist a rolling AP headline corpus, compute per-metric
   distributions, make `--baseline-samples` real. Unblocks every gate.
2. Pairing recall: add entity/event matching (shared named entities, numeric
   facts) rather than pure token Jaccard, and *measure* its false-pair rate.
3. Symmetric gate branch; add tests for both orientations.
4. Embedding layer for metric 4 (euphemism distance) with a lexicon-agreement
   check, per DESIGN.md §4.
5. Push to GitHub (needs operator credentials) → let CI run → verify workflow.
6. Mastodon posting from drafts (needs operator token via Vault / UI).
