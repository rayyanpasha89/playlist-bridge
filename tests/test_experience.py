"""Reproducible synthetic checks and archived aggregate invariants for Discover and Lab."""

import json
from types import SimpleNamespace

import numpy as np
import pytest
from scipy.sparse import csr_matrix

from deployment.experience.catalog import Shelf, near
from deployment.experience.research import research
from deployment.experience.tracing import _diversity, _pairing, _pca
from retrieval.release_policy import artist_mmr


def test_near_miss():
    assert all(
        near("artist", word)
        for word in ["artis", "artst", "artits", "artist", "artost", "artists"]
    )
    assert not near("artist", "autumn")


def test_real_pagination_on_synthetic_library():
    songs = [
        {
            "id": i,
            "album": "Disc",
            "title": "Recording",
            "artist": "Artist",
            "year": 1990 + i,
        }
        for i in range(30)
    ]
    service = SimpleNamespace(c=SimpleNamespace(popularity=np.arange(30)))
    cold = SimpleNamespace(popular=np.arange(30)[::-1], vocab={})
    base = SimpleNamespace(app=SimpleNamespace(service=service), cold=cold)
    union = SimpleNamespace(t=csr_matrix(np.ones((30, 1))))
    shelf = Shelf(
        SimpleNamespace(
            songs=songs,
            base=base,
            extra=SimpleNamespace(union=union),
            catalog=SimpleNamespace(tokens=[("recording", "artist", "")] * 30),
        )
    )
    assert len(shelf.page({})["items"]) == 24
    assert len(shelf.page({"page": 1})["items"]) == 6
    assert shelf.page({"related": 1})["total"] == 29
    assert shelf.page({"q": "artits", "decade": 2000})["total"] == 10
    for body in [
        {"page": True},
        {"related": -1},
        {"q": "x"},
        {"sort": "random"},
        {"q": "a" * 81},
        {"bad": 1},
    ]:
        with pytest.raises(ValueError):
            shelf.page(body)


def test_trace_excludes_self_pairs_and_replays_greedy_choices():
    pools = [np.arange(100), np.arange(50, 150)]
    artists = [str(i % 11) for i in range(150)]
    summary, best = _pairing("blend", pools, artists)
    assert summary["possible"] == 10000 and summary["valid"] == 9950
    assert best[0][0] == best[1][50] == 1
    pairs = np.array(summary["shortlist"])
    reranked = artist_mmr(pairs, artists)
    assert summary["final"][0]["score"] == 0
    np.testing.assert_array_equal([f["ids"] for f in summary["final"]], reranked[:5])
    with pytest.raises(ValueError):
        _diversity(pairs, artists, reranked[::-1])


def test_local_pca_counts_both_axes():
    points, var = _pca([[0, 0, 0], [0, 1, 0], [0, 2, 1], [0, 4, 0]])
    np.testing.assert_allclose(sum(var), 1)
    np.testing.assert_allclose(np.mean(points, axis=0), 0, atol=1e-6)


def test_public_tables_are_aggregate_and_consistent():
    archive = research()
    assert "ledger" not in archive["internal"]
    assert "/Users/" not in json.dumps(archive)
    c = archive["classroom"]
    for method in c["retrieval"].values():
        for row in method["cutoffs"].values():
            assert round(row["recall"] * c["slots"]) == row["hits"]
    for key in ["blend", "mmr", "stage1"]:
        row = c["ranking"][key]
        assert row["map10"] == pytest.approx(row["mrr10"])
        assert row["display"]["by_5"] <= row["hits10"]
    assert archive["later"]["metrics"]["100"]["release"]["recall"] == 0.0995
    assert archive["validation"]["all"]["metrics"]["recall"]["delta"] == 0.0415
    assert archive["internal"]["multimodal"]["known_hits"] == 461
    assert len({r["id"] for r in archive["registry"]}) == len(archive["registry"])
