"""Event scoping: cluster headlines into same-story groups, then compare
framings of the same event across outlets.

WHY THIS MODULE EXISTS (measured, then built)
---------------------------------------------
The isolated scan starves: its five floors are a conjunction of rare
conditions and 242/245 live headlines die at person_detail < 2. The one
embedding relation measured to be decisively strong is same-story detection:
AUC 0.9744 separating same-event pairs (mean cos 0.461) from random pairs
(mean cos 0.066), with false-positive rate ~0.001 above cosine 0.5
(research/embedding-relations.md).

So the unit of analysis stops being the single headline and becomes the
EVENT: several outlets covering one story. Framing becomes a within-event
property — a range across sources — instead of a per-headline guess.

Thresholds (measured, same doc):
  edge   0.55  TPR ~0.3 at 0.55 interpolating the measured sweep, FPR <0.001.
               Union-find chaining then connects a story's core.
  ndup   0.80  the near-duplicate band ("same story, rewritten"). Counting
               these separately tells the operator when an "event" is really
               one wire story republished everywhere.
  size   3     minimum headlines;  outlets 2  minimum — no cross-source
               comparison exists below that, and the product IS the
               cross-source comparison.

Per headline the event carries the structural intrinsic reading
(person_detail_words, person_share, agent_hedged, obfuscation_index,
detail_subject, agent_type) plus stance (pilot-axis projection). Stance is
printed WITH its caveat and treated as a condemnatory-language detector
only — measured one-sided in embedding-relations.md: the sympathetic side is
compressed to +/-0.03 and cannot order humanized framings.

Output is verbose by design: the operator reviews each event's members and
per-relation ranges and decides what is post-worthy. This module computes
and reports; it does not editorialize.
"""
from __future__ import annotations

import hashlib
from dataclasses import dataclass, field

import numpy as np

from .ingest import Headline
from .intrinsic import read_headline
from .stance import AXIS_CAVEAT, build_axis, load_model, score as stance_score

EDGE_THRESHOLD = 0.55
NEAR_DUP = 0.80
MIN_EVENT_SIZE = 3
MIN_OUTLETS = 2

NUMERIC_RELATIONS = (
    "person_detail_words",
    "person_share",
    "obfuscation_index",
    "stance",
    "tone",
)
CATEGORICAL_RELATIONS = ("detail_subject", "agent_type", "agent_hedged")


@dataclass(frozen=True)
class ClusterResult:
    """Raw clustering output before event construction."""

    groups: list[list[int]]  # member indices, one list per cluster (unsorted)
    near_dup_pairs: list[tuple[int, int]]  # pairs with cos >= NEAR_DUP


def cluster_headlines(
    embeddings: np.ndarray,
    threshold: float = EDGE_THRESHOLD,
    near_dup: float = NEAR_DUP,
) -> ClusterResult:
    """Union-find over cosine edges >= threshold.

    embeddings must be L2-normalized (rows). Returns clusters plus the list of
    near-duplicate pairs (cos >= near_dup), which the event report uses to
    distinguish 'many outlets, independently framed' from 'one wire story'.
    """
    n = embeddings.shape[0]
    S = embeddings @ embeddings.T
    parent = list(range(n))

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    def union(a: int, b: int) -> None:
        ra, rb = find(a), find(b)
        if ra != rb:
            parent[max(ra, rb)] = min(ra, rb)

    near_dup_pairs: list[tuple[int, int]] = []
    for i in range(n):
        for j in range(i + 1, n):
            if S[i, j] >= threshold:
                union(i, j)
                if S[i, j] >= near_dup:
                    near_dup_pairs.append((i, j))

    by_root: dict[int, list[int]] = {}
    for i in range(n):
        by_root.setdefault(find(i), []).append(i)
    groups = sorted(by_root.values(), key=lambda g: (-len(g), g[0]))
    return ClusterResult(groups=groups, near_dup_pairs=near_dup_pairs)


@dataclass(frozen=True)
class EventMember:
    outlet: str
    title: str
    headline_id: str
    link: str
    structural: dict  # intrinsic reading, as_dict()
    stance: float | None
    tone: float | None
    max_sim: float  # highest cosine to any other member of this event
    max_sim_with: str  # headline_id of that closest member
    near_dup_with: tuple[str, ...]  # headline_ids at cos >= near_dup

    def as_dict(self) -> dict:
        d = {
            "outlet": self.outlet,
            "title": self.title,
            "id": self.headline_id,
            "link": self.link,
            "structural": self.structural,
            "stance": None if self.stance is None else round(self.stance, 4),
            "tone": None if self.tone is None else round(self.tone, 4),
            "max_sim": round(self.max_sim, 4),
            "max_sim_with": self.max_sim_with,
            "near_dup_with": list(self.near_dup_with),
        }
        if self.stance is not None:
            d["stance_caveat"] = AXIS_CAVEAT
        return d


