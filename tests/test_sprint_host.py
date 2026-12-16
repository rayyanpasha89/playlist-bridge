"""Joint profile tests. No network, live credentials, raw archive or protected data."""

import json
import os
import subprocess
from types import SimpleNamespace

import numpy as np
import pytest
from scipy.sparse import csr_matrix

from data_pipeline.aotm import file_hash
from deployment.day11 import workbench
from deployment.day11.search import Search, mapping
from deployment.sprint import host, latency, serve


def test_joint_launcher_requires_explicit_scope():
    result = subprocess.run(
        ["bash", "scripts/sprint_demo.sh", "joint"],
        env={"PATH": os.environ["PATH"]},
        check=False,
        capture_output=True,
        text=True,
        timeout=3,
    )
    assert result.returncode and "PB_DEMO_GRAPH_ROOT" in result.stderr


def configure(root, monkeypatch):
    scope = "FIX_graph"
    index = "fixture_playlist_bridge_v1_warm_search"
    (root / "manifest.json").write_text(json.dumps({"mode": "warm", "scope": scope}))
    sha = file_hash(root / "manifest.json")
    env = {
        "PB_GRAPH_PREFIX": "FIX",
        "PB_RUN": "graph",
        "PB_SEARCH_RUN": "search",
        "PB_S3_PREFIX": "fixture",
        "PB_SEARCH_PREFIX": "fixture",
        "PB_IN_VPC": "yes",
        "AWS_REGION": "ap-south-1",
        "PB_BUCKET": "fixture",
        "NEPTUNE_ENDPOINT": "dummy",
        "PB_GRAPH_BENCHMARK": scope,
        "PB_MANIFEST_SHA256": sha,
        "PB_SEARCH_BENCHMARK": index,
        "PB_APPROVE": "search/" + index,
        "OPENSEARCH_ENDPOINT": "fixture.ap-south-1.es.amazonaws.com",
        "OPENSEARCH_USERNAME": "fixture",
        "OPENSEARCH_PASSWORD": "fixture",
    }
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    job = {"manifest": sha, "id": "fixture"}
    (root / "load.private").write_text(json.dumps(job))
    (root / "verified.private").write_text(workbench.verification_key(sha, job))
    return scope, index


def test_separate_search_run_is_read_only(monkeypatch, tmp_path):
    _, index = configure(tmp_path, monkeypatch)
    assert Search("warm", cloud=True, search_run="search").index == index
    with pytest.raises(ValueError, match="Unapproved"):
        Search("warm", cloud=True, search_run="graph")
    with pytest.raises(ValueError, match="read-only"):
        Search("warm", cloud=True, write=True, search_run="search")
    monkeypatch.setenv("PB_APPROVE", "index/" + index)
    with pytest.raises(ValueError, match="disabled"):
        Search("warm", cloud=True, search_run="search")


def test_graph_rejects_weight_drift_duplicates_and_omissions(monkeypatch):
    edges = csr_matrix(([3, 2], ([0, 3], [2, 1])), shape=(4, 4))
    demo = serve.Demo.__new__(serve.Demo)
    demo.s = SimpleNamespace(c=SimpleNamespace(edges=edges))
    demo.scope = "FIX_graph"
    demo.backward = edges.T.tocsr()

    def read(query):
        i, w = (2, 3) if ".outE(" in query else (3, 2)
        return [{"node": workbench.graph_id(demo.scope, f"pb1:t:{i:06d}"), "w": w}]

    monkeypatch.setattr(serve, "gremlin", read)
    assert demo.graph(0, 1) == [[2], [3]]
    for rows in ([], [(2, 2)], [(2, 3), (2, 3)], [(8, 3)]):
        monkeypatch.setattr(serve, "neighbours", lambda *args, rows=rows: rows)
        with pytest.raises(ValueError, match="mismatch"):
            demo.graph(0, 1)


def test_profile_keeps_first_failure_and_redacts():
    class Demo:
        documents = [""] * 2500
        n = 0

        def request(self, a, d):
            self.n += 1
            if self.n == 1:
                raise RuntimeError("private diagnostic")
            return {
                "slate": [{"path": [a, 3000, i, d]} for i in range(4000, 4005)],
                "total_ms": 1.0,
            }

    cold = SimpleNamespace(route=lambda *_: [(0, "popularity", 1.0)] * 10)
    result = latency.measure(Demo(), cold)
    assert result["first"] is None and result["warm_successes"] == 200
    assert result["caller_p95_under_150ms"] is None
    assert result["failure_rate"] == 1 / 201 and "private diagnostic" not in str(result)
    errors = latency.measure(SimpleNamespace(request=lambda *args: {"slate": []}), cold)
    assert len(errors["errors"]) == errors["attempts"] == 3 and not errors["warm"]


