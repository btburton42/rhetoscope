"""Tests for event scoping: clustering, event construction, ranges, verbose
report. Embedding-dependent tests importorskip like the other ML tests."""
import pytest

np = pytest.importorskip("numpy")

from rhetoscope.events import (
    EDGE_THRESHOLD,
    MIN_EVENT_SIZE,
    NEAR_DUP,
    build_events,
    cluster_headlines,
    report_event,
)
from rhetoscope.ingest import Headline


def _norm(vectors):
    v = np.asarray(vectors, dtype=float)
    return v / np.linalg.norm(v, axis=1, keepdims=True)


def test_cluster_orthogonal_singleton_groups():
    E = _norm([[1, 0, 0], [0, 1, 0], [0, 0, 1]])
    cr = cluster_headlines(E, threshold=0.55, near_dup=0.80)
    assert len(cr.groups) == 3
    assert all(len(g) == 1 for g in cr.groups)
    assert cr.near_dup_pairs == []


def test_cluster_merged_and_near_dup_tracked():
    # a,b near-dup; c related to both but below near-dup band
    E = _norm([
        [1.0, 0.0, 0.0],
        [0.99, 0.02, 0.0],
        [0.75, 0.40, 0.2],
        [0.0, 0.0, 1.0],
    ])
    cr = cluster_headlines(E, threshold=0.55, near_dup=0.80)
    assert {frozenset(g) for g in cr.groups if len(g) > 1} == {
        frozenset({0, 1, 2})
    }
    assert frozenset(cr.near_dup_pairs[0]) == {0, 1}


def test_transitive_merge_via_intermediates():
    """Chain-merge: 0-1 and 1-2 clear the edge, 0-2 does not. One cluster.

    Measured motivation (embedding-relations.md): below cosine 0.55 the
    false-positive rate grows; the operator sees ndup_density and weak_link
    so a chain-merged super-cluster is legible rather than silent.
    """
    # v0=(1,0,0); v1 at 55deg from v0; v2 at 55deg from v1, folded away so
    # v0-v2 sits well below the edge. cos(v0,v1)=cos(v1,v2)~0.574,
    # cos(v0,v2)~0.33.
    a = np.radians(55.0)
    v0 = np.array([1.0, 0.0, 0.0])
    v1 = np.array([np.cos(a), np.sin(a), 0.0])
    v2 = np.array([np.cos(a) ** 2, np.cos(a) * np.sin(a), np.sin(a)])
    E = _norm(np.stack([v0, v1, v2]))
    cr = cluster_headlines(E, threshold=0.55, near_dup=0.80)
    joined = [g for g in cr.groups if len(g) > 1]
    assert len(joined) == 1
    assert set(joined[0]) == {0, 1, 2}
    assert cr.near_dup_pairs == []


def test_build_events_min_size_floors():
    hs = [
        Headline(title="Pair A v1", outlet="AP"),
        Headline(title="Pair A v2", outlet="CNN"),
        # third member below min size when min_size=3 excludes the pair
        Headline(title="Unrelated", outlet="NYT"),
    ]
    E = _norm([
        [1, 0, 0],
        [0.98, 0.1, 0],
        [0, 0, 1],
    ])
    # pair of 2 with min_size=3 -> no events; min_size=2 -> one event
    assert build_events(hs, E, stances=None, tones=None, min_size=3) == []
    evs = build_events(hs, E, stances=None, tones=None, min_size=2)
    assert len(evs) == 1
    assert evs[-1].size == 2


def test_build_events_min_outlets_floor():
    hs = [
        Headline(title="Story X v1", outlet="AP"),
        Headline(title="Story X v2", outlet="AP"),
        Headline(title="Story X v3", outlet="AP"),
    ]
    E = _norm([[1, 0], [0.98, 0.1], [0.97, 0.05]])
    assert build_events(hs, E, stances=None, tones=None) == []
    evs = build_events(hs, E, stances=None, tones=None, min_outlets=1)
    assert len(evs) == 1


