"""Guards for the archival support split and the optional creator constraint."""

import json

import numpy as np
import pytest

from data_pipeline.aotm import file_hash
from deployment.quality import distinct
from deployment.quality import distinct_check as check
from deployment.quality import endpoint_support as support


def test_collision_direction_tie_and_complete_overlap():
    left = [0, 2, 1, 3, 4, 5, 6, 7, 8, 9]
    right = [1, 2, 3, 0, 4, 5, 6, 7, 8, 9]
    pairs = distinct.ten_tracks([left, right])
    assert pairs[:2] == [(0, 1), (2, 3)]
    assert distinct.ten_tracks([right, left])[:2] == [(1, 0), (3, 2)]
    assert distinct.ten_tracks([left, [1, 2, 0, 3, 4, 5, 6, 7, 8, 9]])[1] == (2, 3)
    assert len(set(np.ravel(pairs))) == 10
    for bad in (left, right[1:], [1] * 10, [-1, *range(9)]):
        with pytest.raises(ValueError):
            distinct.ten_tracks([left, bad])


def test_unknown_targets_never_equal_missing_rows():
    old = {
        "ids": list(range(20)),
        "exact5": 0,
        "ndcg10": 0,
        "slot_hit10": 0,
        "artist_ild5": 0,
        "displayed_distinct_tracks": 5,
    }
    slots = [{"mmr": 0, "mmr_display": 0, "artist": "outside_catalog"}] * 2
    record = check.observe(old, slots, list("abcdefghijklmnopqrst"))
    assert record["distinct"]["any"] == record["distinct"]["exact"] == 0
    assert record["distinct"]["distinct"] == 10
    with pytest.raises(ValueError):
        check.observe(old, [dict(slots[0], mmr_display=1), slots[1]], list(range(20)))


def test_shared_creators_sampled_together():
    keys = list(range(12)) * 2
    rates = np.arange(12) / 24
    result = support.interval(
        keys, [True] * 12 + [False] * 12, np.r_[rates + 0.5, rates]
    )
    np.testing.assert_allclose(result["ci95"], [0.5, 0.5])
    with pytest.raises(ValueError):
        support.interval(keys, [True] * 24, [0] * 24)


def test_support_receipt_reconciles_with_independent_aggregates():
    report = json.loads(support.REPORT.read_text())
    old = json.loads(support.old.REPORT.read_text())
    assert report["protocol"] == file_hash(support.PROTOCOL)
    assert report["source"] == file_hash(support.__file__)
    assert report["ledgers"] == old["ledger_hashes"]
    assert (
        report["membership"]
        == json.loads(support.storage.AUDIT.read_text())["data"]["history"][
            "membership_sha256"
        ]
    )
    for block in ("first", "second", "pooled"):
        pop = report[block]
        groups = [pop[k] for k in ("shared", "unseen_pair")]
        n = pop["all"]["requests"]
        assert sum(g["requests"] for g in groups) == n
        for mode in ("boost", "reference"):
            for metric in support.old.METRICS:
                assert sum(
                    g[mode][metric] * g["requests"] for g in groups
                ) / n == pytest.approx(pop["all"][mode][metric])
                if block == "pooled":
                    assert pop["all"][mode][metric] == pytest.approx(
                        old["groups"]["all"]["playlist"][metric][mode]
                    )
        assert pop["boost_recall_difference"]["difference"] > 0
    assert report["supports_message"] and report["pooled"]["shared"]["requests"] == 220
    assert report["pooled"]["boost_recall_difference"]["ci95"][0] > 0


def test_distinct_receipt_keeps_negative_decision():
    report = json.loads(check.REPORT.read_text())
    assert report["source"] == file_hash(check.__file__)
    assert report["policy"] == file_hash(distinct.__file__)
    assert report["protocol"] == file_hash(check.PROTOCOL)
    assert report["inputs"] == file_hash(check.funnel.REPORT)
    assert report["requests"] == 1000 and not report["propose_test"]
    for metric in ("any", "visible", "cross", "exact"):
        change = report["changes_per_playlist"][metric]
        assert sum(change[k] for k in ("wins", "ties", "losses")) == 1000
        assert change["mean"] * 1000 == pytest.approx(
            report["distinct"][metric] - report["archive"][metric]
        )
    assert report["changes_per_playlist"]["exact"]["losses"] == 2
