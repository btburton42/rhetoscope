"""CLI: run fixture delta reports, score single headlines, gate checks."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .fixtures import load_fixtures
from .lexicon import Lexicon
from .metrics import compare, score_headline

REPO_ROOT = Path(__file__).resolve().parents[2]


def _repo_file(rel: str, must_exist: bool = True) -> Path:
    """Locate data files relative to repo root (editable install) or cwd.

    With must_exist=False, an absent path is returned under whichever base
    directory exists — used for output/state files like the baseline store.
    """
    for base in (Path.cwd(), REPO_ROOT):
        p = base / rel
        if p.exists():
            return p
    if not must_exist:
        return REPO_ROOT / rel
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


def _store():
    from .baseline import BaselineStore

    return BaselineStore(_repo_file("data/ap_baseline.jsonl", must_exist=False))


def cmd_baseline(args: argparse.Namespace) -> int:
    from .ingest import IngestError, dedupe, fetch_feed, load_outlets
    from .lexicon import Lexicon

    store = _store()
    lex = Lexicon.load(_repo_file("lexicons/core.yaml"))

    if args.action == "record":
        _, baseline = load_outlets(_repo_file("config/feeds.yaml"))
        fresh: list = []
        for url in baseline.urls:
            try:
                hs = fetch_feed(url, outlet=baseline.outlet)
                print(f"  fetched {len(hs):3d}  {baseline.outlet}  {url[:64]}", file=sys.stderr)
                fresh.extend(hs)
            except IngestError as exc:
                print(f"  FAILED        {baseline.outlet}  {url[:64]}: {str(exc)[:70]}",
                      file=sys.stderr)
        added = store.append(dedupe(fresh))
        pruned = store.prune(args.retain_days)
        print(f"  +{added} new samples; {pruned} kept after {args.retain_days}d retention",
              file=sys.stderr)

    for metric in args.metrics.split(","):
        bl = store.baseline(metric.strip(), lex)
        z_at_2 = bl.z(bl.mean + 2 * bl.stdev) if bl.stdev else None
        print(f"{bl.metric:24} n={bl.n:4d}  mean={bl.mean:8.3f}  stdev={bl.stdev:8.3f}"
              + (f"  (mean+2sd → z={z_at_2:.2f})" if z_at_2 is not None else ""))
    gate_ready = "READY" if store.sample_count() >= 30 else "NOT READY (<30 samples)"
    print(f"\nsamples={store.sample_count()}  gate_floor=30  status={gate_ready}")
    return 0


def cmd_scan(args: argparse.Namespace) -> int:
    from .ingest import IngestError, dedupe, fetch_feed, load_outlets

    outlets, baseline = load_outlets(_repo_file("config/feeds.yaml"))
    headlines = []
    for name, of in list(outlets.items()) + [(baseline.outlet, baseline)]:
        for url in of.urls:
            try:
                hs = fetch_feed(url, outlet=name)
                print(f"  fetched {len(hs):3d}  {name}  {url[:64]}", file=sys.stderr)
                headlines.extend(hs)
            except IngestError as exc:
                print(f"  FAILED        {name}  {url[:64]}: {str(exc)[:70]}", file=sys.stderr)
    headlines = dedupe(headlines)
    print(f"  {len(headlines)} unique headlines across {len(outlets)} outlets + baseline",
          file=sys.stderr)

    if args.mode == "paired":
        return _scan_paired(args, headlines)
    return _scan_isolated(args, headlines)


def _scan_isolated(args: argparse.Namespace, headlines: list) -> int:
    """Default mode: each headline read alone, no corpus, no comparison."""
    from .isolated import scan_isolated

    obs = scan_isolated(headlines)
    print(f"  {len(obs)} notable reading(s) — each judged in isolation\n", file=sys.stderr)
    if not obs:
        from .isolated import gate_funnel

        kills, passed = gate_funnel(headlines)
        print(f"  nothing passed all five floors. corpus={len(headlines)}; "
              f"first gate to reject:", file=sys.stderr)
        for gate, n in sorted(kills.items(), key=lambda kv: -kv[1]):
            print(f"    {n:5d}  {gate}", file=sys.stderr)
        print(f"    {passed:5d}  passed every gate", file=sys.stderr)
    if args.json:
        import json

        print(json.dumps([o.__dict__ | {"reading": o.reading.as_dict()} for o in obs],
                         indent=2, default=str))
        return 0
    for i, o in enumerate(obs, 1):
        print(f"--- observation {i}  (notability {o.notability:.2f}, outlet {o.outlet})")
        for r in o.reasons:
            print(f"    · {r}")
        print()
        print(o.post)
        print()
    return 0


def _scan_paired(args: argparse.Namespace, headlines: list) -> int:
    """Legacy comparison mode, kept for research only. Not the design."""
    from .scan import run_scan

    drafts = run_scan(
        headlines,
        baseline_samples=args.baseline_samples,
        judge_lexicon_disagreement=args.judge_disagreement,
        min_overlap=args.min_overlap,
        baseline_store=(
            _store() if args.use_baseline_store else None
        ),
        pairing_strategy=args.pairing,
    )
    print(f"  {len(drafts)} eligible draft(s)\n", file=sys.stderr)
    if args.json:
        import json

        print(json.dumps([d.__dict__ for d in drafts], indent=2, default=str))
        return 0
    for i, d in enumerate(drafts, 1):
        print(f"--- draft {i}  (strength {d.strength:.1f}, overlap {d.overlap:.2f})")
        print(f"    gate: {d.reason}")
        print()
        print(d.post)
        print()
    return 0


def cmd_stance(args: argparse.Namespace) -> int:
    """Both channels: VADER tone, and stance from the labelled axis.

    Deliberately prints the caveat alongside every stance number, so a reading
    of this output cannot mistake a pilot axis for a validated measurement.
    """
    from .stance import AXIS_CAVEAT, load_model, load_pairs, score

    if args.text:
        texts = list(args.text)
    else:
        # Default demo must show BOTH sides. Taking the first N pairs' first
        # element would compare sympathetic against sympathetic — a real bug
        # that made the CI sign-check fail falsely.
        pairs = load_pairs()
        texts = [pairs[0][0], pairs[0][1], pairs[1][0], pairs[1][1]]
    try:
        model = load_model(args.model) if args.model else load_model()
    except ImportError:
        print("error: the 'embed' extra is not installed. Run: "
              "uv pip install -e '.[embed]'", file=sys.stderr)
        return 2

    results = score(texts, model=model)
    if args.json:
        import json

        print(json.dumps([r.as_dict() for r in results], indent=2))
        return 0

    print(f"{'tone':>7} {'stance':>8}  headline")
    for r in results:
        tone = f"{r.tone:+.3f}" if r.tone is not None else "   n/a"
        print(f"{tone:>7} {r.stance:+.3f}  {r.text[:64]}")
    print(f"\nstance caveat: {AXIS_CAVEAT}")
    return 0


def cmd_events(args: argparse.Namespace) -> int:
    """Event-scoped pipeline: cluster same-story headlines and compare framings.

    Verbose is the point. Each event block shows every member headline with
    its structural reading, then per-relation ranges across outlets. The
    operator (human) reviews these and decides what becomes a post.
    """
    from .ingest import IngestError, dedupe, fetch_feed, load_outlets

    from .events import run_events
    from .events import report_event
    from .stance import AXIS_CAVEAT

    outlets, baseline = load_outlets(_repo_file("config/feeds.yaml"))
    headlines = []
    for name, of in list(outlets.items()) + [(baseline.outlet, baseline)]:
        for url in of.urls:
            try:
                hs = fetch_feed(url, outlet=name)
                print(f"  fetched {len(hs):3d}  {name}  {url[:64]}", file=sys.stderr)
                headlines.extend(hs)
            except IngestError as exc:
                print(f"  FAILED        {name}  {url[:64]}: {str(exc)[:70]}",
                      file=sys.stderr)
    headlines = dedupe(headlines)
    print(f"  {len(headlines)} unique headlines across {len(outlets)} outlets + baseline",
          file=sys.stderr)

    events = run_events(
        headlines,
        threshold=args.threshold,
        near_dup=args.near_dup,
        min_size=args.min_size,
        min_outlets=args.min_outlets,
    )
    print(f"\n  {len(events)} event group(s) at edge>={args.threshold}, "
          f"size>={args.min_size}, outlets>={args.min_outlets}\n", file=sys.stderr)

    if args.json:
        import json

        print(json.dumps([e.as_dict() for e in events], indent=2, default=str))
        return 0
    for i, e in enumerate(events, 1):
        print(report_event(e))
        print()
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

    sn = sub.add_parser("scan", help="read headlines and surface notable readings")
    sn.add_argument("--mode", choices=["isolated", "paired"], default="isolated",
                    help="isolated (default): each headline read alone. "
                         "paired: legacy cross-outlet comparison, research only")
    sn.add_argument("--baseline-samples", type=int, default=0,
                    help="paired mode only: AP baseline sample count")
    sn.add_argument("--judge-disagreement", type=float, default=0.0)
    sn.add_argument("--min-overlap", type=float, default=0.34)
    sn.add_argument("--use-baseline-store", action="store_true",
                    help="take baseline count from data/ap_baseline.jsonl")
    sn.add_argument("--pairing", choices=["entities", "tokens"], default="entities")
    sn.add_argument("--json", action="store_true")

    bl = sub.add_parser("baseline", help="record / inspect the AP baseline store")
    bl.add_argument("action", choices=["record", "show"], default="show", nargs="?")
    bl.add_argument("--retain-days", type=int, default=90)
    bl.add_argument("--metrics", default="humanization_count,agency_score,valence_mean")

    stp = sub.add_parser(
        "stance", help="score text on both channels: VADER tone and stance axis"
    )
    stp.add_argument("text", nargs="*", help="headline(s); omit to score fixtures")
    stp.add_argument("--json", action="store_true")
    stp.add_argument("--model", default=None, help="override sentence-transformer")

    ev = sub.add_parser(
        "events",
        help="cluster same-story headlines and compare framings across outlets",
    )
    ev.add_argument("--threshold", type=float, default=0.55,
                    help="cosine edge threshold for same-story clustering")
    ev.add_argument("--near-dup", type=float, default=0.80,
                    help="cosine band counted as near-duplicate syndication")
    ev.add_argument("--min-size", type=int, default=3,
                    help="minimum headlines per event")
    ev.add_argument("--min-outlets", type=int, default=2,
                    help="minimum distinct outlets per event")
    ev.add_argument("--json", action="store_true")

    args = p.parse_args(argv)
    return {
        "fixtures": cmd_fixtures,
        "score": cmd_score,
        "compare": cmd_compare,
        "scan": cmd_scan,
        "baseline": cmd_baseline,
        "stance": cmd_stance,
        "events": cmd_events,
    }[args.cmd](args)


if __name__ == "__main__":
    raise SystemExit(main())
