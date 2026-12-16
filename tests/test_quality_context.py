"""Regression checks for the internal EXP-88 comparison."""

import json
from types import SimpleNamespace

import numpy as np
import pytest
from scipy.sparse import eye

from data_pipeline.aotm import file_hash
from deployment.quality import context_check
from deployment.quality.candidates import FEATURES, Union
from deployment.quality.context import EXTRA, Context, activity, temporal_split
from deployment.quality.context_check import different
from deployment.quality.report import OUT


def test_boundary_ties_and_duplicates():
    rows = list(enumerate(range(8)))
    times = [1, 2, 3, 4, 5, 6, 6, 7]
    a, b, cut = temporal_split(rows[::-1], times)
    assert set(a) == set(range(5)) and set(b) == {5, 6, 7} and cut == 6
    with pytest.raises(ValueError, match="Duplicate"):
        temporal_split(rows + rows, times)
    with pytest.raises(ValueError, match="separation"):
        temporal_split(rows, [1] * 8)


def small():
    n = 10
    m = eye(n, format="csr", dtype=np.float32)
    s = SimpleNamespace(
        n=n,
        c=SimpleNamespace(popularity=np.ones(n), edges=m, skips=m),
        tags=m,
        aa=SimpleNamespace(T=m, aa=np.ones(n)),
    )
    u = Union(
        s, m, (np.array(["x", "y", "x", "z", "", "", "w", "p", "q", "s"]), np.zeros(n))
    )
    dates = ["2003-01-01", "2003-12-31", "2003-12-30"] + ["2002-01-01"] * 7
    return u, dates


def test_no_query_or_future_activity():
    u, dates = small()
    age, ((p90, a90), (p365, a365)) = activity(u, dates, "2004-01-01")
    assert age[1] == 1 and p90[0] == 0 and a90[0] == 1 and p365[0] == 1 and a365[0] == 2
    assert a365[4] == a365[5] == 0
    with pytest.raises(ValueError, match="leakage"):
        activity(u, dates, "2003-12-31")


def test_expansion_and_missingness():
    u, dates = small()
    ctx = Context(
        u,
        dates,
        "2004-01-01",
        ["river", "city", "old", "river city"] + [""] * 6,
        ["LP"] * 4 + [""] * 6,
    )
    slot = (np.array([4, 5]), None, np.ones((2, len(FEATURES))))
    ids, old, x = next(ctx.expand(0, 1, [slot, slot]))
    assert ids.tolist() == [2, 3, 4, 5] and old.tolist() == [False, False, True, True]
    assert np.all(x[old, : len(FEATURES)] == 1) and np.all(
        x[~old, : len(FEATURES)] == 0
    )
    signals = dict(zip(EXTRA, x[:, len(FEATURES) :].T, strict=True))
    assert np.array_equal(signals["original"], old)
    assert signals["near_album"].tolist() == [1, 0, 0, 0]
    assert signals["title_rank"][1] == 1 and signals["artist_rank"][0] == 1
    assert [different(u, 0, 1, i) for i in (-1, 2, 3, 4)] == [False, False, True, False]


def test_training_evidence_bounds():
    report = json.loads((OUT / "context.json").read_text())
    cfg = report["fit"]["config"]
    assert cfg["train"] + report["queries"] == 5285
    assert cfg["prefix_end"] < cfg["holdout_start"] < cfg["stop"]
    assert cfg["protocol"] == file_hash("docs/context_protocol.md")
    assert report["source"] == file_hash(context_check.__file__)
    for name, sha in cfg["sources"].items():
        assert file_hash("deployment/quality/" + name) == sha
    assert (
        report["control"]["union_joint"]
        == report["restricted"]["union_joint"]
        <= report["expanded"]["union_joint"]
    )
    n = report["queries"]
    for name in context_check.ROUTES:
        r = report[name]
        assert r["exact5_count"] <= r["joint_count"] <= r["union_joint"] <= n
        assert (
            r["hits10"]
            <= r["known_hits"]
            <= r["union_hits"]
            <= report["known"]
            <= 2 * n
        )
        assert r["cross_top10"] <= r["cross_hits"] <= report["cross"]
        assert r["precision10"] == pytest.approx(r["hits10"] / (20 * n))
        assert r["recall"] == pytest.approx(r["known_hits"] / (2 * n))
    primary = report["expanded_minus_control"]["joint"]
    assert (
        primary["wins"] - primary["losses"]
        == report["expanded"]["joint_count"] - report["control"]["joint_count"]
    )
