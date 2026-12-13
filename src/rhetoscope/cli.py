"""CLI: run fixture delta reports, score single headlines, gate checks."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .fixtures import load_fixtures
from .lexicon import Lexicon
from .metrics import compare, score_headline

REPO_ROOT = Path(__file__).resolve().parents[2]


def _repo_file(rel: str) -> Path:
    """Locate data files relative to repo root (editable install) or cwd."""
    for base in (Path.cwd(), REPO_ROOT):
        p = base / rel
        if p.exists():
            return p
    sys.exit(f"error: cannot find {rel} (looked in {Path.cwd()} and {REPO_ROOT})")


def cmd_fixtures(args: argparse.Namespace) -> int:
    fixtures = load_fixtures(_repo_file("fixtures/fixtures.yaml"), _repo_file("lexicons/core.yaml"))
    if args.only:
        fixtures = [f for f in fixtures if f.id == args.only]
        if not fixtures:
            sys.exit(f"error: no fixture with id {args.only!r}")
    for f in fixtures:
        print(f.report())
        print()
    return 0


def cmd_score(args: argparse.Namespace) -> int:
    lex = Lexicon.load(_repo_file("lexicons/core.yaml"))
    s = score_headline(args.text, lex)
    print(f"agency:       {s.agency_class} ({s.agency_score})  hits={list(s.agency_hits)}")
    print(f"humanization: {s.humanization_count}  terms={list(s.humanization_terms)}  density={s.humanization_density}")
    print(f"valence:      {s.valence_mean}  terms={list(s.valence_terms)}")
    if s.passive_patterns:
        print(f"institutional passives: {list(s.passive_patterns)}")
    return 0


def cmd_compare(args: argparse.Namespace) -> int:
    lex = Lexicon.load(_repo_file("lexicons/core.yaml"))
    a, b = score_headline(args.a, lex), score_headline(args.b, lex)
    d = compare(a, b)
    print(f"A: {args.a}")
    print(f"B: {args.b}")
    print(f"humanization: A={a.humanization_count} B={b.humanization_count} "
          f"delta={d.humanization_delta:+.1f} ratio={d.humanization_ratio and round(d.humanization_ratio, 2)}")
    print(f"agency gap:   {d.agency_gap if d.agency_gap is not None else 'n/a (one side unscoreable)'}")
    print(f"valence delta A−B: {d.valence_delta:+.2f}")
    return 0


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(prog="rhetoscope", description=__doc__)
    sub = p.add_subparsers(dest="cmd", required=True)

    fx = sub.add_parser("fixtures", help="print parameterized fixture delta reports")
    fx.add_argument("--only", help="fixture id")

    sc = sub.add_parser("score", help="score a single headline")
    sc.add_argument("text")

    cm = sub.add_parser("compare", help="score two headlines and print deltas")
    cm.add_argument("--a", required=True)
    cm.add_argument("--b", required=True)

    args = p.parse_args(argv)
    return {"fixtures": cmd_fixtures, "score": cmd_score, "compare": cmd_compare}[args.cmd](args)


if __name__ == "__main__":
    raise SystemExit(main())
