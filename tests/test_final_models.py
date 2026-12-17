"""Synthetic feature, missingness, numerical and inference boundary checks."""

import json

import numpy as np
import pytest
import torch
from scipy.sparse import csr_matrix

from data_pipeline.aotm import file_hash
from deployment.quality import listwise_fit as lf
from deployment.quality import music_check as check
from deployment.quality import music_encoder as enc
from deployment.quality import music_fit as mf
from deployment.quality import transfer


def test_lyric_counts_strict_track_alignment_and_missing_rows():
    t = b"TR" + b"A" * 16
    lines = [b"#note", b"%a,b,c", t + b",1,1:2,3:1"]
    m, n = enc.counts(lines, {t: 1}, 3, width=3)
    assert n == 1 and m.toarray().tolist() == [[0, 0, 0], [2, 0, 1], [0, 0, 0]]
    for extra in ([lines[-1]], [b"TR" + b"B" * 16 + b",1,1:1"]):
        with pytest.raises(ValueError):
            enc.counts(lines + extra, {t: 1}, 3, 3)
    for pair in (b"0:1", b"2:3,1:4", b"2:1,2:1", b"4:2", b"1:0", b"2:-3"):
        with pytest.raises(ValueError):
            enc.counts([*lines[:2], t + b",1," + pair], {t: 1}, 3, 3)
    with pytest.raises(ValueError):
        enc.counts(lines, {t: 1, b"other": 1}, 3, 3)


def test_lyric_geometry_and_absent_evidence():
    m = csr_matrix(np.array([[1, 2, 1], [0, 1, 4], [3, 2, 0], [0, 0, 0]], np.float32))
    v, _ = enc.embed(m, k=2)
    np.testing.assert_allclose(np.linalg.norm(v, axis=1), [1, 1, 1, 0], atol=1e-5)
    features = enc.semantic(v, 0, 3, np.array([0, 1, 3]))
    assert np.isnan(features[:, 1:3]).all() and np.isnan(features[2, 0])
    assert features[:, 3:].tolist() == [[1, 0, 1], [1, 0, 1], [0, 0, 0]]
    probe = np.array([[1, 0], [0, 1], [1, 1], [0, 0], [-1, -1]], np.float32)
    assert [p.tolist() for p in check.lyric_probe(probe, 0, 1)] == [[2], [2]]
    assert all(not len(p) for p in check.lyric_probe(np.zeros_like(probe), 0, 1))


def test_walk_avoids_self_returns_penalizes_large_lists_and_has_two_hop_support():
    mat = csr_matrix([[1, 1, 0, 0], [1, 0, 1, 1], [0, 1, 0, 1]])
    graph = enc.Walks(mat)
    one, two = graph.steps(0, 2)
    np.testing.assert_allclose(one[0], [0, 0.25, 1 / 6, 1 / 6], rtol=1e-5)
    assert one[1, 1] == 0 and two[1, 1] > 0
    x = graph.features((one, two), 0, np.array([1, 3]))
    y = graph.features((one, two), 1, np.array([1, 3]))
    np.testing.assert_allclose(x[:, [0, 2, 4, 6, 8, 9]], y[:, [1, 3, 5, 7, 8, 9]])
    with pytest.raises(ValueError):
        enc.Walks(mat * 2)


def test_feature_arms_are_disjoint_and_gate_is_conjunctive():
    x = np.arange(62).reshape(1, -1)
    assert mf.select(x, "lyrics").tolist() == [list(range(52))]
    assert mf.select(x, "walks").tolist() == [list(range(46)) + list(range(52, 62))]
    with pytest.raises(ValueError):
        mf.select(x, "invalid")
    d = {
        k: {"mean": 0.01, "ci95": [0.001, 0.03]}
        for k in ("recall", "joint", "ndcg10", "cross_hits")
    }
    assert check.decision(d)
    d["ndcg10"]["mean"] = -1e-8
    assert not check.decision(d)


def test_transfer_freezes_unsupported_positions_and_stable_ties():
    out, n = transfer.supported_order(
        [4, 2, 6, 1], [1, 4, 6, 99], np.array([3, 0, 3, 20])
    )
    assert out == [6, 2, 1, 4] and n == 3
    with pytest.raises(ValueError):
        transfer.supported_order([3, 3], [3], [2])
    with pytest.raises(ValueError):
        transfer.supported_order([4, 3], [3], [np.nan])
    keys = list(range(11)) + [0] * 3
    d = transfer.contrast(keys, [0] * 11 + [1] * 3)
    assert d["delta"] == 3 / 14 and d["wins"] == 3 and d["ci95"][0] == 0


def test_slot_padding_never_takes_probability_from_a_real_item():
    shape = len(lf.COLUMNS)
    a = np.ones((2, shape), np.float32)
    b = np.zeros((3, shape), np.float32)
    (x, mask, y), mean, std, count = lf.pack([a, b], [1, 0])
    assert count == 5 and y.tolist() == [1, 0] and np.allclose(mean, 0.4)
    torch.testing.assert_close(
        torch.softmax(mask, dim=1)[0], torch.tensor([0.5, 0.5, 0.0])
    )
    assert torch.isfinite(x).all() and np.all(std > 0)
    with pytest.raises(ValueError):
        lf.pack([a], [2])


def test_published_comparisons_remain_bound():
    for path in (lf.RESULT, transfer.REPORT, check.REPORT):
        doc = json.loads(path.read_text())
        assert doc["source"] == file_hash(path_source(path))
    music = json.loads(check.REPORT.read_text())
    assert music["training"]["binding"] == mf.sources()
    assert music["advance_to_proposal"] == check.decision(
        music["combined_minus_control"]
    )
    neural = json.loads(lf.RESULT.read_text())
    assert neural["training"]["binding"] == lf.binding()
    assert neural["playlists"] == music["queries"] == 1322
    comparison = json.loads(transfer.REPORT.read_text())
    assert comparison["protocol"] == file_hash(transfer.PROTOCOL)
    assert comparison["all"]["entries"] == 90000
    assert {comparison["all"][arm]["hits100"] for arm in transfer.ARMS} == {107}


def path_source(path):
    from deployment.quality import listwise_check

    return {
        lf.RESULT: listwise_check.__file__,
        transfer.REPORT: transfer.__file__,
        check.REPORT: check.__file__,
    }[path]
