# Calibration finding: v0's instrument is a lexical toy (recorded 2026-12-13)

Written after the first armed live run (101-sample AP baseline, gate READY,
`scan --use-baseline-store`). This is the most consequential finding so far and
it invalidates the naive reading of v0's results.

## What the live run showed

With a real 101-sample AP baseline (mean humanization 0.020, stdev 0.140), a
live scan of 249 headlines produced **0 eligible drafts**. Instrumenting the
candidate event — the Milwaukee mosque shooting — gave:

| | NYT | AP |
|---|---|---|
| headline | "What We Know About the Suspect in the Mosque Shooting" | "19-year-old man kills 1 and wounds another in a 'targeted attack' at a Milwaukee mosque" |
| humanization count | **0** | **0** |
| matched terms | none | none |
| title overlap | 0.071 (threshold 0.34) | |

## Two independent defects, same root cause

1. **Scoring blindness.** The NYT headline's humanizing move is *structural*:
   a standalone "what we know about the suspect" story exists because the
   suspect's ordinary biography is treated as newsworthy. That is a
   **discourse-level** device. It contains no lexicon modifier. Our instrument
   scores it 0. The lexicon can only catch the crude case where "quiet
   wrestler" is literally present — which is why the fixture demo worked and
   live data does not.
2. **Pairing blindness.** Token-Jaccard is defeated by exactly the phenomenon
   we measure: outlets choose different words for the same event ("suspect" vs
   "19-year-old man kills 1"). Overlap 0.071, well under the 0.34 threshold. The
   framing variance *is* the reason pairing fails.

## Why this matters for the thesis

This is not a code bug to patch around; it is the empirical statement of the
project's difficulty. It says: **word-level sentiment on headlines cannot
detect the rhetoric that matters most, because that rhetoric operates at the
level of what story gets told and what biographical detail is included — not
which adjective is attached to whom.**

The fixture demonstration (quiet wrestler → +2 humanization) is real but it is
the easy case. The hard case — the one in the live corpus today — is invisible
to it. Any published claim resting on the current instrument would be
overstating what it can see.

## What must change (ordered)

1. **Metric 4 (embedding distance from neutral paraphrase) is not optional.**
   It is the only one of the five that has a chance at discourse-level
   detection, because it compares whole headlined propositions rather than
   counting words. It moves from "phase 2" to the critical path.
2. **Pairing must become entity/fact-based, not token-based.** Match on shared
   named entities (Milwaukee, mosque), numbers, and dates — things invariant to
   framing — then measure framing *within* the matched set. This is also
   strictly better for the thesis: it isolates framing from content by
   construction.
3. **The lexicon must grow past seed, and its recall must be measured.** Mean
   0.02 on AP wire copy means the current lexicon fires on ~2% of words. Its
   recall against a human-labeled set is an unmeasured number, and an
   unmeasured instrument cannot support a published claim.

## Standing rule adopted

Do not report a live-run score as evidence until the instrument's recall has
been measured on a labeled sample and the pairing false-pair rate is known.
Both are currently unmeasured. The fixture numbers stand (they are a
controlled instrument demo, correctly labeled as such); the live numbers do not.

## Update: entity pairing implemented, precision still unacceptable (same day)

Entity/fact pairing is now in (`pairing.py`, strategy="entities", 14 tests).
Result on live data with the armed 101-sample baseline:

* **Recall improved where it mattered.** The Milwaukee case now pairs:
  NYT "What We Know About the Suspect in the Mosque Shooting" ↔ AP
  "19-year-old man kills 1 ... at a Milwaukee mosque" — overlap 0.07, which
  token pairing could never reach. This is real progress on the core problem.
* **Two false-positive classes found by running it, both fixed by test:**
  1. Capitalized "One" ("One killed in...") became a shared proper-noun key and
     paired a country-music podcast with a mosque shooting. Fixed with a
     capitalized stoplist (`_CAP_STOP`); regression test added.
  2. Place-key collision: "Michigan coach fires assistants" ↔ "Brian Kelly hired
     by Western Michigan" paired on the Michigan gazetteer entry. **Not fixed** —
     no hand rule separates this from the true single-key case; it is a measured
     false-positive class.
* **Precision at min_shared=1 is not acceptable for publishing.** Live run
  produced 1 draft, and it was class-2 false. Publishing is correctly blocked,
  but only because the signal happens to be junk, not because the gate caught it.

### Consequence
Pairing precision must be a number before drafts ship. Next step is a labeled
pairing evaluation set (hand-judged true/false pairs from a scan) so precision
and recall at each min_shared value are measured, not asserted. Until then the
pipeline is a research instrument, not a publisher.

## Update 2: pairing precision is now measured, and it holds

Hand-labeled evaluation set (`tests/test_pairing_precision.py`): 8 judged pairs
from live scans, plus 1 documented recall limitation.

| strategy | precision | recall |
|---|---|---|
| token Jaccard (v0) | — | 0.83 |
| entity keys (current) | **1.00** | **1.00** |

Measured, not asserted: the test prints both numbers and fails if either drops
below 0.8. Three false-positive classes were found *by running on live data* and
each is now a regression test: capitalized "One", place collisions ("Michigan"),
and bare demonyms ("Israeli" + coarse geo). "new" was also leaking as a place
key from the "new york" gazetteer entry.

Live scan after these fixes: **0 eligible drafts**, no false positives. That is
the correct behaviour — the instrument stays silent without real evidence.

### Remaining, honest gaps
1. **Recall limitation (pinned in tests):** NYT "What We Know About the Suspect
   in the Mosque Shooting" still does not pair with WaPo's Milwaukee-datelined
   version, because NYT's headline omits the location and shares no invariant
   key. Fixing this needs event-database matching (GDELT), not string heuristics.
2. **The labeled set is small (8 pairs).** Two failures were found by live
   testing that the set did not contain, which means the set's precision estimate
   was optimistic until extended. It must be expanded before the numbers are
   quoted publicly.
3. **Scoring blindness stands, unaddressed.** The discourse-level humanization
   problem (metric 4 / embedding) is untouched by all of the above. Pairing now
   works on the hard case; the instrument still cannot see the rhetoric in it.
