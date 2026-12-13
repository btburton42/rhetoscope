# Research foundation: vectorized rhetoric, and what it can and cannot prove

Working notes for rhetoscope v0. Every claim below is either cited to a source
verified against its primary page in this session, or explicitly marked
`[unverified]` / `[AGENT]` where that was not possible.

## 1. The thesis, stated precisely

The thesis this project tests is narrower than "LLMs prove racism." It is:

> Distributional language models encode the connotative structure of a
> culture's speech. That structure is measurable — as projections onto
> semantic axes, as association strengths between term sets, as distances
> from a neutral reference — and patterned differences in it across
> outlets covering the same event are *evidence of framing* that is
> invisible to a reader encountering one headline at a time.

That is what "statistical proof of rhetoric" can honestly mean: proof that a
measurable property of the text deviates, reproducibly, from a reference
distribution. It is **not** proof of author intent, and it is **not** proof of
effect on a given reader. Those are separate empirical claims requiring
experiments, and the literature that supplies them is cited separately below.

## 2. Why embeddings can measure connotation at all

Word-embedding models represent semantic relations as geometric relations
between vectors in a high-dimensional space, "operationalizing a relational
model of meaning consistent with contemporary theories of identity and
culture."[1] The operational consequence for this project: a difference
direction such as `sympathetic − threatening` (built from seed terms) defines
an axis, and any headline's modifiers can be projected onto it. This is not a
novel technique of ours — it is the established sociological method of
measuring culture with embeddings, where "the projection of words onto these
dimensions reflects widely shared cultural connotations when compared to
surveyed responses and labeled historical data."[1]

The strongest evidence that these projections are not artifacts is temporal
validation: embedding-based association metrics track a century of U.S. gender
and ethnic stereotypes and correlate with Census occupation and demographic
shifts.[2] When a measure moves with independently-recorded social reality, it
has earned some credibility.

The critical caveat, from the same methodological tradition: embeddings encode
the biases of their training corpora, not an objective semantics. The
word-embedding association tests replicate human Implicit Association Test
biases, showing that "text corpora contain recoverable and accurate imprints of
our historic biases, whether morally neutral as towards insects or flowers,
problematic as towards race or gender, or even simply veridical, reflecting the
status quo distribution of gender with respect to careers or first names."[4]