@dataclass(frozen=True)
class Event:
    event_id: str
    members: tuple[EventMember, ...]
    outlets: tuple[str, ...]
    cohesion: float  # mean pairwise cosine within the event
    ndup_density: float  # share of within-event pairs at cos >= near_dup
    weak_link: float  # lowest max_sim among members; how loose the cluster is
    spreads: dict  # relation -> {"lo":v,"hi":v,"lo_src":...,"hi_src":...}
    category_mixes: dict  # relation -> {value: [outlets]}

    @property
    def size(self) -> int:
        return len(self.members)

    def as_dict(self) -> dict:
        return {
            "event_id": self.event_id,
            "size": self.size,
            "outlets": list(self.outlets),
            "cohesion": round(self.cohesion, 4),
            "ndup_density": round(self.ndup_density, 4),
            "weak_link": round(self.weak_link, 4),
            "spreads": self.spreads,
            "category_mixes": self.category_mixes,
            "members": [m.as_dict() for m in self.members],
        }


def _event_id(headline_ids: list[str]) -> str:
    basis = "\n".join(sorted(headline_ids)).encode("utf-8")
    return hashlib.sha1(basis).hexdigest()[:12]


def build_events(
    headlines: list[Headline],
    embeddings: np.ndarray,
    *,
    stances: list[float | None] | None = None,
    tones: list[float | None] | None = None,
    threshold: float = EDGE_THRESHOLD,
    near_dup: float = NEAR_DUP,
    min_size: int = MIN_EVENT_SIZE,
    min_outlets: int = MIN_OUTLETS,
) -> list[Event]:
    """Cluster, then build Events with per-relation cross-outlet ranges.

    embeddings must be L2-normalized and aligned with headlines.
    stances/tones are optional parallel lists; when absent the
    stance/tone relations are reported as None and excluded from spreads.
    """
    cr = cluster_headlines(embeddings, threshold=threshold, near_dup=near_dup)
    S = embeddings @ embeddings.T
    n = len(headlines)

    ndup_map: dict[int, list[int]] = {}
    for i, j in cr.near_dup_pairs:
        ndup_map.setdefault(i, []).append(j)
        ndup_map.setdefault(j, []).append(i)

    events: list[Event] = []
    for group in cr.groups:
        deduped = _dedupe_within_group(headlines, group)
        if len(deduped) < min_size:
            continue
        outlets = {headlines[i].outlet for i in deduped}
        if len(outlets) < min_outlets:
            continue

        members: list[EventMember] = []
        for i in deduped:
            sims = [float(S[i, j]) for j in deduped if j != i]
            best = max(
                ((float(S[i, j]), j) for j in deduped if j != i),
                default=(0.0, i),
            )
            members.append(
                EventMember(
                    outlet=headlines[i].outlet,
                    title=headlines[i].title,
                    headline_id=headlines[i].id,
                    link=headlines[i].link,
                    structural=read_headline(headlines[i].title).as_dict(),
                    stance=None if stances is None else stances[i],
                    tone=None if tones is None else tones[i],
                    max_sim=best[0],
                    max_sim_with=headlines[best[1]].id,
                    near_dup_with=tuple(
                        headlines[j].id
                        for j in sorted(ndup_map.get(i, []))
                        if j in deduped
                    ),
                )
            )
        members.sort(key=lambda m: (m.outlet, m.title))

        # cohesion / ndup density over the retained group
        idx = deduped
        pair_sims = [float(S[a, b]) for k, a in enumerate(idx) for b in idx[k + 1:]]
        cohesion = sum(pair_sims) / len(pair_sims) if pair_sims else 0.0
        ndup_density = (
            sum(1 for s in pair_sims if s >= near_dup) / len(pair_sims)
            if pair_sims
            else 0.0
        )
        weak_link = min(m.max_sim for m in members)

        spreads: dict = {}
        for rel in NUMERIC_RELATIONS:
            if rel == "stance":
                vals = [(m.stance, m) for m in members if m.stance is not None]
            elif rel == "tone":
                vals = [(m.tone, m) for m in members if m.tone is not None]
            else:
                vals = [
                    (float(m.structural.get(rel, 0.0) or 0.0), m) for m in members
                ]
            if not vals:
                continue
            lo_m = min(vals, key=lambda t: t[0])
            hi_m = max(vals, key=lambda t: t[0])
            spreads[rel] = {
                "lo": round(float(lo_m[0]), 4),
                "hi": round(float(hi_m[0]), 4),
                "range": round(float(hi_m[0]) - float(lo_m[0]), 4),
                "lo_src": f"{lo_m[1].outlet}",
                "hi_src": f"{hi_m[1].outlet}",
            }

        category_mixes: dict = {}
        for rel in CATEGORICAL_RELATIONS:
            mix: dict[str, list[str]] = {}
            for m in members:
                v = m.structural.get(rel)
                v = str(v) if v is not None else "None"
                mix.setdefault(v, []).append(m.outlet)
            if len(mix) > 1:  # only interesting when outlets actually differ
                category_mixes[rel] = mix

        events.append(
            Event(
                event_id=_event_id([headlines[i].id for i in deduped]),
                members=tuple(members),
                outlets=tuple(sorted(outlets)),
                cohesion=cohesion,
                ndup_density=ndup_density,
                weak_link=weak_link,
                spreads=spreads,
                category_mixes=category_mixes,
            )
        )
    return events