def test_spreads_computed_from_structural_readings():
    """Ranges must be computed from the same intrinsic reading the isolated
    scanner uses — no second, divergent definition of humanization."""
    hs = [
        Headline(title="Man suspected in mosque shooting was a quiet high school wrestler",
                 outlet="AP"),
        Headline(title="Officer charged in fatal shooting of mosque custodian",
                 outlet="CNN"),
        Headline(title="Mosque shooting suspect faced prior weapons charges",
                 outlet="Fox News"),
    ]
    E = _norm([[1, 0, 0], [0.8, 0.5, 0.1], [0.75, 0.55, 0.05]])
    evs = build_events(hs, E, stances=None, tones=None, min_size=3)
    assert len(evs) == 1
    e = evs[0]
    assert "person_detail_words" in e.spreads
    # AP headline carries 3 person-detail words; the charged officer one 0
    assert e.spreads["person_detail_words"]["hi"] == 3.0
    assert e.spreads["person_detail_words"]["lo"] == 0.0
    assert e.spreads["person_detail_words"]["hi_src"] == "AP"
    # subject mix legible
    assert "detail_subject" in e.category_mixes


def test_stance_caveat_travels_with_output():
    hs = [
        Headline(title="Quiet wrestler suspect headline", outlet="AP"),
        Headline(title="Same story rewritten by CNN", outlet="CNN"),
        Headline(title="Third outlet version of story", outlet="NYT"),
    ]
    E = _norm([[1, 0], [0.99, 0.1], [0.95, 0.2]])
    evs = build_events(hs, E, stances=[0.1, 0.2, 0.3], tones=[0.0, 0.0, 0.0],
                       min_size=3)
    d = evs[0].as_dict()
    assert any("stance_caveat" in m for m in d["members"])
    txt = report_event(evs[0])
    assert "pilot" in txt and "NOT a validated" in txt


def test_report_event_verbose_shape():
    hs = [
        Headline(title="One killed in unusual clustering accident", outlet="AP"),
        Headline(title="Two injured in the unusual clustering accident", outlet="CNN"),
        Headline(title="Third headline about clustering accident", outlet="NYT"),
    ]
    E = _norm([[1, 0], [0.99, 0.1], [0.95, 0.2]])
    evs = build_events(hs, E, stances=None, tones=None, min_size=3)
    txt = report_event(evs[0])
    assert "EVENT" in txt and "cohesion" in txt and "ranges across outlets" in txt
    for h in hs:
        assert h.title[:30] in txt  # operator sees the actual headlines


def test_event_id_stable_under_member_order():
    hs = [
        Headline(title="A story first version", outlet="AP"),
        Headline(title="A story second version", outlet="CNN"),
        Headline(title="A story third version", outlet="NYT"),
    ]
    E = _norm([[1, 0], [0.99, 0.1], [0.95, 0.2]])
    e1 = build_events(hs, E, stances=None, tones=None, min_size=3)[0]
    hs2 = list(reversed(hs))
    E2 = _norm(np.flipud(np.asarray([[1, 0], [0.99, 0.1], [0.95, 0.2]])))
    e2 = build_events(hs2, E2, stances=None, tones=None, min_size=3)[0]
    assert e1.event_id == e2.event_id


def test_near_dup_density_zero_when_variants():
    hs = [
        Headline(title="Fire at bakery on 5th street injures three", outlet="AP"),
        Headline(title="Bakery fire on 5th Street injures three people", outlet="CNN"),
        Headline(title="Investigation continues into 5th Street bakery fire", outlet="NYT"),
    ]
    # chain-merged cluster (each adjacent cosine ~0.574 clears edge 0.5,
    # endpoints 0.342), and NO pair reaches the 0.80 band: density must be 0.
    a = np.radians(55.0)
    v0 = np.array([1.0, 0.0, 0.0])
    v1 = np.array([np.cos(a), np.sin(a), 0.0])
    v2 = np.array([np.cos(2 * a), np.sin(2 * a), 0.0])
    E = _norm(np.stack([v0, v1, v2]))
    evs = build_events(hs, E, stances=None, tones=None,
                       threshold=0.5, near_dup=0.80, min_size=3)
    e = evs[0]
    assert e.ndup_density == 0.0
    assert round(e.cohesion, 3) == round(
        (np.cos(a) + np.cos(a) + np.cos(2 * a)) / 3, 3
    )
