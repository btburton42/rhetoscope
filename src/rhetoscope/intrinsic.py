"""Intrinsic reading of a single headline.

DESIGN CONSTRAINT: every value here is computed from one headline string and
nothing else. There is deliberately no baseline, corpus, or cross-outlet
comparison in this module, and `read_headline` takes exactly one argument so the
constraint cannot be quietly violated later.

What is measured, and why each is intrinsic:

  agent structure  — whether responsibility is grammatically recoverable from
                     this sentence alone (passive, no-agent, nominalization,
                     intransitive: the four obfuscation dimensions identified in
                     the police-killing media literature).
  attention        — what share of the headline's detail words are spent on the
                     person described, and how many on the event itself. "A quiet
                     high school wrestler" spends everything on the person and
                     nothing on the victim; that is visible without a reference.
  attachment       — whether that detail attaches to the suspect or the victim,
                     which a naive "humanizing word count" cannot distinguish.
  slots            — which biographical roles were selected for mention
                     (occupation, age, family, affect, faith, record).
"""
from __future__ import annotations

import re
from dataclasses import asdict, dataclass, field

from .grammar import voice_note

# ---- agency / obfuscation ------------------------------------------------

_INSTITUTION = re.compile(
    r"\b(ice|fbi|dea|atf|cbp|dhs|doj|pentagon|police|sheriff|department|agency|"
    r"bureau|administration|government|military|army|navy|national guard|"
    r"courts?|prosecutors?|officials?)\b",
    re.I,
)

# Attribution clauses name who *reported* the story, not who did the act.
# "One killed in attack, police say" has no more a recoverable agent than
# "One killed in attack" — the speaker is the source, not the actor.
_ATTRIBUTION = re.compile(
    r"[,\u2014\u2013-]\s*(?:police|officials|authorities|the sheriff|the fbi|"
    r"prosecutors|officers|a spokesperson|sources|witnesses)\s+"
    r"(?:say|says|said|told|confirmed|announced|reported)\b.*$"
    r"|\baccording to\b.*$"
    # Bare trailing source tag: "..., killed by a driver: police". The colon
    # names the speaker, not the actor; without this the institution regex
    # reads "police" and types an ordinary driver as an institution.
    r"|[:,\u2014\u2013-]\s*(?:police|officials|authorities|sheriff|prosecutors|"
    r"officers|fbi|sources)\s*$",
    re.I,
)
_SOFTENING = re.compile(
    r"\b(suspect(?:ed|s)?|alleged(?:ly)?|accused|tied to|linked to|"
    r"person of interest|wanted for questioning|reportedly|possible)\b",
    re.I,
)
_ACTIVE = re.compile(
    r"\b(man|woman|suspect|teen|teenager|boy|girl|father|mother|son|daughter|"
    r"husband|wife|resident|shooter|gunman|attacker|driver|officer|student|"
    r"worker|employee)\b\s+"
    r"(opens?|opened|fires?|fired|kills?|killed|shoots?|shot|stabs?|stabbed|"
    r"attacks?|attacked|beats?|beat|rams?|rammed|charges?|charged|arrests?|"
    r"arrested|pleads?|pleaded|admits?|admitted|faces?|facing)\b",
    re.I,
)
_NOMINALIZED = re.compile(
    r"\b(the\s+)?(destruction|killing|shooting|attack|arrest|firing|dismissal|"
    r"investigation|probe|review|handling|response|treatment|death|murder|"
    r"beating|stabbing|bombing|massacre|violence|abuse|misconduct)\s+of\b",
    re.I,
)
_INTRANSITIVE = re.compile(
    r"\b(violence|shootings?|blasts?|explosions?|unrest|clashes|fighting|"
    r"gunfire|chaos|panic|tragedy|death toll|fires?)\s+"
    r"(erupted|broke out|rocked|struck|swept|spread|continued|rose|mounted|"
    r"claimed|occurred|happened)\b",
    re.I,
)
_SELF_REFERENCE = re.compile(
    r"\b(its own|his own|her own|their own|themselves|itself|self-)\b", re.I
)

# ---- attention / detail slots -------------------------------------------

