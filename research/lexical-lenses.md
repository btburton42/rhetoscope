# Lexical lenses: what the grammatical signal actually is

Asked to research lexical lenses for three things: passive voice, how the
victim is framed, and whether the victim or perpetrator is a person of color.
The instruction was **less regex, more grammatical analysis**. This note is
what the literature offers, what is licensable, and what was measured on the
live corpus.

## 1. Passive voice is a parse-tree fact, not a regex fact

### The regex is nearly blind, measured

Before this change `read_headline` detected passive voice with `_PASSIVE`, a
regex requiring a `was/were/is/are/been/being` auxiliary. Measured on the live
corpus (262 unique headlines):

```
regex passive flag True:          7 / 262  (2.7%)
headlines containing "by" (18) flagged:  0 / 18 (0%)
  of which true dep=agent (13):          0 / 13
```

Of the 18 headlines containing the word "by", 13 are genuine agent phrases
(`dep=agent`) and 5 are nominal uses that are not passives at all ("Fatal
Shootings by Immigration Agents", "meddling by DOJ", "vote by Philippine
senators"). The regex flags **none** of the 13. Examples:

- *Man Shot by ICE Agent in Austin Pleads Guilty to Assaulting Officer*
- *Beloved California ER nurse, 28, killed by suspected drunken driver*
- *Driver shot by federal agent in San Francisco shouted death threats*
- *Repeated gunshots fired on live TV as ex-lawmaker shot by assassins*

These are the constructions the thesis is about — the agent is right there in
a by-phrase, the victim is in subject position, and the regex scores them
`agent=none obf=1`, indistinguishable from an agentless passive.

### Why: headlines drop the auxiliary

Standard passives are `nsubjpass` + `auxpass` + `VBN`. News headlines drop the
auxiliary, so dependency parsers lose the passive relation entirely. This is a
known, documented failure, not a quirk of our corpus: a Stack Exchange thread
on exactly this shows *"Rayshard Brooks Fatally Shot By the Atlanta Police"*
tagged with no `nsubjpass` because the auxiliary is missing.[5] The same
thread notes conventional passive criteria (aux be/get + past participle + no
direct object) do not hold for headlines.

### The parse-based alternative, measured

With spaCy `en_core_web_sm` (MIT),[13] on the same 262 headlines:

```
by-agent (dep=agent)        13 (5.0%)   all missed by regex
VBN acl/relcl (reduced)     26-32 (10-12%)  all missed by regex
auxpass                     15 (5.7%)
nsubjpass                   11 (4.2%)
regex passive                7 (2.7%)
```

The parser recovers **roughly twice as many passive constructions as the
regex**, and it does so grammatically: `dep=agent` on the `by` phrase,
`tag=VBN` with `dep=acl`/`relcl` for the reduced passives ("One **killed** in
overnight shooting", "nurse ... **killed** by ...").

**Precision caveat, measured by inspection of all 26 `acl`/`relcl` hits:**
most are genuine reduced passives, but a minority are adjectival participles
("known as Tommy Robinson", "involved in the killing", "named world's oldest
person"). Tagging every `VBN acl` as passive over-counts; the safe reading
needs a transitivity check (a `by`-agent phrase, or a verbal reading) before
counting it. That is the difference between a 26-hit list and a defensible
passive count.

### Existing tools

- **PassivePy** (MIT) — spaCy-based passive detection, reported 97-98%
  agreement with human coding on two validation sets.[11][15] It splits
  "full passive" (with by-phrase) from "truncated passive" (without) — the
  exact distinction the thesis needs. Note its documented design assumes
  spaCy's `nsubjpass`, so its headline performance is unverified here and
  should be measured before adoption.
- **Igo 2007 (Riloff)** — the reduced-passive problem is old: a learned
  classifier over shallow-parser features (lexical, POS, transitivity) for
  passives whose "to be" auxiliary is missing.[14] Ablation: lexical, POS and
  transitivity features mattered most. This supports building a small
  reduced-passive classifier rather than a larger regex.
- **spaCy `en_core_web_sm` (MIT)** — commercial use and redistribution
  permitted; trained on OntoNotes 5 under an LDC commercial license Explosion
  obtained, and the model artifact itself is distributed MIT.[12][13] Safe for
  this repo.

### The counter-result that must travel with any "passive hides the agent" claim

Lingle 2018 (PhD) tested whether nominalizations and agentless passives
actually "mystify" social actors. **Readers inferred the missing actors
correctly in a majority of cases**, with textual constraints and background
knowledge affecting accuracy.[1] That does not erase the rhetorical effect —
it complicates the strong claim that the construction alone conceals
responsibility. Any blurb claiming "this headline hides who did it" needs to
distinguish *syntactically absent agent* (measurable, true) from *reader
cannot tell who did it* (empirically often false).

## 2. How the victim is framed

The literature's operational vocabulary for this is mostly CDA/annotation
guidelines rather than a downloadable lexicon:

- **FIGNEWS 2024 annotation guidelines** treat passive verbs of killing or
  destruction where the agent is never named, and nominalizations like
  "bombardment" as measurable bias cues, alongside kinship terms that steer
  sympathy.[3] That maps to what `intrinsic.py` already computes
  (`detail_subject`, `person_detail_words`, `person_share`), plus the missing
  piece: voice.
- **Headlinese / CADS work** documents systematic omission of auxiliaries and
  agents in headlines and a high noun-to-verb ratio as a strategy of
  institutional detachment.[6]
- **Frame detection datasets**: the Gun Violence Frame Corpus (GVFC) is
  headline-level, domain-expert annotated, 21 US outlets — but it classifies
  issue frames (gun control, mental health, etc.), not victim framing, and is
  the kind of resource that would need a licensing check before use.[2] A
  general news-framing model was shown to be sensitive to *which mechanism*
  framed the text — lexical framing is the easiest to detect, agency/
  prominence edits the hardest.[4] That is a reason to prefer structural
  measures (voice, subject position) over an off-the-shelf "bias" classifier.

**What does not exist**, as far as this search reached: a ready lexical
resource for victim framing specifically. The honest position is that victim
framing is measured better structurally (who is the grammatical subject, who
is the agent phrase, whose biography is spent) than by a vocabulary list.

**One verb-level lexicon does exist and fits the victim question.** Connotation
frames (Sap et al. 2017) score ~1,700-2,000 transitive verbs for the *power*
and *agency* the verb implies between agent and theme — e.g. "X *implored* Y"
puts X below Y, "X *demanded* from Y" above.[7] That is a measure of how a verb
positions the people it names, which is close to "how the victim is framed" at
the predicate level. Two limits: inter-annotator agreement is low
(Krippendorff's α = 0.34 power, 0.27 agency, per the paper), and the packaged
implementations are GPL-3.0 (riveter-nlp, Sap et al.),[8] which is a
redistribution constraint for this MIT repo. Usable for research, not a
drop-in.

## 3. Is the victim or perpetrator a person of color?

There are real, citable name-based tools; none of them is an off-the-shelf
drop-in here:

- **Rosenman, Olivella & Imai (2023)**, *Scientific Data* — the largest
  public dictionary of first, middle and surnames with P(race|name) for five
  groups (White, Black, Hispanic, Asian, Other): 136k first names, 125k
  middle, 338k surnames, from voter files in six Southern states. Replication
  data on Harvard Dataverse is **CC0 1.0**.[9] This is the most usable route
  for a redistributable repo: name → probability distribution, not a hard
  label.
- **NamePrism** — name-based nationality/ethnicity classifier, 6 US
  ethnicities, API for academic research, non-commercial.[10] Useful for a
  prototype, not for a redistributable product.
- **BISG / RAND** — "public domain and free for use" subject to terms;
  Bayesian surname + geocoding, needs an address/geocode the headline text
  does not provide.[16]
- **wru** (R cran) — BISG implementation over the same surname data.

### Why this is hard in a headline, specifically

1. A headline usually names **one** person, sometimes only by role ("officer",
   "driver", "suspect"). With no name there is nothing to infer from.
2. Name-based inference is a **probability over a population**, not a fact
   about an individual. A P(Black|name) of 0.61 is not "this person is Black".
   Any output must carry the distribution and a "not applicable / insufficient
   signal" path, not a binary.
3. The "race of the person in the headline" is the wrong target for the
   thesis anyway. The thesis is about **whether the framing differs by the
   perceived race of the subject** — a corpus-level comparison, not a label on
   one headline. That argues for inferring demographics only in aggregate, or
   only when a name is actually present.

## Implemented — the measured after-number

`grammar.py` replaces `_PASSIVE`. Re-measured on the live corpus (263
headlines) through `read_headline`:

```
                                  before (regex)   after (parse)
passive flagged                    7 / 263  2.7%    40 / 263 15.2%
by-phrase headlines flagged        0 /  13          13 /  13
agent string recoverable                  no          yes (voice_agents)
```
Rule: passive when `auxpass`, or a `dep=agent` by-phrase, or a VBN
`acl`/`relcl` with no `nsubj` child; NOT passive when a `nsubj` child is
present (that is an active relative clause — "claims Trump made").

Two known limits, still open and still measured:

* Adjectival participles still pass as passive: "involved in", "known as",
  "named world's oldest person" are VBN `acl`/`relcl` with no `nsubj`.
* One true reduced passive is missed: "First new land mammal **discovered**
  in U.S. in decades" — the VBN heads a noun, and the noun is not in the
  nominal list, so the rule skips it.

spaCy is a hard dependency, not optional: a missing parser used to read every
headline as "not passive", which inflated `snowflake._agency` and inverted
the pre-registered anchor ladder. It now raises with a fix in the message.
CI installs `en_core_web_sm` explicitly, because it is not on PyPI.

## What this implies for the instrument

1. **Replace the passive regex with a parse-based voice measure.** Measured
   gain: 2.7% → 5.0% by-agent plus ~12% reduced participles, with a
   transitivity check required to keep precision. spaCy MIT model is licensed
   for it.
2. **Keep the strong claim honest.** Establish voice from syntax; do not
   claim readers could not recover the agent (Lingle counter-result).
3. **Add a `by`-agent extractor.** `dep=agent` gives the actual agent string
   ("ICE Agent", "federal agent", "suspected drunken driver"). That is the
   "who did what to whom" the thesis wants, and the regex never produced it.
4. **Demographics last, as distributions, or only in aggregate** (CC0 Harvard
   dictionary) — not as a per-headline label.
5. **Rerun the measured table after implementing.** Done above: the 0/13
   by-phrase result is the before-number, 13/13 is the after.

## Sources

[1] https://etheses.bham.ac.uk/id/eprint/8316/2/Lingle18PhD.pdf — Lingle 2018 PhD: Nominalizations, agentless passives, and social actor mystification
[2] https://aclanthology.org/anthology-files/pdf/K/K19/K19-1047.pdf — Liu et al 2019 K19-1047: Detecting Frames in News Headlines (Gun Violence Frame Corpus)
[3] https://research.elamur.ai/free/en/papers/bourahouat-2024-guidelines-specialists-fignews-2024-shared — FIGNEWS 2024 annotation guidelines (passive verbs/nominalization as bias cues)
[4] https://arxiv.org/pdf/2609.11769 — Recognizing Is Not Reversing: A Controlled Inversion Test of Fact-Preserving News Framing
[5] https://datascience.stackexchange.com/questions/76201/detect-passive-voice-in-headlines — Detect passive voice in headlines (spaCy nsubjpass fails on dropped auxiliaries)
[6] https://al-aasar.com/index.php/Journal/article/download/2018/1664/3572 — Headlinese nominalization and agentless passives in newspaper headlines (CADS)
[7] https://maartensap.com/connotation-frames — Sap et al 2017 Connotation Frames of Power and Agency (download page)
[8] https://github.com/maartensap/riveter-nlp — riveter-nlp (GPL-3.0) connotation frames package
[9] https://imai.fas.harvard.edu/research/names — Rosenman Olivella Imai 2023: Race and ethnicity data for first, middle, and last names (Scientific Data / dataverse)
[10] https://name-prism.com — NamePrism name-based nationality/ethnicity classifier
[11] https://github.com/mitramir55/passivepy — PassivePy (MIT): passive voice detection, spaCy-based, 97-98% agreement
[12] https://github.com/explosion/spaCy/issues/3632 — spaCy en_core_web_sm MIT licensing discussion (OntoNotes-trained)
[13] https://spacy.io/models/en — spaCy English models: en_core_web_sm MIT license
[14] https://www2.cs.arizona.edu/~riloff/pdfs/Official-Igo-MSThesis.pdf — Igo 2007 MS thesis: Identifying reduced passive voice in shallow parsing environments
[15] https://osf.io/preprints/psyarxiv/bwp3t_v1 — Sepehri Mirshafiee Markowitz 2022: PassivePy (PsyArXiv preprint)
[16] https://rand.org/health/surveys/tools/bisg.html — RAND Bayesian Improved Surname Geocoding (BISG)
