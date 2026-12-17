"""Grammatical voice: passive detection from a dependency parse, not a regex.

WHY THIS EXISTS (measured, research/lexical-lenses.md)
------------------------------------------------------
The previous `_PASSIVE` regex required a be-auxiliary. Headlines drop it, so
the regex caught 7/262 live headlines (2.7%) and **0/18** `by`-phrase
headlines — including "Man Shot by ICE Agent in Austin", "Driver shot by
federal agent in San Francisco", "Beloved California ER nurse, 28, killed by
suspected drunken driver". Those are exactly the constructions this project
exists to name: victim as subject, agent right there in a by-phrase.

Parse-based voice, measured on the same 262 headlines (spaCy en_core_web_sm,
MIT): 39 passive constructions (14.9%) vs 7 by regex. The parser sees
`auxpass` (periphrastic), `agent` (a by-phrase naming the actor), and VBN
participles that are reduced passives ("One killed in overnight shooting").

LENS DEFINITION — read this before changing the rule, because recall and
precision trade off and the choice was deliberate:

A predicate is PASSIVE when:
  a. it has a passive auxiliary (auxpass) — "was shot", "is charged"; or
  b. it has an agentive by-phrase (dep=agent) — "shot by ICE Agent", which
     keeps the agent named but still puts the victim in subject position; or
  c. it is a VBN participle heading a noun (acl/relcl) with no nsubj child —
     the reduced passive "nurse, 28, killed by...";

and it is NOT passive when a nsubj child is present, because that is an
active relative clause: "false claims Trump made" has `made` with nsubj
`Trump`, and is active.

KNOWN LIMITS (measured, not fixed, not hidden):
  * Adjectival participles escape: "involved in", "known as", "named X" are
    VBN acl/relcl with no nsubj and read as passive under rule (c). They are
    rare in the 26-hit sample but they are there.
  * One true reduced passive is lost: "First new land mammal discovered in
    U.S. in decades" — `discovered` heads the noun `mammal`, but the noun is
    not in the nominal list, so (c) misses it.

`voice_note()` returns None when the parser is not installed, which is the
supported state in the dev extra and in the CI `test` job. Grammar measures
degrade to absent; they never silently become the old regex.

Caching: spaCy's PhraseMatcher-style lru_cache keeps the model warm and makes
`read_headline` deterministic across calls (there is no clock or corpus in
it). The CI `test` job never imports spaCy; the `embeddings` job (which
already installs torch) gets a fast CLI smoke check.
"""
from __future__ import annotations

from functools import lru_cache
from typing import NamedTuple

MODEL_NAME = "en_core_web_sm"


class Voice(NamedTuple):
    """Grammatical voice evidence for one headline."""

    passive: bool
    reason: str  # auxpass | agent | reduced | ""
    agents: tuple[str, ...]  # strings from `by`-phrases (dep=agent)
    predicates: tuple[str, ...]  # the verb tokens carrying the voice


@lru_cache(maxsize=1)
def _load_model():
    import spacy

    return spacy.load(MODEL_NAME)


def _voice_from_doc(doc) -> Voice:
    reasons: list[str] = []
    agents: list[str] = []
    preds: list[str] = []

    for tok in doc:
        if tok.dep_ == "auxpass" and tok.head.tag_ in ("VBN", "VBD"):
            reasons.append("auxpass")
            if tok.head.text not in preds:
                preds.append(tok.head.text)
        if tok.dep_ == "agent":
            reasons.append("agent")
            # the agent noun is the pobj of the by-phrase ("by ICE Agent")
            pobj = next((c for c in tok.children if c.dep_ == "pobj"), None)
            if pobj is not None:
                agents.append(pobj.text)
            if tok.head.text not in preds:
                preds.append(tok.head.text)
        if tok.tag_ == "VBN" and tok.dep_ in ("acl", "relcl", "conj"):
            has_nsubj = any(
                c.dep_ in ("nsubj", "nsubjpass", "csubj") for c in tok.children
            )
            if not has_nsubj:
                reasons.append("reduced")
                if tok.text not in preds:
                    preds.append(tok.text)

    # de-duplicate, preserve first-seen order
    seen: set[str] = set()
    reasons = [r for r in reasons if not (r in seen or seen.add(r))]
    seen.clear()
    preds = [p for p in preds if not (p in seen or seen.add(p))]
    seen.clear()
    agents = [a for a in agents if not (a in seen or seen.add(a))]

    reason = reasons[0] if reasons else ""
    return Voice(
        passive=bool(reasons),
        reason=reason,
        agents=tuple(agents),
        predicates=tuple(preds),
    )


def voice_note(text: str) -> Voice:
    """Parse-based grammatical voice for one headline.

    Raises a clear error when the parser or model is missing. Do NOT soften
    this back to returning None/False: a headline read as "not passive" when
    the parser is absent inflates the agency score (snowflake._agency) and
    silently inverts the pre-registered anchor ladder. Better to fail loudly.
    """
    if not text or not text.strip():
        return Voice(passive=False, reason="", agents=(), predicates=())
    try:
        nlp = _load_model()
    except ImportError as exc:  # spacy not installed
        raise RuntimeError(
            "rhetoscope needs spaCy for grammatical voice: pip install spacy "
            "&& python -m spacy download en_core_web_sm"
        ) from exc
    except OSError as exc:  # spacy present, model package missing
        raise RuntimeError(
            "spaCy model en_core_web_sm is not installed: "
            "python -m spacy download en_core_web_sm"
        ) from exc
    doc = nlp(text)
    return _voice_from_doc(doc)
