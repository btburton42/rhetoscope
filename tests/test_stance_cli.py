"""stance CLI: the default demo must exercise BOTH sides of the axis.

A real bug this pins: the default once took `[p[0] for p in pairs][:4]`, i.e.
the first four SYMPATHETIC sentences. That compared sympathetic against
sympathetic, and made the CI sign-check fail with a nonsense comparison.
"""
import json

import pytest

pytest.importorskip("numpy")
pytest.importorskip("sentence_transformers")

from rhetoscope.cli import main  # noqa: E402
from rhetoscope.stance import AXIS_CAVEAT, load_pairs  # noqa: E402


def test_default_demo_includes_both_sides(capsys):
    assert main(["stance", "--json"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert len(rows) == 4
    # rows are emitted as [sym, con, sym, con]
    assert rows[0]["stance"] > rows[1]["stance"], "pair 0 lost its sign"
    assert rows[2]["stance"] > rows[3]["stance"], "pair 1 lost its sign"


def test_caveat_is_machine_readable_on_every_stance_score(capsys):
    assert main(["stance", "--json"]) == 0
    for row in json.loads(capsys.readouterr().out):
        assert row["stance_caveat"] == AXIS_CAVEAT


def test_explicit_texts_are_honoured(capsys):
    pairs = load_pairs()
    assert main(["stance", pairs[3][0], pairs[3][1], "--json"]) == 0
    rows = json.loads(capsys.readouterr().out)
    assert [r["text"] for r in rows] == [pairs[3][0], pairs[3][1]]
