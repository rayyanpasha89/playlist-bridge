"""No real account, receipt, service or network is used in these checks."""

import json
from types import SimpleNamespace

import pytest

from deployment.sprint import classroom_check as check


def test_saved_proof_and_closed_classroom(monkeypatch, capsys):
    def forbidden(*args, **kwargs):
        pytest.fail("A closed classroom cannot start a service check")

    monkeypatch.setattr(check, "classroom_open", lambda: False)
    monkeypatch.setattr(check, "WindowedSearch", forbidden)
    monkeypatch.setattr(check, "benchmark_scope", forbidden)
    assert check.main([]) == 0
    assert json.loads(capsys.readouterr().out) == {
        "source": "saved",
        "documents_with_vectors": 85051,
        "vertices": 175722,
        "edges": 2868316,
        "matched_neighborhoods": 900,
    }
    assert check.main(["--window"]) == 2
    for args in (["--search"], ["--graph", "unused"]):
        assert check.main(args) == 2
        assert "closed" in capsys.readouterr().out


def test_search_rechecks_time_and_blocks_writes(monkeypatch):
    client = check.WindowedSearch("warm")
    monkeypatch.setattr(check, "classroom_open", lambda: False)
    with pytest.raises(ValueError, match="Outside"):
        client.version()
    with pytest.raises(ValueError, match="Outside"):
        client.call("GET", "/_count")
    monkeypatch.setattr(check, "classroom_open", lambda: True)
    for action in (("PUT", ""), ("POST", "/_bulk"), ("GET", "/_stats/store")):
        with pytest.raises(ValueError, match="Read-only"):
            client.call(*action)


def test_scoped_search_redaction_and_partial_failures(monkeypatch, capsys):
    monkeypatch.setattr(check, "classroom_open", lambda: True)
    response = {"count": 85051, "_shards": {"failed": 0}}
    closed = []

    def count(method, path, body):
        assert (method, path) == ("POST", "/_count")
        assert body["query"]["bool"]["filter"] == [
            {"exists": {"field": "embedding"}},
            {"term": {"embedding_available": True}},
            {"term": {"cold_start": False}},
        ]
        return response

    client = SimpleNamespace(
        checked=count, session=SimpleNamespace(close=lambda: closed.append(True))
    )
    monkeypatch.setattr(check, "WindowedSearch", lambda *a, **kw: client)
    monkeypatch.setattr(check, "frozen_service", lambda device: None)
    view = {
        "count": 85051,
        "index": "sensitive",
        "lexical": ["hidden"] * 5,
        "neural": ["hidden"] * 5,
    }
    monkeypatch.setattr(check, "probe", lambda *args: view)
    assert check.main(["--search"]) == 0
    result = json.loads(capsys.readouterr().out)
    assert set(result) == {
        "source",
        "documents",
        "vectors",
        "bm25_hits",
        "vector_hits",
        "completed_ist",
    }
    assert result["source"] == "live OpenSearch" and "hidden" not in str(result)
    response["_shards"]["failed"] = 1
    assert check.main(["--search"]) == 1
    response["_shards"]["failed"] = 0
    response["count"] -= 1
    assert check.main(["--search"]) == 1
    response["count"] += 1
    view["neural"].pop()
    assert check.main(["--search"]) == 1

    def denied(*args):
        raise OSError("sensitive data")

    monkeypatch.setattr(check, "probe", denied)
    assert check.main(["--search"]) == 1
    assert "sensitive" not in capsys.readouterr().out
    assert len(closed) == 5


def test_neptune_requires_approval_and_all_three_scoped_branches(
    tmp_path, monkeypatch, capsys
):
    scope = "TEST_lab"
    manifest = {
        "mode": "warm",
        "scope": scope,
        "fixtures": [{"anchor": "pb1:t:000000"}],
    }
    monkeypatch.setattr(check, "classroom_open", lambda: True)
    monkeypatch.setattr(check, "benchmark_scope", lambda root: scope)
    monkeypatch.setattr(check, "approved_manifest", lambda root: (manifest, "fixture"))
    monkeypatch.delenv("PB_APPROVE", raising=False)
    calls = []
    counts = {"NEXT_TRACK": 3, "PERFORMED_BY": 1, "HAS_TAG": 3}

    def query(q):
        calls.append(q)
        return [counts]

    monkeypatch.setattr(check, "gremlin", query)
    with pytest.raises(ValueError, match="approval"):
        check.graph_check(tmp_path)
    assert not calls
    monkeypatch.setenv("PB_APPROVE", "graph-read/" + scope)
    assert check.main(["--graph", str(tmp_path)]) == 0
    result = capsys.readouterr().out
    assert scope not in result and json.loads(result)["bounded_links"] == 7
    (cmd,) = calls
    assert cmd.count(".has('pb_scope','TEST_lab')") == 5
    assert cmd.count(".limit(3)") == 2 and cmd.count(".limit(1)") == 1
    assert cmd.endswith(".groupCount().by(label())") and "g.E()" not in cmd
    counts["NEXT_TRACK"] = 2
    assert check.main(["--graph", str(tmp_path)]) == 1
    assert "live Neptune" not in capsys.readouterr().out
    with pytest.raises(ValueError):
        check.bounded_counts(scope, "invalid-input")
