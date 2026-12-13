"""Lexicon layer — the auditable ground-truth instrument (DESIGN.md §4).

Loads versioned YAML lexicons and classifies text against them. This
module NEVER calls a model or network: it is the reproducible baseline
that embedding/LLM layers are audited against.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

import yaml


@dataclass(frozen=True)
class ModifierHit:
    term: str
    valence: float
    agency: float
    humanizing: bool
    criminalizing: bool
    neutralizing: bool


class Lexicon:
    """Immutable view over a lexicon YAML file."""

    def __init__(self, raw: dict):
        self.version: int = raw["version"]
        mods = []
        for cls in ("humanizing", "criminalizing", "neutralizing"):
            for entry in raw["person_modifiers"][cls]:
                mods.append(
                    ModifierHit(
                        term=str(entry["term"]).lower(),
                        valence=float(entry.get("valence", 0.0)),
                        agency=float(entry.get("agency", 0.0)),
                        humanizing=cls == "humanizing" or bool(entry.get("humanizing")),
                        criminalizing=cls == "criminalizing" or bool(entry.get("criminalizing")),
                        neutralizing=cls == "neutralizing" or bool(entry.get("neutralizing")),
                    )
                )
        # dedupe: same term in multiple classes merges tags
        by_term: dict[str, ModifierHit] = {}
        for m in mods:
            if m.term in by_term:
                prev = by_term[m.term]
                by_term[m.term] = ModifierHit(
                    term=m.term,
                    valence=(prev.valence + m.valence) / 2,
                    agency=max(prev.agency, m.agency),
                    humanizing=prev.humanizing or m.humanizing,
                    criminalizing=prev.criminalizing or m.criminalizing,
                    neutralizing=prev.neutralizing or m.neutralizing,
                )
            else:
                by_term[m.term] = m
        self._mods = frozenset(by_term.values())
        self._by_len = sorted(by_term.values(), key=lambda m: -len(m.term))
        self.personal_details = frozenset(
            str(t).lower() for t in raw["individuation_markers"]["personal_detail"]
        )
        self.category_labels = frozenset(
            str(t).lower() for t in raw["individuation_markers"]["category_labels"]
        )
        self._agency: dict[str, str] = {}
        for cls, verbs in raw["agency_verbs"].items():
            if cls == "institutional_passive_patterns":
                continue
            for v in verbs:
                self._agency[str(v).lower()] = cls
        self.institutional_passives = tuple(
            str(p).lower() for p in raw["agency_verbs"].get("institutional_passive_patterns", [])
        )

    @property
    def person_modifiers(self) -> frozenset[ModifierHit]:
        return self._mods

    def find_modifiers(self, text: str) -> list[ModifierHit]:
        """All lexicon modifiers appearing in text; longest term wins on overlap."""
        low = text.lower()
        hits, spans = [], []
        for m in self._by_len:
            pattern = re.compile(r"(?<![a-z])" + re.escape(m.term) + r"(?![a-z])")
            for match in pattern.finditer(low):
                start, end = match.span()
                if not any(s < end and start < e for s, e in spans):
                    spans.append((start, end))
                    hits.append(m)
        return hits

    def agency_class(self, phrase: str) -> str | None:
        return self._agency.get(phrase.lower())

    @classmethod
    def load(cls, path: str | Path) -> "Lexicon":
        p = Path(path)
        raw = yaml.safe_load(p.read_text(encoding="utf-8"))
        return cls(raw)
