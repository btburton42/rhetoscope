# rhetoscope — Design of Record

Decisions locked with the operator, 2026-12-12. Changes to this file are
design changes: propose in an issue before rewriting.

## 1. The measured-claim contract

The system outputs **defensible, descriptive measurements** with effect
sizes. It does not output verdicts about intent, and the copy never says
"outlet X is racist." Two claim tiers:

- **Tier A (always):** "this headline deviates from reference framing
  distributions along these named, published dimensions" — humanization,
  agency attribution, passivization, modifier valence, individuation.
- **Tier B (when evidence supports):** "this deviation is large relative
  to (a) the outlet's own baseline, (b) the AP-as-baseline distribution,
  and (c) a neutral paraphrase control" — reported as effect sizes with
  uncertainty, per the statistics in §5.

Tweet/standpoint copy says **"measurable framing asymmetry."** Never
accusation. The rhetorical move is the *juxtaposition*: numbers and both
headlines, side by side, reader judges.

## 2. Reference distributions

Three references, all computed v1:

1. **AP baseline (primary).** The AP corpus defines the neutral reference
   distribution for each metric. AP is the industry's stated attempt at a
   style-guide-controlled register, which makes it the best available
   operationalization of "neutral wire copy."
2. **Outlet's own history (secondary).** Per-outlet running baselines,
   stored per metric, decayed by half-life so the system adapts to
   outlet-level style drift.
3. **Neutral paraphrase control (per-headline).** A minimally-restyled
   control for each scored headline supplies within-subject deltas.

Same-event cross-outlet pairing is the primary *comparison* design:
metrics are always computed identically on the paired headlines.

## 3. Detection target: conditional treatment asymmetry

v1 measures the **asymmetry**, not single-sided sympathy detection:

> P(humanizing modifiers, agency-softening syntax, backgrounded context |
> subject profile X) − P(same treatment | subject profile Y), on matched
> event types.

The detector surfaces headline *pairs and clusters* exhibiting the
asymmetry signature. Single-pole scores exist internally but the surfaced
"interesting outlier" ranking is the paired/clustered delta.

## 4. Instruments

Two-tier instrumentation (decision: option c):

- **Lexicon layer (ground truth).** Curated, versioned lexicons seeded
  from framing-theory literature and prior content analyses of crime
  coverage. Every entry carries a citation and an affect tag set
  (valence, agency, humanizing/criminalizing). Auditable by design:
  anyone can open the YAML and argue with a word.
- **LLM judge (coarse screener).** The judge processes volume; the
  lexicon layer adjudicates. Their **disagreement rate is a published
  metric of every analysis run** — if judge and lexicon diverge on a
  population of headlines, that divergence is itself reported, because
  an unexamined instrument is fatal to a project about instruments.
- **Embedding layer.** Cosine distances in a static embedding space
  (word2vec/GloVe-class) between the headline and its neutral control;
  nearest-cluster membership vs. sympathy/threat seed clusters. Chain:
  parse → lexicon features → judge features → vector features → metrics.

### Metrics (v1, the five locked properties)

| # | Metric | Operationalization sketch |
|---|--------|---------------------------|
| 1 | Agency attribution | Grammatical subject of the violence clause: active agent / patient / passivized event (headline syntax parse) |
| 2 | Modifier valence delta | Connotation of modifiers attached to perpetrator vs victim entities; lexicon VAD + embedding similarity to sympathy/threat centroid |
| 3 | Humanization / individuation score | Count & density of individuating personal detail (hobby, nickname, family) vs category-level identity labels |
| 4 | Embedding distance from neutral paraphrase | cosine(headline, neutral_control) in a static embedding space + cluster deviation |
| 5 | Cross-outlet delta (with AP anchor) | Same metrics on paired headline(s); outlet score vs AP-baseline z-score |

The tweet blurb includes (per §6) top one or two metrics; a generated
stat card page carries the full table with thresholds.

## 5. Statistics

- **Effect sizes over p-values**: standardized deltas (Cohen's *d*
  equivalents where applicable), odds ratios from logistic layer where a
  treatment-vs-baseline contrast fits.
- **Uncertainty**: bootstrap CIs over AP-baseline resamples: resample
  baseline headline metric scores (n ≥ 30 rule before a claim is
  surfaced; below that, "insufficient baseline" is reported, not a claim).
- **Multiple-comparison control** across per-scan candidate pairs:
  Benjamini–Hochberg within scan, report q-values.