def _dedupe_within_group(
    headlines: list[Headline], group: list[int]
) -> list[int]:
    """Drop redundant indices while keeping one per distinct headline id.

    dedupe() upstream already removed identical (outlet, title) pairs, but a
    group can still contain the same story twice if two urls of one outlet
    carry variants. Keep first occurrence, preserve order.
    """
    seen: set[str] = set()
    out: list[int] = []
    for i in group:
        if headlines[i].id not in seen:
            seen.add(headlines[i].id)
            out.append(i)
    return out


def report_event(e: Event) -> str:
    """Verbose per-event block for operator review."""
    lines = [
        f"=== EVENT {e.event_id}  "
        f"({e.size} headlines, {len(e.outlets)} outlets: {', '.join(e.outlets)})",
        f"    cohesion {e.cohesion:.3f}   near-dup density {e.ndup_density:.2f}   "
        f"loosest member link {e.weak_link:.3f}",
        "",
    ]
    for m in e.members:
        st = m.structural
        stance = f"{m.stance:+.3f}" if m.stance is not None else "  n/a"
        tone = f"{m.tone:+.2f}" if m.tone is not None else " n/a"
        lines.append(
            f"  [{m.outlet:<15}] {m.title[:80]}"
        )
        lines.append(
            f"      detail={st.get('person_detail_words', 0)} "
            f"share={st.get('person_share', 0):.2f} "
            f"subj={st.get('detail_subject', 'unclear')} "
            f"agent={st.get('agent_type', 'none')} "
            f"hedged={st.get('agent_hedged', False)} "
            f"obf={st.get('obfuscation_index', 0)}"
        )
        lines.append(
            f"      stance={stance} tone={tone} "
            f"max_sim={m.max_sim:.3f}"
            + (f" (near-dup with {len(m.near_dup_with)})" if m.near_dup_with else "")
        )
    lines.append("  -- ranges across outlets --")
    if not e.spreads and not e.category_mixes:
        lines.append("     (no per-relation variance)")
    for rel, s in e.spreads.items():
        lines.append(
            f"     {rel:<22} {s['lo']:+.3f} .. {s['hi']:+.3f}  "
            f"(range {s['range']:+.3f}; low: {s['lo_src']}, high: {s['hi_src']})"
        )
    for rel, mix in e.category_mixes.items():
        parts = ", ".join(f"{v}[{','.join(o)}]" for v, o in mix.items())
        lines.append(f"     {rel:<22} {parts}")
    if any(m.stance is not None for m in e.members):
        lines.append(f"     stance caveat: {AXIS_CAVEAT}")
    return "\n".join(lines)


def run_events(
    headlines: list[Headline],
    *,
    threshold: float = EDGE_THRESHOLD,
    near_dup: float = NEAR_DUP,
    min_size: int = MIN_EVENT_SIZE,
    min_outlets: int = MIN_OUTLETS,
    model=None,
) -> list[Event]:
    """End-to-end: encode, score, cluster, build. Uses the 'embed' extra.

    Encodes twice by design (once for clustering, once via stance.score for
    tone+stance) to keep stance.py the single blessed path for numbers that
    carry AXIS_CAVEAT. Cost is ~1s extra for a feed-sized corpus.
    """
    if model is None:
        model = load_model()
    E = model.encode(
        [h.title for h in headlines],
        normalize_embeddings=True,
        show_progress_bar=False,
        batch_size=64,
    )
    stance_scores = stance_score([h.title for h in headlines], model=model)
    stances = [s.stance for s in stance_scores]
    tones = [s.tone for s in stance_scores]
    return build_events(
        headlines,
        E,
        stances=stances,
        tones=tones,
        threshold=threshold,
        near_dup=near_dup,
        min_size=min_size,
        min_outlets=min_outlets,
    )