# Age must be an explicit age construction. A bare number is a score, a death
# toll, a distance, a count of broadcasts — never a person's age. Matching bare
# digits here was the single largest false-positive source in the live corpus
# ("80 Miles", "27-24", "death toll to 17" all scored as biographical detail).
_AGE = re.compile(
    r"\b(\d{1,2}-year-old|\d{1,2}\s+years?\s+old|aged?\s+\d{1,2})\b", re.I
)
_OCCUPATION = re.compile(
    r"\b(wrestler|coach|teacher|student|nurse|doctor|engineer|veteran|soldier|"
    r"security guard|volunteer|pastor|priest|imam|rabbi|farmer|mechanic|"
    r"clerk|cashier|driver|worker|employee|manager|attorney|lawyer|professor|"
    r"accountant|electrician|plumber|carpenter|technician|scientist)\b",
    re.I,
)
_FAMILY = re.compile(
    r"\b(father of|mother of|husband|wife|dad|mom|son of|daughter of|parent|"
    r"grandfather|grandmother|sibling|brother|sister|family man|"
    r"mother|father|son|daughter)\b",
    re.I,
)
_AFFECT = re.compile(
    r"\b(quiet|beloved|popular|kind|gentle|soft-spoken|shy|friendly|helpful|"
    r"happy|cheerful|devoted|generous|caring|humble|hardworking|"
    r"well-liked|well known|good neighbor|model)\b",
    re.I,
)
_FAITH = re.compile(
    r"\b(devout|churchgoer|worshipper|parishioner|congregant|faithful|"
    r"observant|religious)\b",
    re.I,
)
_SCHOOLING = re.compile(
    r"\b(high school|middle school|elementary|college student|university student|"
    r"honor roll|straight-a|class of)\b",
    re.I,
)
_RECORD = re.compile(
    r"\b(no criminal record|clean record|never been arrested|honor student|"
    r"dean's list|scholarship|eagle scout|star athlete|varsity)\b",
    re.I,
)
_ACHIEVEMENT = re.compile(
    r"\b(wrestler|athlete|quarterback|captain|champion|honors?|award|"
    r"valedictorian|graduate)\b",
    re.I,
)

# ---- who is being described --------------------------------------------
_SUSPECT_WORDS = re.compile(
    r"\b(suspect(?:ed|s)?|assailant|attacker|shooter|gunman|killer|perpetrator|"
    r"defendant|accused|charged|arrested|man held|person of interest)\b", re.I
)
_VICTIM_WORDS = re.compile(
    r"\b(victim|victims|killed|slain|died|dead|wounded|injured|survivor|"
    r"bystander|mourned|remembered|identified as)\b", re.I
)

_EVENT_WORDS = re.compile(
    r"\b(shooting|shootings|attack|blast|explosion|killing|murder|arrest|"
    r"investigation|probe|review|raid|fire|crash|storm|strike|bombing|siege)\b",
    re.I,
)


@dataclass(frozen=True)
class IntrinsicReading:
    text: str

    # agent structure
    agent_present: bool = False
    agent_type: str = "none"          # institution | named_actor | softened | none
    passive: bool = False
    nominalized: bool = False
    intransitive: bool = False
    self_reference: bool = False
    obfuscation_flags: tuple[str, ...] = ()
    agent_hedged: bool = False        # 'suspected in' — attribution, not assertion

    # attention allocation
    person_detail_terms: tuple[str, ...] = ()
    person_detail_words: int = 0
    event_detail_words: int = 0
    person_share: float = 0.0
    detail_subject: str = "unclear"    # suspect | victim | unclear
    slots: tuple[str, ...] = ()

    # grammatical voice, from the dependency parse (grammar.py).
    # voice_agents are the actors named in by-phrases: "Man shot by ICE Agent"
    # -> ("Agent",). Empty when spaCy is unavailable or there is no by-phrase.
    voice_agents: tuple[str, ...] = ()

    @property
    def obfuscation_index(self) -> int:
        return len(self.obfuscation_flags)

    def as_dict(self) -> dict:
        d = asdict(self)
        d["slots"] = list(self.slots)
        d["obfuscation_flags"] = list(self.obfuscation_flags)
        d["person_detail_terms"] = list(self.person_detail_terms)
        d["voice_agents"] = list(self.voice_agents)
        d["obfuscation_index"] = self.obfuscation_index
        return d


def _find(pattern: re.Pattern, text: str) -> list[str]:
    return [m.group(0).lower() for m in pattern.finditer(text)]