- **Threshold gate** (from decision #7): never tweet below the
  pre-registered effect-size threshold; the threshold values live in
  `config/thresholds.yaml`, versioned in the repo.

## 6. Output units

- **Blurb (Mastodon post, ≤500 chars)**: headline excerpt A vs B/the
  baseline → the measured delta in plain language → link to stat card.
  Voice: metric-without-accusation. Outlet IS named (public record),
  but the sentence reports the measurement, not a motive.
- **Stat card**: generated static page (JSON → static HTML in repo or
  gist), carrying: both headline texts verbatim with links, full metric
  table, effect sizes, baseline description (AP), instrument versions,
  lexicon version, thresholds applied, reproduction command.

## 7. Sources (v1 scan set)

Scan: NYT, Fox News, Washington Post, CNN. Baseline: AP.
Ingest: RSS (live-tested feed list in `config/feeds.yaml`), cadence per
`config/scan.yaml`. Fixtures under `fixtures/` (parameterized; tests
assert expected deltas as regression anchors — they run offline).

## 8. Fixture engine

Parameterized fixtures per decision #10, both modes:

- **Slot-substitution mode (primary instrument):** controlled deltas —
  swap modifier slots from the curated sympathy/criminalization lexicon,
  keep syntax fixed, so every measured difference attributes to the
  swap. See §10 for the variance budget.
- **LLM-paraphrase mode (secondary):** naturalness-oriented variants;
  deltas reported separately, labeled by generation mode.

Seeded fixtures (operator-supplied):

```
"ICE claims authority to investigate its own shootings"
"Man suspected in mosque shooting was a quiet high school wrestler"
```

Fixture reports print: control text, variant texts, per-metric deltas vs
control, and an attribution table (which metric moved, in which direction,
and by how much, per the substitution).

## 9. Variant direction ("neutral" vs "controversial")

Variants vary on **framing direction**, not profanity or topic. Direction
axes: humanize-perp / dehumanize-victim / neutralize-agency /
danger-foreground. The "more controversial" variants intensify the
asymmetry signature; "more neutral" variants minimize it. The fixture
report makes the direction programmatically explicit — a variant is only
"controversial" relative to the measurement.

## 10. Keeping judges honest (variance budget)

Drafted by the agent, not yet reviewed by the operator. **No judge —
embedding or LLM — invents magnitude on its own:**

- **Sample-size floor:** claims resting on < 30 baseline samples are not
  surfaced ("insufficient baseline" instead of a claim).
- **Lexicon adjudication:** composite scores are only published when the
  lexicon layer agrees; judge-only deltas are labeled as such.
- **Adversarial compression audit (phase 2):** red-team run where
  substitution variants attempt to maximize a metric gap using
  off-script words; out-of-distribution flags recorded and fed back into
  thresholds.
- **Disagreement publication:** judge-vs-lexicon agreement rate ships
  with every run (§4), so a drifting judge cannot fail silently.

This is the guard that keeps fixture numbers honest while the composite
is young.

## 11. Repository & hosting / compute posture

Public GitHub repo under the operator's account (credentials to be
supplied via Vault at push time, never in chat). Local: git from birth,
MIT license. Local path: `🏗️ projects/rhetoscope` in the operator's
workspace (emoji dir names are real here — never flatten).

Local-first: scanning, embedding, and scoring run on the 4-core host,
scheduled via cron. Heavy jobs can move to GitHub-hosted CI (free on
public repos) — exact free-tier allowances and runner specs will be
recorded in `research/infrastructure.md` once verified against live
docs. Mastodon is the publishing target (operator decision; the X API
is paywalled, Mastodon's is free). Stat cards can be served from
GitHub Pages, so hosting cost rounds to zero.

## 12. Roadmap

- **v0 (this repo, now):** fixture engine, lexicons, five metrics,
  offline tests, fixture report command. No feeds, no posting.
- **v1 (this repo + feeds):** live RSS ingest (4 outlets + AP), pairing /
  clustering to same-event groups, AP-baseline outliers, draft-gated
  Mastodon posts (manual review queue).
- **v2:** pass-4 variance-budget tightenings, per-outlet baselines,
  effect-size threshold auto-gating fully automated, stat cards as
  GitHub Pages, pattern-of-record across persistent job runs.

## 13. Editorial policy (per decision #11: "capable of tweeting")

The persistent job runs the full pipeline and enqueues **drafts**. A
draft becomes a post only when (a) the effect-size gate passes, and (b)
a human (initially the operator; later possibly a rotating reviewer)
releases it from the review queue. The launch posture is capable-of-tweeting
with a human release step, not autonomous posting. The automation exists;
the release is ours.
