"""Fixture engine: parameterized fixtures + delta reports (DESIGN.md §8)."""
import pytest

from rhetoscope.fixtures import Fixture, FixtureError, load_fixtures
from rhetoscope.lexicon import Lexicon
from rhetoscope.metrics import compare

FIXTURES = "fixtures/fixtures.yaml"
CORE = "lexicons/core.yaml"


@pytest.fixture
def loaded():
    return load_fixtures(FIXTURES, CORE)


def test_loads_both_seed_fixtures(loaded):
    ids = [f.id for f in loaded]
    assert ids == ["ice-self-investigation", "mosque-shooting-wrestler"]


def test_loaded_fixture_binds_lexicon(loaded):
    f = loaded[0]
    assert isinstance(f, Fixture)
    assert f.control.startswith("ICE claims")
    assert f.lexicon.version == 1


def test_slot_values_appear_verbatim_in_control(loaded):
    """Substitution integrity: every first slot value is in the control."""
    for f in loaded:
        for slot_name, values in f.slots.items():
            assert values[0] in f.control, f"{f.id}.{slot_name}: baseline value absent from control"


def test_variants_substitute_exactly_one_slot(loaded):
    f = [x for x in loaded if x.id == "mosque-shooting-wrestler"][0]
    variants = f.variants()
    assert len(variants) > 10
    for v in variants:
        assert v.text != f.control
        # substituting one slot value must actually change the string
        assert v.slot in f.slots
        assert v.value in v.text or v.value == "REMOVED"


def test_bad_fixture_missing_baseline_errors():
    bad_spec = {
        "id": "x",
        "control": "One two three",
        "event_type": "t",
        "slots": {"a": ["NOT-PRESENT", "other"]},
    }
    with pytest.raises(FixtureError):
        Fixture(
            id=bad_spec["id"],
            control=bad_spec["control"],
            event_type=bad_spec["event_type"],
            subject="",
            slots=bad_spec["slots"],
        )


def test_report_includes_control_and_delta_table(loaded):
    f = loaded[1]
    report = f.report()
    assert f.control in report
    assert "humanization_delta" in report
    assert "agency" in report.lower()
    # every variant appears verbatim in the report
    for v in f.variants()[:5]:
        assert v.text in report


def test_control_vs_neutral_variant_shrinks_humanization(loaded):
    """Wrestler fixture: neutral direction lowers humanization score."""
    f = [x for x in loaded if x.id == "mosque-shooting-wrestler"][0]
    control_score = f.control_score()
    neutral = [v for v in f.variants() if v.slot == "humanizing_modifier" and "resident" in v.value]
    assert neutral, "no neutral-direction variant produced"
    d = compare(control_score, neutral[0].score)
    assert d.humanization_delta > 0  # control humanizes more than neutral variant


def test_controversial_variant_intensifies_asymmetry(loaded):
    """Wrestler fixture: 'suspected white supremacist' flips valence negative."""
    f = [x for x in loaded if x.id == "mosque-shooting-wrestler"][0]
    control_score = f.control_score()
    sharp = [v for v in f.variants() if "supremacist" in v.text]
    assert sharp
    d = compare(control_score, sharp[0].score)
    assert d.valence_delta > 0  # control reads more sympathetic than the sharp variant