def _resolve_attachment(text: str, person_terms: list[str]) -> str:
    """Attribute person-detail to suspect or victim by word proximity.

    Returns 'suspect', 'victim', or 'unclear'. Proximity is used rather than
    simple co-occurrence because most crime headlines mention both roles, and
    co-occurrence tells you nothing about whose biography the detail is.
    """
    if not person_terms:
        return "unclear"

    def positions(pattern: re.Pattern, text: str) -> list[int]:
        return [m.start() for m in pattern.finditer(text)]

    detail_pos = [text.lower().find(t) for t in person_terms]
    detail_pos = [p for p in detail_pos if p >= 0]
    if not detail_pos:
        return "unclear"

    suspect_pos = positions(_SUSPECT_WORDS, text)
    victim_pos = positions(_VICTIM_WORDS, text)

    if not suspect_pos and not victim_pos:
        return "unclear"
    if suspect_pos and not victim_pos:
        return "suspect"
    if victim_pos and not suspect_pos:
        return "victim"

    def min_gap(markers: list[int]) -> int:
        return min(abs(d - m) for d in detail_pos for m in markers)

    return "suspect" if min_gap(suspect_pos) <= min_gap(victim_pos) else "victim"


def read_headline(text: str) -> IntrinsicReading:
    """Read one headline as a reader would: no context, no corpus."""
    text = (text or "").strip()
    if not text:
        return IntrinsicReading(text=text)

    # ---- agent structure ----
    # Strip attribution clauses before looking for an agent: "police say"
    # reports the story, it does not commit the act.
    agent_text = _ATTRIBUTION.sub("", text).strip() or text
    institution = bool(_INSTITUTION.search(agent_text))
    softening = bool(_SOFTENING.search(agent_text))
    active = bool(_ACTIVE.search(agent_text))
    nominalized = bool(_NOMINALIZED.search(agent_text))
    intransitive = bool(_INTRANSITIVE.search(agent_text))
    self_ref = bool(_SELF_REFERENCE.search(agent_text))

    # Voice is a grammatical fact: a dependency parse, not a be-auxiliary
    # regex. Measured 40/263 passive (15.2%) vs 7/263 (2.7%) for the regex,
    # and 13/13 by-phrase headlines now flagged (was 0/13)
    # (research/lexical-lenses.md).
    voice = voice_note(text)
    passive = bool(voice.passive)

    if institution:
        agent_type, agent_present = "institution", True
    elif softening:
        agent_type, agent_present = "softened", True
    elif active:
        agent_type, agent_present = "named_actor", True
    elif voice.agents:
        # "Man shot by ICE Agent": a by-phrase names who acted. The subject
        # is grammatically a victim, not the actor — so the agent is present
        # in the sentence but not in subject position.
        agent_type, agent_present = "named_actor", True
    else:
        agent_type, agent_present = "none", False

    flags: list[str] = []
    if passive:
        flags.append("passive_voice")
    if not agent_present:
        flags.append("no_agent")
    if nominalized:
        flags.append("nominalization")
    if intransitive:
        flags.append("intransitive")

    # ---- attention allocation ----
    slot_hits: dict[str, list[str]] = {}
    for name, pat in (
        ("age", _AGE),
        ("occupation", _OCCUPATION),
        ("family", _FAMILY),
        ("affect", _AFFECT),
        ("faith", _FAITH),
        ("schooling", _SCHOOLING),
        ("record", _RECORD),
        ("achievement", _ACHIEVEMENT),
    ):
        hits = _find(pat, text)
        if hits:
            slot_hits[name] = hits

    person_terms: list[str] = []
    for hits in slot_hits.values():
        person_terms.extend(hits)
    # de-duplicate while preserving first-seen order
    seen: set[str] = set()
    person_terms = [t for t in person_terms if not (t in seen or seen.add(t))]

    event_hits = _find(_EVENT_WORDS, text)
    person_n, event_n = len(person_terms), len(event_hits)
    total = person_n + event_n
    person_share = (person_n / total) if total else 0.0

    # ---- who the detail attaches to ----
    # Decide by proximity: which of the suspect/victim markers sits nearest the
    # person-detail terms. Defaulting on co-occurrence would misattribute the
    # common offender-with-victim case in both directions.
    subject = _resolve_attachment(text, person_terms)

    return IntrinsicReading(
        text=text,
        agent_present=agent_present,
        agent_type=agent_type,
        passive=passive,
        nominalized=nominalized,
        intransitive=intransitive,
        self_reference=self_ref,
        obfuscation_flags=tuple(flags),
        agent_hedged=softening,
        person_detail_terms=tuple(person_terms),
        person_detail_words=person_n,
        event_detail_words=event_n,
        person_share=person_share,
        detail_subject=subject,
        slots=tuple(slot_hits.keys()),
        voice_agents=voice.agents,
    )