For rhetoscope this cuts both ways, and the design must carry both edges:
**the bias is the signal we measure** (a corpus that never associates "quiet
wrestler" with a Black suspect is *exactly* the pattern we are detecting), but
**the instrument is therefore not neutral** — it inherits whatever its own
training corpus believed. That is why DESIGN.md §4 pairs embeddings with an
auditable lexicon layer and publishes judge-lexicon disagreement rather than
trusting either alone.

## 3. Framing is a measurable quantity, and its axes are antonym pairs

The relevant computational framing literature has converged on a workable
operationalization: microframes as antonym axes, with a text characterized by
its **bias** (which pole it leans toward) and **intensity** (how strongly).
FrameAxis does this without manual annotation and recovers sentiment, topic,
and partisan structure.[6] The framing definition it operationalizes is the
canonical one: "Framing is a process of emphasizing a certain aspect of an
issue over the others, nudging readers or listeners towards different
positions on the issue even without making a biased argument."[6]

That last clause is the whole point of the project. A headline can nudge
"without making a biased argument" — no slur, no false statement, just
selection and salience. Which means the rhetoric is invisible to fact-checking
and visible only to measurement.

**Design consequence (adopted):** metrics 1–5 in DESIGN.md §4 are restated as
antonym-axis projections with separate bias and intensity outputs, following
FrameAxis[6], rather than as ad-hoc scores. A "humanization bias" of +2 and an
"intensity" of 0.9 is a more defensible publishable unit than a raw count.

## 4. The empirical literature on racialized crime framing

The asymmetry the project exists to measure is documented, quantitatively, at
article and broadcast level. The load-bearing findings, with their scope
conditions intact:

- **Terrorism vs. mental illness labels.** Controlling for fatalities, group
  affiliation, and existing mental illness, "the odds that an article
  references terrorism are approximately five times greater for a Muslim
  versus a non-Muslim perpetrator."[3] Critically, the same study found **no**
  significant White/non-White difference in mental-illness references — a
  boundary condition that forbids the popular stronger claim.[3]
- **Humanizing language, and its limit.** In 7,048 documents covering 2,170
  shootings, shooters racialized as white were more likely to be described
  with kind and compassionate language — but **also** more likely to be
  described as "bad" or "evil."[5] Humanization and valence are therefore
  **orthogonal dimensions**, not one sentiment score. This directly changed
  the design: see §6.
- **Agency obfuscation.** In U.S. television news, the media use "semantic
  structures—such as passive voice, nominalizations, and intransitive verbs—
  that obscure responsibility more often in cases of police killings than in
  cases of civilian killings," and exposure to that language reduces
  attributions of moral responsibility, especially for unarmed victims.[8]
  The paper's four obfuscation dimensions — passive voice, no-agent,
  nominalization, intransitive — are adopted verbatim as the sub-dimensions
  of metric 1.

**Scope discipline (must survive into any published claim):** these studies
measure *articles* and *broadcasts*, not headlines alone. Frisby's 75%/25%
"hero" result is story-level across 170 stories, not a headline effect.
Headline-only evidence is thinner than the article-level literature, so
rhetoscope must never relabel an article-level finding as a headline effect.

## 5. Model-layer risks that the design must actively resist

- **LLM judges are biased instruments.** Strong judges exceed 80% agreement
  with human preference yet exhibit position, verbosity, and
  self-enhancement biases.[13] Order alone can hack rankings: "the quality
  ranking of candidate responses can be easily hacked by simply altering
  their order of appearance in the context."[14] Using an
  LLM judge as ground truth for *racial framing* inherits these biases
  invisibly.
- **Descriptive vs. prescriptive annotation.** LLMs outperform fine-tuned
  encoders on descriptive headline sentiment, and calibration improves with
  prescriptiveness "yet the optimal level varies."[7] There is no single
  correct prompt. This is why the project keeps a lexicon as adjudicator and
  treats the judge as a screener only.
- **Short-text sentiment is hard.** Headlines "often evoke sentiment by
  intentionally portraying entities in particular ways, making targeted
  sentiment analysis (TSA) of headlines a worthwhile but difficult task."[7]
  Our own v0 demonstrates this: the lexicon misses euphemism distance
  entirely ("shootings by its agents" vs "its own shootings"), which is why
  metric 4 exists and why the fixture report prints honest zeros rather than
  inventing signal.

## 6. What v0 actually established, by execution

These are results of running the code, not literature claims:

- The two seed fixtures parameterize into 11 and 18 controlled variants; each
  variant substitutes exactly one slot, so every delta attributes to one swap.
- The wrestler control scores humanization=2 ("quiet", "wrestler"), and the
  neutral variants ("a 24-year-old area resident") drop it to 0 — a measured
  +2 humanization delta with the event framing held constant.
- The ICE control scores agency=+1.0 (agent_active, monopoly claimed);
  oversight variants score 0.0 (shared_authority) — a measured +1.0 agency
  delta. Monopolizing variants ("stonewalls", "insists it alone may review")
  stay at +1.0. This is the fixture that demonstrates the *asymmetry* design:
  the same event, same outlet register, agency moved by word choice alone.
- Valence and humanization move independently in the fixture table, which is
  the practical echo of the Bridges et al. finding.[5]

## 7. Open questions the research does not settle

- **Does the effect survive on headlines alone?** The article-level evidence
  is strong; headline-level is sparse. v0's first live scan is the experiment
  that answers this for our four-outlet set.
- **What is the right neutral reference?** AP-as-baseline is an
  operationalization, not a validated neutral corpus. If AP's wire copy
  carries its own framing regularities, every z-score inherits them. This
  needs an adversarial check: score AP against AP.
- **Cross-outlet pairing requires event matching.** RSS gives us timestamps
  and rough titles, not reliable event IDs. v1's pairing heuristic
  (title-token overlap + same-day window) will produce false pairs; the
  false-pair rate must be measured before any pairing-derived claim ships.

## Sources

[1] https://arxiv.org/abs/1803.09288 — Kozlowski, Taddy & Evans — The Geometry of Culture (ASR 2019)
[2] https://www.pnas.org/doi/10.1073/pnas.1720347115 — Garg et al. — Word embeddings quantify 100 years of stereotypes (PNAS 2018)
[3] https://digitalcommons.unomaha.edu/cgi/viewcontent.cgi?article=1110&context=criminaljusticefacpub — Betus, Kearns & Lemieux — How Perpetrator Identity (Sometimes) Influences Framing (Communication Research 2021)
[4] https://pubmed.ncbi.nlm.nih.gov/28408601 — Caliskan, Bryson & Narayanan — Semantics derived automatically contain human-like biases (Science 2017)
[5] https://www.frontiersin.org/journals/psychology/articles/10.3389/fpsyg.2022.966980/full — Bridges et al. — Husband, father, coward, killer (Frontiers in Psychology 2022)
[6] https://peerj.com/articles/cs-644 — Kwak et al. — FrameAxis (PeerJ Computer Science 2021)
[7] https://aclanthology.org/2024.wassa-1.27 — Juros, Majer & Snajder — LLMs for Targeted Sentiment in News Headlines (WASSA 2024)
[8] https://nber.org/papers/w30209 — Moreno-Medina, Ouss, Bayer & Ba — Officer-Involved (NBER WP 30209 / QJE 2025)
[13] https://arxiv.org/abs/2306.05685 — Zheng et al. — Judging LLM-as-a-Judge with MT-Bench (NeurIPS 2023)
[14] https://aclanthology.org/2024.acl-long.511 — Wang et al. — Large Language Models are not Fair Evaluators (ACL 2024)
