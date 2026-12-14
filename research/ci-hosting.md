# Running rhetoscope on GitHub Actions

Decision: run the embeddings layer in Actions rather than as a local cron.
Reasons, in order of weight:

1. **A cron on this host is not a cron.** It only fires while the machine is
   awake. Actions fires on a schedule from GitHub's infrastructure.
2. **The runners are better than this box.** `ubuntu-latest` is 4 CPU / 16 GB /
   14 GB SSD, versus this host's i5-2520M (2011, no AVX2) / 16 GB. Embedding
   inference measured at 71 headlines/s here; Actions will be faster.
3. **Free.** Standard runners on a **public** repository are free and unlimited.

Verified against primary docs this session:
- `docs.github.com/en/actions/reference/runners/github-hosted-runners` —
  "Use of the standard GitHub-hosted runners is free and unlimited on public
  repositories"; `ubuntu-latest` = 4 CPU, 16 GB RAM, 14 GB SSD.
- `docs.github.com/en/billing/concepts/product-billing/github-actions` —
  public-repo standard runners "remain free independently and do not reduce the
  included compute usage". Private repos: 2 CPU, $0.006/min against included
  compute. Cache storage: 10 GB per repo. Artifact storage on Free: **500 MB**
  (why drafts are kept tiny and retention is 14 days).

## Job shape

```
test        (no ML)      ~1 min   every push + PR
  └── embeddings         ~2 min   torch + MiniLM, stance sign check
        └── scan         ~1 min   daily 13:17 UTC, drafts artifact only
```

`test` deliberately installs only `.[dev]` — no torch. If core logic breaks, you
know in a minute, and an embedding-install failure cannot mask it.

## Three correctness details that are easy to get wrong

**CPU-only torch.** The default index resolves `torch==2.15.0+cu132` (CUDA,
~2.5 GB) on a machine with no GPU. Set once at workflow level:

```yaml
env:
  PIP_EXTRA_INDEX_URL: https://download.pytorch.org/whl/cpu
```

Verified locally: resolves `torch==2.15.0` with no `+cu` suffix.

**No publishing from CI.** Every job is drafts-only. Nothing posts to a social
platform from a workflow, because a scheduled job with posting credentials is a
joke that escapes on the bad day.

**The sign check is the real test.** `embeddings` asserts that the sympathetic
example scores *above* the condemnatory one. This is not ceremony — when first
run locally it **failed**, and the failure exposed a genuine bug: the CLI's
default demo sampled `[p[0] for p in pairs][:4]`, i.e. four *sympathetic*
sentences, so cond-2 was being compared against sym-2. The check compares
`rows[0] > rows[1]`, which is only meaningful when the rows alternate. Both the
bug and the check are now pinned by `tests/test_stance_cli.py`.

## What CI does not solve

- **The instrument is still unvalidated.** 12 hand-written pairs, 12/12
  leave-one-pair-out. Pipeline reliability and measurement validity are
  different problems; running it on better hardware does not make the number
  truer.
- **The gate passes 0 of 251 live headlines.** Until a hand-coded subset exists
  with Krippendorff's alpha per metric, that zero is indistinguishable from
  blindness.
- **Model download on every cold cache.** 87.3 MB. Cached via `actions/cache`
  with key `hf-minilm-l6-v2`; hostile to the 10 GB cache allowance only if the
  key is varied carelessly.

## Cost model

Public repo, standard runners: **$0**. The only billable surfaces are artifacts
(500 MB on Free, drafts are ~bytes) and cache (10 GB allowance, model is
87 MB). A daily run uses roughly 4 runner-minutes of a free, unmetered pool.

## To publish

The workflow is written and validated; it has never run, because the repository
has no remote. Remaining steps are yours to authorize:

```bash
# 1. create the EMPTY public repo on github.com (no README, no .gitignore)
# 2. then either:
gh auth login                                   # device-code flow, token stays out of chat
git remote add origin git@github.com:<you>/rhetoscope.git
git push -u origin main
# or, if gh isn't installed:
sudo apt install gh && gh auth login
```

Until then, `research/infrastructure.md` §3's earlier claim that CI was
"verified" was premature — the file is valid YAML and every step was exercised
locally, but GitHub has never executed it.
