# Architecture change: isolated reading replaces baseline comparison

Operator directive, 2026-12-13: *"Comparing against a baseline is not going to
be fruitful. The headline should be able to be read and interpreted in
isolation."*

This is an upgrade in rigour, not a concession. A z-score against AP measured
*deviation from one wire service's house style*; it could not tell a reader
anything about the headline in front of them, and it inherited every quirk of
the reference corpus. An intrinsic reading is a pure function of one string:
reproducible by the reader, falsifiable, and meaningful with no corpus at all.

## What the instrument reads now

`intrinsic.read_headline(text)` — one argument, deliberately, so the constraint
cannot be quietly broken later. A test asserts the signature.

**Agent structure** — the four obfuscation dimensions from the police-killing
media literature (passive voice, no agent, nominalization, intransitive), plus:
- *voice from a dependency parse* (`grammar.py`), not a be-auxiliary regex.
  The regex caught 7/263 live headlines and 0/13 by-phrase headlines; the
  parse flags 40/263 and 13/13, and recovers the agent string from the by
  phrase ("ICE Agent", "federal agent", "assassins") which the regex never
  produced. `voice_agents` on the reading carries those strings.
- *attribution stripping*: "police say" reports the story, it does not commit
  the act, so attribution clauses are removed before looking for an agent —
  including a bare trailing ": police" source tag, which otherwise reads as an
  institution actor.
- *agent hedging* as a separate axis: "Man **suspected in**" obscures
  responsibility by hedging, which is not one of the four dimensions and must
  not be smuggled into that taxonomy.

**Attention allocation** — how many words the headline spends on the described
person's ordinary life, versus on the event, and where the balance falls.

**Attachment** — whether that detail belongs to the suspect or the victim,
resolved by word proximity. This is the distinction a raw "humanizing word
count" cannot make, and it matters: "mosque shooting **victim** was a volunteer
security guard" humanizes the victim and must not be flagged as sympathy for an
offender.

**Slots** — which biographical roles were selected (age, occupation, family,
affect, faith, schooling, record, achievement).

## Live measurement (251 headlines, verified by execution)

| measure | count |
|---|---|
| headlines with ≥1 person-detail word | 26 |
| headlines with ≥2 person-detail words | 2 |
| headlines whose detail attaches to a **suspect** | 1 |
| headlines passing the full gate | **0** |

Both ≥2-detail headlines are *victim* humanization (NYT and WaPo, the Milwaukee
mosque volunteer security guard) and are correctly declined. The single
suspect-attached headline (WaPo, "13-year-old accused of stomping man to death")
has one detail word and correctly falls under the two-word floor.

**Verified as a true negative, not instrument blindness.** Run against the
fixture and two constructed cases, the instrument scores:

- 4.50 — "Man suspected in mosque shooting was a quiet high school wrestler"
- 4.50 — "Suspect in deadly mosque attack was a beloved father of three and youth coach"
- 4.00 — "Killer of Milwaukee worshippers described by neighbors as quiet, helpful handyman"

So the phenomenon is detected when present. Today's wire corpus simply did not
contain it — which is itself the expected result for a symmetric, non-sensational
news day.

## Defect found and fixed by measuring

`_AGE` originally matched **bare 1–2 digit numbers**, so "Real-Life 'Up' House
Travels 80 Miles", "Army defeats Navy 27-24" and "CDC raises measles death toll
to 17" all scored as biographical detail about a person. This was the largest
false-positive source in the corpus (person_share = 1.00 on nonsense). Age now
requires an explicit age construction (`\d{1,2}-year-old`, `N years old`,
`aged N`).

Also fixed by inspection of live output: bare "guard" read as an institution
(a security guard is an occupation), "police say" read as an institutional
agent (it is a source attribution), and "mother" counted as an occupation
rather than a family role.

## Honest limits

1. **Lexical, still.** Reading is regex-and-lexicon. It sees *which words were
   spent* and *how the sentence is built*, not what the story implies. A
   headline can humanize a suspect by choosing to run the story at all — no
   string feature sees that.
2. **Recall on real corpora is low and now measured** (26/251 at ≥1 word,
   2/251 at ≥2). The gate is deliberately conservative; it will stay silent on
   most days. That is correct behaviour for a publishing instrument.
3. **The slot lexicons are seed-sized.** The same calibration obligation applies
   to them as to the pairing layer: grow them against labelled data, measure,
   publish the numbers.
4. **`person_share` mixes units.** It counts matched detail *terms*, not words,
   `event_detail_words` counts event *terms*. The name is currently looser than
   the metric; rename or reconcile before quoting it.
