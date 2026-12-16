"""Guards for the bounded EXP-89 training comparison."""

import json
from types import SimpleNamespace

import numpy as np
import pytest
from scipy.sparse import csr_matrix

from data_pipeline.aotm import file_hash
from deployment.quality import retention as exp


def fixture(matches):
    t = csr_matrix(
        (np.ones(len(matches)), (matches, np.zeros(len(matches), int))), shape=(250, 1)
    )
    return SimpleNamespace(t=t, pop=np.ones(250), s=SimpleNamespace(n=250))


def test_two_partners_and_no_self_vote():
    ids = np.arange(220)
    other = np.roll(ids, -100)
    for matches in ([100], [100, 101]):
        assert np.array_equal(exp.select(fixture(matches), ids, other), ids[:100])
    moved = exp.select(fixture([100, 101, 102]), ids, other)
    assert np.array_equal(moved[:50], ids[:50])
    assert len(set(moved)) == 100 and {100, 101, 102} <= set(moved)
    assert np.array_equal(ids, np.arange(220))


def test_rank_boundaries_and_ties():
    ids = np.arange(220)
    result = exp.select(fixture([1, 2, 100, 101, 200]), ids, ids)
    assert np.flatnonzero(result == 100)[0] < np.flatnonzero(result == 101)[0]
    assert 200 not in result
    for invalid in (ids[:99], np.full(220, 20), ids - 1, ids + 100):
        with pytest.raises(ValueError, match="Invalid input"):
            exp.select(fixture([]), ids, invalid)


def test_reference_reconciliation():
    baseline = {"ids": [1, 2], "known_hits": 1, "local_ms": 2}
    exp.verify({**baseline, "local_ms": 10}, baseline)
    for bad in (
        {"ids": [1, 2]},
        {**baseline, "known_hits": 0},
        {**baseline, "ids": [2, 1]},
    ):
        with pytest.raises(ValueError, match="mismatch"):
            exp.verify(bad, baseline)


def test_public_retention_accounting():
    report = json.loads(exp.REPORT.read_text())
    ref = json.loads((exp.OUT / "context.json").read_text())["restricted"]
    assert report["source"] == file_hash(exp.__file__)
    assert report["protocol"] == file_hash(exp.PROTOCOL)
    assert report["reference"] == file_hash(exp.OUT / "context.json")
    assert (
        sum(report["reachable_flow"].values())
        == report["union_joint"]
        == ref["union_joint"]
    )
    assert (
        sum(v for k, v in report["reachable_flow"].items() if k.endswith("_2"))
        == report["joint_count"]
    )
    joint = report["joint_change"]
    assert report["queries"] == joint["wins"] + joint["losses"] + joint["ties"]
    assert joint["wins"] - joint["losses"] == report["joint_count"] - ref["joint_count"]
    assert (
        sum(
            (1 if int(k) > 100 else -1) * v
            for k, v in report["changed_target_original_ranks"].items()
        )
        == report["known_hits"] - ref["known_hits"]
    )
    assert report["criterion_met"] == bool(
        joint["ci95"][0] > 0
        and report["recall_change"]["mean"] >= 0
        and report["ndcg10_change"]["mean"] >= 0
    )
