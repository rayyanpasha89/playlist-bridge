"""Service boundaries, leakage defenses and serving invariants for the sprint."""

import json
import os
from types import SimpleNamespace

import numpy as np
import pytest
from scipy.sparse import csr_matrix

from data_pipeline.aotm import file_hash
from deployment.day11.workbench import graphson
from deployment.sprint import scorecard, telemetry
from deployment.sprint.graph_probe import digest, local_plan
from deployment.sprint.serve import rescue
from models.sprint_calibration import FEATURES, predict
from reranking.sprint import Cascade, blend, cap, clipped_prior, sort_pool


def test_neptune_wire_format():
    number = {"@type": "g:Int64", "@value": 85051}
    path = {
        "@type": "g:Path",
        "@value": {
            "objects": {"@type": "g:List", "@value": ["a", "e", "b"]},
            "labels": [{"@type": "g:Set", "@value": []}],
        },
    }
    pairs = {"@type": "g:Map", "@value": ["Track", number, "p", path]}
    data = graphson({"@type": "g:List", "@value": [pairs]})
    assert data == [{"Track": 85051, "p": {"objects": ["a", "e", "b"], "labels": [[]]}}]
    assert graphson(data) == data


@pytest.mark.parametrize(
    "kind,value",
    [
        ("g:Map", ["x", 1, "x", 2]),
        ("g:Map", [1]),
        ("g:Double", float("nan")),
        ("g:List", "bad"),
        ("g:Vertex", {}),
    ],
)
def test_graphson_fails_closed(kind, value):
    with pytest.raises(ValueError):
        graphson({"@type": kind, "@value": value})


def test_direction_and_digest():
    s = SimpleNamespace(
        c=SimpleNamespace(edges=csr_matrix([[0, 2, 1], [0, 0, 0], [0, 3, 0]]))
    )
    plan = list(local_plan(s, [(0, -1, -1, 1)]))
    assert plan == [[0, digest([(1, 2), (2, 1)])], [1, digest([(2, 3), (0, 2)])]]
    assert digest([(2, 3), (0, 2)]) != digest([(0, 2), (2, 3)])


@pytest.mark.parametrize(
    "case",
    ["ok", "missing", "duplicate", "endpoint", "drift", "wrong_channel", "nonfinite"],
)
def test_private_ledger(tmp_path, monkeypatch, case):
    monkeypatch.setattr(scorecard, "ROUTES", ("ann",))
    path = tmp_path / "search.private"
    rows = [
        {
            "i": 0,
            "slot": j,
            "key": "ann",
            "items": [2, 3],
            "client_ms": 10,
            "server_ms": 4,
            "client_minus_server_ms": 6,
        }
        for j in range(2)
    ]
    if case == "missing":
        rows.pop()
    if case == "duplicate":
        rows[1]["slot"] = 0
    if case == "endpoint":
        rows[0]["items"] = [0]
    if case == "wrong_channel":
        rows[0]["key"] = "else"
    if case == "nonfinite":
        rows[0]["client_ms"] = np.nan
    path.write_text("".join(json.dumps(row) + "\n" for row in rows))
    proof = {
        "requests": 2,
        "hash": file_hash(path),
        "cohort": scorecard.read(scorecard.REPLAY)["panel_sha256"],
    }
    (tmp_path / "done.json").write_text(json.dumps(proof))
    if case == "drift":
        path.write_text("[]")
    if case == "ok":
        result, _, _ = scorecard.ledger(tmp_path, [(0, 2, 3, 1)], 4)
        assert len(result) == 2
    else:
        with pytest.raises(ValueError):
            scorecard.ledger(tmp_path, [(0, 2, 3, 1)], 4)


def test_missing_modality_and_explanations():
    scores, parts = blend([[2, 4, np.nan], [4, 2, 5]], [0.4, 0.6])
    assert np.allclose(parts.sum(axis=0), scores)
    assert parts[0, 2] == 0 and scores[2] == 1
    assert sort_pool([8, 5], [0.0, 0.0]).tolist() == [8, 5]
    with pytest.raises(ValueError):
        blend([[np.nan]], [1])
    with pytest.raises(ValueError):
        sort_pool([1], [np.nan])


def test_cold_rescue_uses_content_then_prior():
    pop = np.arange(1, 14)
    actual = rescue(pop, [1, np.nan, 3] + [0] * 10, (12,))
    assert len({i for i, _, _ in actual}) == 10
    assert actual[0] == (2, "metadata", 3)
    assert actual[2] == (11, "popularity", 12)
    assert all(np.isfinite(score) and i != 12 for i, _, score in actual)
    assert rescue(pop)[0][0] == 12
    assert clipped_prior([1, 100000]).min() == 0.0005
    with pytest.raises(ValueError):
        clipped_prior([1, 0])


def test_capped_choices_and_backfill():
    pairs = np.array([[0, 1], [1, 2], [2, 3], [4, 5], [6, 7], [8, 9]])
    result, n = cap(pairs, list("abcdefghij"))
    assert n == 0 and len(set(result[:5].ravel())) == 10
    result, n = cap(pairs, ["same"] * 10)
    assert n == 4 and len(result) == len(pairs)


