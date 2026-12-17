"""Synthetic equivalence tests. No training or playlist records needed."""

from types import SimpleNamespace

import numpy as np
import pytest

from deployment.sprint.fusion import compact_fuse
from deployment.studio.selection import Balanced, partial_topk
from retrieval.modalities import fuse
from retrieval.offline import topk


@pytest.mark.parametrize("n", [0, 1, 2, 9, 111, 1003, 5000])
def test_stable_boundary_and_nonfinite_scores(n):
    rng = np.random.default_rng(n)
    for raw in (
        np.zeros(n),
        rng.normal(size=n),
        rng.choice([np.inf, -np.inf, np.nan, -1, -0.0, 0, 0, 0, 1, 2], size=n),
    ):
        scores = raw.copy()
        scores.flags.writeable = False
        omit = (n - 1, 0) if n else ()
        for depth in (0, 1, 5, 100, 1000, n, n + 5):
            np.testing.assert_array_equal(
                partial_topk(scores, depth, omit), topk(raw, depth, omit)
            )
        np.testing.assert_array_equal(scores, raw)


def test_threshold_ties_and_union_order():
    values = np.array([2, 7, 0, 2, 8, 7, 2, 2, 1], dtype=np.float32)
    hits = partial_topk(values, 4, (4, 3))
    assert hits.tolist() == [1, 5, 0, 6]
    for graph in ([], [5, 1, 6, 0], [6, 1, 7, 8]):
        np.testing.assert_array_equal(
            compact_fuse((hits, graph)), fuse((hits, graph), len(values), 100, (4, 3))
        )


def test_local_only_and_request_guards():
    for clients, scope in (([object()], None), ([], "remote")):
        with pytest.raises(ValueError, match="Local CPU"):
            Balanced(SimpleNamespace(clients=clients, scope=scope))
    model = Balanced(SimpleNamespace(clients=[], scope=None, s=SimpleNamespace(n=5)))
    for args in ((1, 1), (-1, 1), (0, 5), (1, 2, "switch")):
        with pytest.raises(ValueError, match="Invalid Balanced"):
            model.request(*args)


def test_experiment_order_and_clock_boundaries():
    from deployment.studio.profile_selection import cases, summary

    workload = list(cases())
    assert len(set(workload)) == 210
    for i, (a, d) in enumerate(workload):
        assert a != d
        assert all(
            (0 <= j < 1000) if not i % 2 else (1000 <= j < 85051) for j in (a, d)
        )
    cpu = [[10, 20, 5, 7], [20, 30, 5, 9]] * 100
    browser = [[5, 7, 30]] * 20
    report = summary(cpu, browser)
    assert report["paired_ci95"] == [10, 10]
    assert report["all"]["original_retrieval"] == [10, 20, 20]
    with pytest.raises(ValueError, match="shape"):
        summary(cpu[:-1], browser)
    with pytest.raises(ValueError, match="clocks"):
        summary(cpu, [[10, 4, 15]] * 20)


def test_sealed_profile_and_published_results():
    import json

    from deployment.studio.profile_selection import ROOT, verify

    report = json.loads((ROOT / "selection.json").read_text())
    clocks = verify(report)
    assert clocks["all"]["original_retrieval"][1] == 17.4729
    assert clocks["all"]["partial_retrieval"][1] == 3.5757
    assert clocks["web"]["browser"][1] == 49.3
    assert clocks["paired_ci95"] == [12.4151, 12.5443]
    report["browser"]["rows"][0].append("private")
    with pytest.raises(ValueError, match="shape"):
        verify(report)
