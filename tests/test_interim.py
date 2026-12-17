"""Offline smoke tests for instructor review, including failure redaction and scoped traversal."""

from types import SimpleNamespace

import numpy as np
import pytest

from deployment.day11.search import mapping
from deployment.sprint import interim


class Client:
    index = "demo"
    write = False

    def __init__(self):
        self.calls = []

    def version(self):
        return {"major": 2, "minor": 19, "patch": 0}

    def checked(self, method, path="", body=None):
        self.calls.append((method, path))
        if path == "":
            return {"demo": mapping()}
        if path == "/_count":
            return {"count": 85051}
        assert (method, path) == ("POST", "/_search")
        assert isinstance(body, dict)
        assert body["_source"] == ["artist_name", "title"]
        if "knn" in body["query"]:
            assert body["query"]["knn"]["embedding"]["filter"]["bool"]["must_not"][0][
                "ids"
            ]["values"] == ["a", "d"]
        index = len(self.calls) - 3
        return {
            "took": 1,
            "hits": {
                "hits": [
                    {
                        "_index": "demo",
                        "_id": "adb"[index],
                        "_score": 1,
                        "_source": {
                            "title": "Example",
                            "artist_name": "Example",
                            "sensitive": "keep private",
                        },
                    }
                ]
            },
        }


def test_probe_read_only(monkeypatch):
    client = Client()
    monkeypatch.setenv("PB_SEARCH_BENCHMARK", "demo")
    monkeypatch.setattr(
        interim, "queries", lambda *args: np.eye(2, 128, dtype=np.float32)
    )
    service = SimpleNamespace(n=85051, c=SimpleNamespace(songs=["a", "b", "d"]))
    view = interim.probe(client, service, "first", "second")
    assert "keep private" not in str(view) and view["count"] == 85051
    assert (
        client.calls == [("GET", ""), ("GET", "/_count")] + [("POST", "/_search")] * 3
    )
    client.write = True
    with pytest.raises(ValueError, match="scope"):
        interim.probe(client, service, "first", "second")


def test_graph_cells_are_scoped_and_bounded():
    cells = interim.graph_cells("TEST_lab", "pb1:t:000000")
    assert len(cells) == 4
    path = cells["Bounded graph path"]
    for label, limit in (("NEXT_TRACK", 3), ("PERFORMED_BY", 1), ("HAS_TAG", 3)):
        assert f"__.outE('{label}').has('pb_scope','TEST_lab').limit({limit})" in path
    assert path.count("pb_scope") == 5 and path.endswith(
        ".inV().has('pb_scope','TEST_lab').path()"
    )
    for q in cells.values():
        assert q.startswith("%%gremlin\ng.") and ".has('pb_scope','TEST_lab')" in q
        assert all(
            s not in q for s in ("drop(", "addV(", "addE(", "property(", "sideEffect(")
        )
        if "path(" in q:
            assert ".limit(" in q and q.count("pb_scope") >= 3
    with pytest.raises(ValueError):
        interim.graph_cells("TEST_lab", "not-a-key")


def test_offline_walkthrough(monkeypatch):
    from streamlit.testing.v1 import AppTest

    monkeypatch.delenv("PB_REVIEW_LIVE", raising=False)
    page = AppTest.from_file("../app/interim.py", default_timeout=40).run()
    assert not page.exception and page.metric[0].value == "101,343"
    for name, n in [
        ("OpenSearch", 0),
        ("Neptune", 2),
        ("Stage 1", 1),
        ("Stage 2", 1),
        ("New experiments", 1),
    ]:
        page.radio(key="section").set_value(name).run()
        assert not page.exception and not page.error
        assert len(page.dataframe) == n and not page.button


def test_private_workbench_cells_are_hidden_by_default(monkeypatch):
    from streamlit.testing.v1 import AppTest

    from deployment.sprint import review_proof

    monkeypatch.setenv("PB_REVIEW_LIVE", "yes")
    monkeypatch.setattr(review_proof, "classroom_open", lambda: True)
    cells = interim.graph_cells("TEST_lab", "pb1:t:000000")
    monkeypatch.setattr(interim, "graph_demo", lambda: (cells, [4, 3, 1]))
    page = AppTest.from_file("../app/interim.py", default_timeout=30)
    page.query_params["section"] = "Neptune"
    page.run()
    assert not page.exception and not page.code
    page.toggle(key="private_queries").set_value(True).run()
    assert not page.exception and [c.value for c in page.code] == list(cells.values())
    page.toggle(key="private_queries").set_value(False).run()
    assert not page.exception and not page.code