@pytest.mark.skipif(
    os.getenv("PLAYLIST_BRIDGE_UI_REAL") != "1", reason="Needs verified private bundle"
)
def test_cpu_application_and_joint_fallback(tmp_path, monkeypatch):
    import requests
    from streamlit.testing.v1 import AppTest

    from deployment.sprint import telemetry, ui
    from retrieval import application

    def forbidden(*args, **kwargs):
        pytest.fail("Unexpected network, raw archive or cold catalog")

    monkeypatch.setattr(application, "get_archive", forbidden)
    monkeypatch.setattr(ui, "example", forbidden)
    monkeypatch.setattr(requests.Session, "request", forbidden)
    monkeypatch.setattr(workbench, "request", forbidden)
    monkeypatch.setattr(telemetry, "LOG", tmp_path / "events.jsonl")
    scope, index = configure(tmp_path, monkeypatch)
    monkeypatch.setenv("PB_DEMO_GRAPH_ROOT", str(tmp_path))
    monkeypatch.setenv("PB_BUNDLE_ONLY", "yes")
    monkeypatch.setenv("PB_DEMO_LIVE", "yes")
    at = AppTest.from_file("../app/app.py", default_timeout=90).run()
    assert not at.exception and not at.error
    assert "Quality experiment" not in at.selectbox(key="demo_mode").options
    # Independent CPU load provides catalog and fixture rows.
    app = host.application()
    assert app.device == "cpu" and not app.service.c.validation
    indices = [0, 1]
    titles = [app.labels[i] for i in indices]
    calls = []

    def mock_call(self, method, path="", body=None):
        assert not self.write and self.index == index
        if (method, path) == ("GET", ""):
            return 200, {index: mapping()}
        if (method, path) == ("GET", "/_count"):
            return 200, {"count": app.service.n}
        assert (method, path) == ("POST", "/_search")
        assert isinstance(body, (str, bytes, bytearray))
        query = json.loads(body)["query"]
        calls.append("ann" if "knn" in query else "bm25")
        excluded = (query["knn"]["embedding"]["filter"] if "knn" in query else query)[
            "bool"
        ]["must_not"][0]["ids"]["values"]
        ids = [x for x in app.service.c.songs[:150] if x not in excluded]
        return 200, {
            "took": 1,
            "hits": {"hits": [{"_index": index, "_id": x} for x in ids]},
        }

    graph = []

    def gremlin(query):
        assert (
            query.count("has('pb_scope','FIX_graph')") == 3 and ".limit(321)" in query
        )
        reverse = ".inE(" in query
        graph.append(reverse)
        anchor = int(query.split("')")[0].rsplit("_", 1)[1])
        matrix = app.service.c.edges
        row = (matrix.T.tocsr() if reverse else matrix).getrow(anchor)
        return [
            {"node": workbench.graph_id(scope, f"pb1:t:{i:06d}"), "w": int(w)}
            for i, w in zip(row.indices, row.data, strict=True)
        ]

    monkeypatch.setattr(serve, "gremlin", gremlin)
    monkeypatch.setattr(
        Search, "version", lambda self: {"major": 2, "minor": 19, "patch": 0}
    )
    monkeypatch.setattr(Search, "call", mock_call)
    at.selectbox(key="demo_mode").set_value("Sprint cascade").run()
    at.text_input(key="a_query").set_value(titles[0])
    at.text_input(key="d_query").set_value(titles[1]).run()
    at.selectbox(key="sprint_policy").set_value("logistic_mmr").run()
    at.button(key="sprint_generate").click().run()
    assert not at.exception and "sprint_result" in at.session_state
    result = at.session_state["sprint_result"][1]
    assert len(result["slate"]) == 5 and (result["search"], result["graph"]) == (
        "OpenSearch",
        "Neptune",
    )
    assert sorted(calls) == ["ann", "ann", "bm25", "bm25"] and graph == [False, True]
    assert all(
        np.isfinite(ev["score"]) for row in result["slate"] for ev in row["evidence"]
    )
    monkeypatch.setattr(serve, "gremlin", lambda q: [{"node": "invalid", "w": 1}])
    at.button(key="sprint_generate").click().run()
    assert not at.exception and at.warning and "sprint_result" not in at.session_state
    assert len(calls) == 4
    at.selectbox(key="demo_mode").set_value("Cold start").run()
    at.button(key="rescue").click().run()
    assert not at.exception and all(
        x[1] == "popularity" for x in at.session_state["rescue_result"][2]
    )
