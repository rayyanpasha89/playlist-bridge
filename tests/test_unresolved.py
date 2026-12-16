import json
import os
from types import SimpleNamespace

import numpy as np
import pytest
from scipy.sparse import csr_matrix

from data_pipeline.aotm import file_hash
from deployment.quality import unresolved as text
from deployment.quality import unresolved_check as check
from deployment.quality import unresolved_fit as fit
from deployment.quality import unresolved_report as report


def test_only_unresolved_artist_strings_in_document():
    playlist = [
        (("Known", "Song"), "first"),
        (("  Ｊazz  trio", "ignored"), None),
        (("Jazz TRIO", "different"), None),
        (("??", "secret"), None),
        ((None, "Song"), None),
        (("x", "Song"), None),
        (("Second", "Song"), "second"),
    ]
    assert text.terms(playlist) == (["jazz trio"], 5, 2)
    rows = [
        {"playlist": playlist, "timestamp": "01"},
        {"timestamp": "02"},
        {"timestamp": None},
    ]
    out = {"unresolved": 0, "usable": 0}
    membership = csr_matrix([[1, 1]])
    idx = {"first": 0, "second": 1}
    assert list(text.documents(rows, "02", membership, idx, out)) == [["jazz trio"]]
    assert out == {"unresolved": 5, "usable": 2}
    with pytest.raises(ValueError, match="alignment"):
        list(text.documents(rows, "02", csr_matrix([[1, 0]]), idx, out))
    with pytest.raises(ValueError, match="Incomplete"):
        list(text.documents(rows, "01", membership, idx, out))


def test_numerical_floor_and_invalid_projection():
    x = np.array([[0, 0], [1e-7, 0], [3, 4]], dtype=np.float32)
    observed = {}
    result = text.unit_rows(x, observed, "sample")
    assert observed["sample_tiny"] == 1
    np.testing.assert_allclose(result, [[0, 0], [0, 0], [0.6, 0.8]])
    x[0, 0] = np.nan
    with pytest.raises(ValueError):
        text.unit_rows(x, observed, "sample")


def fixture():
    ids = np.array([2, 3])
    feature = np.ones((2, text.ORIGINAL), np.float32)

    def expand(a, d, padded):
        for rows, _, values in padded:
            yield (
                rows,
                np.ones(len(rows), bool),
                np.pad(values, ((0, 0), (0, text.CONTROL - text.ORIGINAL))),
            )

    u = SimpleNamespace(
        s=SimpleNamespace(n=6),
        artist=np.arange(6),
        known=np.array([True] * 5 + [False]),
        by_artist=csr_matrix((6, 1)),
        generate=lambda a, d: [(ids, None, feature)] * 2,
    )
    ctx = SimpleNamespace(u=u, expand=expand, scale=np.ones(6))
    emb = np.zeros((6, 128), np.float32)
    emb[:5, 0] = 1
    return text.TextContext(ctx, emb, emb)


def test_expansion_preserves_identity_and_missing_flags():
    engine = fixture()
    slots = engine.build(0, 1)
    for ids, old, features in slots:
        assert ids.tolist() == [2, 3, 4]
        assert old.tolist() == [True, True, False]
        assert (features[old, : text.ORIGINAL] == 1).all()
        assert (features[~old, : text.ORIGINAL] == 0).all()
        assert np.array_equal(features[:, text.ORIGINAL], old)
        assert (features[:, -1] > 0).all()
    assert check.policy(slots, "restricted")[0][0].tolist() == [2, 3]
    assert check.policy(slots, "ablation")[0][2].shape == (3, text.CONTROL)
    assert np.array_equal(
        check.policy(slots, "ablation")[0][0], check.policy(slots, "full")[0][0]
    )
    with pytest.raises(ValueError):
        check.policy(slots, "invalid")
    assert engine.build(0, 5)[0][0].tolist() == [2, 3]
    engine.artist[5, 0] = 1
    with pytest.raises(ValueError, match="identity"):
        text.TextContext(engine.ctx, engine.song, engine.artist)


def test_public_ledger_and_gate():
    data = json.loads(fit.REPORT.read_text())
    assert data["fit"]["inputs"] == fit.binding()
    assert data["binding"]["unresolved_check.py"] == file_hash(check.__file__)
    assert data["reducer"] == file_hash(report.__file__)
    methods = data["policies"]
    base, full = methods["archive"], methods["full"]
    delta = data["contrasts"]["full_minus_archive"]
    assert base["candidates"] == methods["restricted"]["candidates"]
    assert full["candidates"] == methods["ablation"]["candidates"]
    assert data["channel"]["incremental"] == full["union_hits"] - base["union_hits"]
    assert full["new_targets_kept"] <= data["channel"]["incremental"]
    for name in ("all", "cross"):
        key = "known_hits" if name == "all" else "cross_hits"
        change = delta[name + "_positions"]
        assert full[key] - base[key] == change["rescued"] - change["displaced"]
    assert report.conditional_report.passed(delta) == data["passed"]
    assert base["cross_hits"] == 294 and base["joint_count"] == 96
    assert data["queries"] == 1322 and data["cross_positions"] == 1968


@pytest.mark.skipif(
    os.environ.get("PLAYLIST_BRIDGE_UI_REAL") != "1", reason="Private ledgers required"
)
def test_reduction_without_inference(monkeypatch):
    monkeypatch.setattr(
        text.TextContext, "build", lambda *a: pytest.fail("Unexpected scoring")
    )
    assert report.reduce() == json.loads(fit.REPORT.read_text())
