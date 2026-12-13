# rhetoscope

Turn headlines into measurements. A Python library that detects statistical
framing asymmetries in news headlines — who gets humanized, whose agency
gets grammatically softened, whose violence gets passivized — and drafts
Mastodon posts that show the numbers next to the text, letting the
juxtaposition do the arguing.

> Thesis: word2vec-class distributional semantics and LLM token analysis
> give us, for the first time, cheap statistical evidence of rhetoric —
> including racist rhetoric — that operates in plain sight. This library
> measures that rhetoric without accusing anyone: it reports deltas,
> effect sizes, and confidence intervals.

## Status

Pre-alpha. See [DESIGN.md](DESIGN.md) for the full architecture and the
measured-claim contract ("measurable framing asymmetry", never "this outlet
is X").

## Principles

1. **The bot reports measurements, not accusations.** Output format:
   "headline A spends 3× more words humanizing its subject than headline B
   covering the same event — judge for yourself."
2. **Measurement instruments must themselves be examined.** Lexicons are
   the auditable ground truth; an LLM judge is only a coarse screener, and
   its disagreement rate with the lexicon is itself reported.
3. **Every published number is reproducible** from the repo: input
   headline, instrument version, model version, and thresholds are logged
   with each stored analysis.

## License

MIT (code). Lexicon contents and research notes: CC-BY-4.0.