def test_switch_and_stage_integrity():
    n = 105
    dense = csr_matrix(np.ones((1, n)))
    square = csr_matrix((n, n))
    c = SimpleNamespace(
        artists=["unknown"] * n, popularity=np.ones(n), edges=square, skips=square
    )
    s = SimpleNamespace(
        c=c,
        n=n,
        tags=dense.T.tocsr(),
        aa=SimpleNamespace(score=lambda *_: np.ones(n)),
        snapshot=SimpleNamespace(
            scores=lambda *_: np.ones((2, n)), support=np.ones(n, bool)
        ),
    )
    cascade = Cascade(s, np.full((n, 2), np.nan))
    pools = [np.arange(2, 102), np.arange(3, 103)]
    results, ms, signals, _ = cascade.run(0, 1, pools)
    assert all(not row[2] for row in signals)
    assert all(np.isfinite(row[0]["switch"]).all() for row in signals)
    assert all(v >= 0 for v in ms.values())
    for pairs in results.values():
        assert np.all(pairs[:, 0] != pairs[:, 1])
        assert all(set(pairs[:, i]) == set(pools[i]) for i in (0, 1))
    pools[0][0] = 1
    with pytest.raises(ValueError):
        cascade.run(0, 1, pools)


def test_logistic_order_and_bootstrap():
    x = np.ones((2, 100, len(FEATURES)))
    m = {"features": FEATURES, "coef": [0.0] * len(FEATURES), "bias": 0}
    assert np.all(predict(m, x) == 0.5)
    with pytest.raises(ValueError):
        predict(dict(m, features=FEATURES[::-1]), x)
    assert scorecard.paired([0.0, 0.0]) == {"mean": 0.0, "ci95": [0.0, 0.0]}


def test_feedback_is_private_and_explicit(tmp_path):
    path = tmp_path / "events.jsonl"
    key = telemetry.event("impression", model="switch", slate=5, ms=5, path=path)
    telemetry.event("feedback", key, model="switch", reaction=1, path=path)
    data = [json.loads(row) for row in path.read_text().splitlines()]
    assert data[0]["impression_id"] == data[1]["impression_id"]
    assert "reaction" not in data[0] and path.stat().st_mode & 0o077 == 0
    assert not set(data[0]).intersection(
        ["song_id", "user", "query", "title", "endpoint"]
    )
    with pytest.raises(ValueError):
        telemetry.event("feedback", model="switch", path=path)
    with pytest.raises(ValueError):
        telemetry.event("impression", model="private text", path=path)


@pytest.mark.skipif(
    os.getenv("PLAYLIST_BRIDGE_UI_REAL") != "1",
    reason="Private training artifacts required",
)
def test_app_modes(monkeypatch, tmp_path):
    import csv

    from streamlit.testing.v1 import AppTest

    from deployment.day11.audit import CATALOG
    from deployment.sprint import ui

    monkeypatch.setattr(telemetry, "LOG", tmp_path / "demo.jsonl")
    monkeypatch.delenv("PB_DEMO_LIVE", raising=False)
    with CATALOG.open() as f:
        rows = csv.DictReader(f)
        names = [
            r["title"] + " — " + r["artist_name"] for r in (next(rows), next(rows))
        ]
    at = AppTest.from_file("../app/app.py", default_timeout=120).run()
    at.selectbox(key="demo_mode").set_value("Cold start").run()
    at.button(key="rescue").click().run()
    assert not at.exception and len(at.session_state["rescue_result"][2]) == 10
    at.toggle(key="no_history").set_value(True).run()
    at.button(key="rescue").click().run()
    assert all(
        reason == "popularity" for _, reason, _ in at.session_state["rescue_result"][2]
    )
    at.selectbox(key="demo_mode").set_value("Sprint cascade").run()
    at.text_input(key="a_query").set_value(names[0])
    at.text_input(key="d_query").set_value(names[1]).run()
    for policy in ("mmr", "switch", "debias_mmr", "capped", "logistic_mmr"):
        at.selectbox(key="sprint_policy").set_value(policy).run()
        at.button(key="sprint_generate").click().run()
        assert not at.exception and not at.error
        result = at.session_state["sprint_result"][1]
        assert result["policy"] == policy and len(result["slate"]) == 5
        for row in result["slate"]:
            assert len(set(row["path"])) == 4
            for ev in row["evidence"]:
                assert np.isfinite(ev["score"]) and ev["routes"]
                if ev["parts"] is not None:
                    assert np.isclose(sum(ev["parts"]), ev["score"])

    def fail(*args):
        raise ValueError("test error")

    monkeypatch.setattr(ui, "demo_resource", fail)
    at.button(key="sprint_generate").click().run()
    assert not at.exception and at.warning and "sprint_result" not in at.session_state


def test_evidence_join_rejects_partial_graph(tmp_path):
    from deployment.sprint.evidence import HISTORY, read, validate_graph

    snap = read(HISTORY / "graph_export_v1" / "manifest.json")
    for mode in ("synthetic", "warm"):

        def write(k, v, mode=mode):
            (tmp_path / f"{mode}-{k}.json").write_text(json.dumps(v))

        write("load", {"submitted": True})
        write("stage", {"verified_staged_objects": 9})
        write(
            "verify",
            {
                "vertices": snap["vertices"] if mode == "warm" else {"a": 7},
                "edges": snap["edges"] if mode == "warm" else {"b": 8},
                "path_checks": 3,
                "direct_and_aa_matches": 6 if mode == "warm" else 1,
                "loader": {
                    "status": "LOAD_COMPLETED",
                    "parsingErrors": 0,
                    "insertErrors": 0,
                    "datatypeMismatchErrors": 0,
                },
            },
        )
    write("benchmark", {"plan": "digest", "matched": 900, "request_ms": [2.0] * 900})
    assert (
        validate_graph(tmp_path, {"graph_plan": "digest"})["development"][
            "two_request_sum_ms"
        ]["p95"]
        == 4.0
    )
    with pytest.raises(ValueError):
        validate_graph(tmp_path, {"graph_plan": "other"})
    write("benchmark", {"plan": "digest", "matched": 899, "request_ms": [2.0] * 899})
    with pytest.raises(ValueError):
        validate_graph(tmp_path, {"graph_plan": "digest"})
