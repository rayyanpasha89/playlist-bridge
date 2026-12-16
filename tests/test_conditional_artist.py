from types import SimpleNamespace

import numpy as np
import pytest
from scipy.sparse import csr_matrix

from deployment.quality import conditional


def test_conditional_coefficients_match_leave_one_artist_out_ridge():
    # Unequal supports, an indirect tie, an unsupported artist and a missing ID.
    x = np.array(
        [
            [1, 1, 0, 0, 0],
            [1, 1, 0, 0, 0],
            [0, 1, 1, 0, 0],
            [0, 1, 1, 0, 0],
            [1, 0, 0, 1, 0],
        ],
        float,
    )
    mapping, tables = conditional.association(csr_matrix(x.T), floor=2, penalty=2)
    assert list(mapping) == [0, 1, 2, 3, 3]
    assert tables["conditional"][0, 2] < 0 == tables["marginal"][0, 2]
    for j in range(3):
        other = [i for i in range(3) if i != j]
        design = x[:, other]
        truth = np.linalg.solve(design.T @ design + 2 * np.eye(2), design.T @ x[:, j])
        np.testing.assert_allclose(tables["conditional"][other, j], truth)
        np.testing.assert_allclose(
            tables["marginal"][other, j],
            (design.T @ x[:, j]) / (design.sum(axis=0) + 2),
        )
    for table in tables.values():
        assert not (table[-1].any() or table[:, -1].any() or table.diagonal().any())
    for invalid, penalty in ((x * 2, 2), (x, 0), (x, np.nan)):
        with pytest.raises(ValueError):
            conditional.association(csr_matrix(invalid.T), floor=2, penalty=penalty)


def test_prefix_filter_orientation_and_missingness():
    u = SimpleNamespace(artist=np.arange(6), known=np.array([1, 1, 1, 1, 1, 0], bool))
    table = np.zeros((5, 5))
    table[0, 2], table[1, 3] = 1.0, 1.0
    lookup = conditional.Evidence(
        SimpleNamespace(u=u, scale=np.ones(6)),
        (np.array([0, 1, 2, 3, 4, 4]), {"conditional": table}),
    )
    assert lookup.channel("conditional", 0, 1).tolist() == [2, 3]
    assert lookup.channel("conditional", 1, 0).tolist() == [3, 2]
    assert not len(lookup.channel("conditional", 0, 5))
    x = lookup.features(0, 4, np.arange(6), np.empty((6, 0)))
    assert x[2].tolist() == [1, 0, 1, 0, 2]
    assert not x[4:].any()


def test_match_only_within_slot_rank_and_popularity_strata():
    from deployment.quality.candidates import FEATURES
    from deployment.quality.conditional_check import agreement

    ids = np.arange(7)
    pop = np.array([2, 3, 2, 3, 8, 8, 1])
    mask = np.array([1, 1, 1, 1, 1, 0, 1], bool)
    features = np.zeros((len(ids), len(FEATURES)))
    features[:, FEATURES.index("rr_tags")] = 1 / np.array([1, 5, 4, 6, 120, 150, 150])
    features[[2, 3, 5, 6], FEATURES.index("rr_artist")] = 1 / 200
    features[:, FEATURES.index("votes")] = [1, 1, 2, 2, 1, 2, 2]
    r = agreement(ids, features, pop, mask, 2, [2])
    assert r["single"] == r["multi"] == 3
    assert r["single_overlap"] == 2 and r["multi_overlap"] == 1
    assert r["weighted_multi_hits"] == 2 and r["multi_top10"] == 1
    assert agreement(ids, features, pop, mask, 3, [])["weighted_multi_hits"] == 0
    assert agreement(ids, features, pop, mask, -1, [])["single_hits"] == 0
    features[1, FEATURES.index("votes")] = 2
    with pytest.raises(ValueError):
        agreement(ids, features, pop, mask, 1, [])


def test_ratio_resamples_denominators_and_stopping_rule():
    from deployment.quality.conditional_report import passed, ratio

    draws = np.array([[0, 0], [0, 1], [1, 1]])
    r = ratio([1, 0], [2, 1], draws)
    assert r["mean"] == 1 / 3 and r["wins"] == r["ties"] == 1
    assert r["ci95"] == pytest.approx(np.percentile([0.5, 1 / 3, 0], [2.5, 97.5]))
    with pytest.raises(ValueError):
        ratio([0, 1], [0, 1], draws)
    effects: dict[str, dict[str, float | list[float]]] = {
        k: {"mean": 0.0} for k in ("recall", "joint", "exact5", "ndcg10")
    }
    effects["cross_hits"] = {"mean": 0.005, "ci95": [0.001, 0.01]}
    assert passed(effects)
    for fail in (
        {"mean": 0.0049, "ci95": [0.001, 0.008]},
        {"mean": 0.005, "ci95": [0.0, 0.01]},
    ):
        assert not passed({**effects, "cross_hits": fail})
    for key in ("recall", "joint", "exact5", "ndcg10"):
        assert not passed({**effects, key: {"mean": -1e-6}})


def test_bound_conditional_study_and_conservation():
    import json

    from data_pipeline.aotm import file_hash
    from deployment.quality import (
        conditional_check,
        conditional_fit,
        conditional_report,
    )

    r = json.loads(conditional_fit.REPORT.read_text())
    assert all(r["binding"][k] == v for k, v in conditional_fit.binding().items())
    assert r["binding"]["check_source"] == file_hash(conditional_check.__file__)
    assert r["reducer"] == file_hash(conditional_report.__file__)
    p = r["policies"]
    assert p["fixed"]["candidates"] == p["archive"]["candidates"] == 2446043
    assert r["queries"] == 1322 and r["cross_positions"] == 1968
    for key, delta in r["contrasts"].items():
        new, old = key.split("_minus_")
        for group, field in (("all", "known_hits"), ("cross", "cross_hits")):
            changes = delta[group + "_positions"]
            assert (
                p[new][field] - p[old][field]
                == changes["rescued"] - changes["displaced"]
            )
        assert delta["cross_hits"]["mean"] == pytest.approx(
            (p[new]["cross_hits"] - p[old]["cross_hits"]) / r["cross_positions"]
        )
    assert not r["passed"] and not conditional_report.passed(
        r["contrasts"]["fixed_minus_archive"]
    )
    for name in conditional.ROUTES:
        assert (
            p[name]["union_hits"] - p["archive"]["union_hits"]
            == p[name]["incremental_hits"]
        )
    a = r["agreement"]
    assert a["single_top10"] + a["multi_top10"] == p["archive"]["cross_top10"]
    assert 0 < a["single_overlap"] < a["single"] and 0 < a["multi_overlap"] < a["multi"]
    assert a["matched_difference_per_1000"]["mean"] == pytest.approx(
        a["multi_matched_per_1000"] - a["single_matched_per_1000"]
    )


def test_private_evidence_reproduces_without_inference(monkeypatch):
    import json
    import os

    from deployment.quality import conditional_fit, conditional_report

    if os.getenv("PLAYLIST_BRIDGE_UI_REAL") != "1":
        pytest.skip("Private ledger required")
    monkeypatch.setattr(
        conditional_fit, "inputs", lambda: pytest.fail("Do not load model or raw data")
    )
    assert conditional_report.reduce() == json.loads(conditional_fit.REPORT.read_text())
