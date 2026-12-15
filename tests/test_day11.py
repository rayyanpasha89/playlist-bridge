"""No AWS credentials, network, private model or evaluation labels required."""

import csv
import json
import math
from uuid import uuid4

import numpy as np
import pytest

from deployment.day11 import audit, catalog, graph, search, tournament, workbench
from verify_day11 import parse, verify_search


def test_chronology():
    audit.check_boundaries([[1, 2], [3, 4], [5]])
    for dates in ([[1, 2], [2], [3]], [[1], [3, 6], [5, 7]]):
        with pytest.raises(ValueError):
            audit.check_boundaries(dates)


def test_mapping_and_text():
    config = search.mapping()
    search.validate_mapping(config)
    config["mappings"]["properties"]["embedding"]["dimension"] = 64
    with pytest.raises(ValueError):
        search.validate_mapping(config)
    for variant, n in zip("ABCD", [2, 3, 4, 4]):
        q = search.lexical("  Café   Ａ ", variant, excluded=["left", "right"])[
            "query"
        ]["bool"]
        clause = q["should"][0]["multi_match"]
        assert clause["query"] == "Café A" and len(clause["fields"]) == n
        assert q["must_not"] == [{"ids": {"values": ["left", "right"]}}]
    assert len(q["should"]) == 3
    tiny = np.eye(1, 128)[0] * 0.001
    assert search.vector(tiny)["query"]["knn"]["embedding"]["vector"] == tiny.tolist()


@pytest.mark.parametrize(
    "bad",
    [
        None,
        [],
        [0.0] * 128,
        [1.0] * 128,
        [math.nan] * 128,
        [math.inf] * 128,
        [0.0] * 127,
    ],
)
def test_vectors(bad):
    with pytest.raises(ValueError):
        search.vector(bad)


def test_bulk_shape_and_cold_leakage():
    docs = list(catalog.documents("synthetic"))
    groups = list(search.batches(docs, limit=3))
    assert list(map(len, groups)) == [3, 1]
    assert all(
        line.endswith(b"\n") and len(line.splitlines()) == 2
        for group in groups
        for line in group.values()
    )
    assert "embedding" not in docs[-1] and "training_popularity" not in docs[-1]
    with pytest.raises(ValueError):
        list(search.batches(docs * 2, limit=1))
    for update in (
        {"embedding": docs[0]["embedding"]},
        {"training_popularity": 0},
        {"artist_name": None},
        {"song_id": ""},
    ):
        with pytest.raises(ValueError):
            list(search.batches([{**docs[-1], **update}]))


def test_partial_retry_and_private_failure(monkeypatch):
    calls = []
    monkeypatch.setattr(search, "sleep", lambda s: None)

    def call(method, path, body):
        calls.append(body)
        ids = list(body.decode())
        statuses = [201, 429, 400] if len(ids) > 1 else [201]
        return 200, {
            "items": [{"index": {"_id": i, "status": s}} for i, s in zip(ids, statuses)]
        }

    with pytest.raises(search.BulkFailure) as caught:
        search.send_batch(call, {"a": b"a", "b": b"b", "c": b"c"})
    assert calls == [b"abc", b"b"] and caught.value.failed == {"c": 400}
    with pytest.raises(search.BulkFailure):
        search.send_batch(lambda *args: (503, {}), {"a": b"a"})
    with pytest.raises(ValueError):
        search.send_batch(lambda *args: (200, {"items": []}), {"a": b"a"})


def test_mock_index_roundtrip(monkeypatch):
    client = search.Search("synthetic", write=True)
    docs = {}
    calls = []

    def call(method, path="", body=None):
        calls.append((method, path))
        if method == "PUT":
            search.validate_mapping(json.loads(body))
            return 200, {"acknowledged": True}
        if path == "":
            return 200, {client.index: search.mapping()}
        if path == "/_count":
            if body:
                query = json.loads(body)["query"]
                if "bool" in query:
                    fields = {
                        k: v
                        for item in query["bool"]["filter"]
                        for k, v in item["term"].items()
                    }
                    return 200, {
                        "count": sum(
                            fields.items() <= row.items() for row in docs.values()
                        )
                    }
                assert query["term"]["embedding_available"]
                return 200, {
                    "count": sum(d["embedding_available"] for d in docs.values())
                }
            return 200, {"count": len(docs)}
        if path == "/_bulk":
            lines = body.splitlines()
            for meta, doc in zip(lines[::2], lines[1::2]):
                docs[json.loads(meta)["index"]["_id"]] = json.loads(doc)
            return 200, {"items": [{"index": {"_id": i, "status": 201}} for i in docs]}
        if path == "/_search":
            query = json.loads(body)["query"]
            if "knn" in query:
                body = query["knn"]["embedding"]
                q = body["vector"]
                excluded = (
                    body["filter"]["bool"]["must_not"][0]["ids"]["values"]
                    if "filter" in body
                    else []
                )
                keys = sorted(
                    (k for k in docs if "embedding" in docs[k] and k not in excluded),
                    key=lambda k: -np.dot(q, docs[k]["embedding"]),
                )
            else:
                term = query["bool"]["should"][0]["multi_match"]["query"]
                keys = [k for k, d in docs.items() if term == d["title"]]
            return 200, {
                "took": 1,
                "hits": {"hits": [{"_id": k, "_index": client.index} for k in keys]},
            }
        if path == "/_stats/store":
            return 403, {}
        assert path == "/_refresh"
        return 200, {}

    monkeypatch.setattr(client, "call", call)
    assert client.ingest(catalog.documents("synthetic"), 4)["documents"] == 4
    assert calls[:4] == [
        ("PUT", ""),
        ("GET", ""),
        ("GET", "/_count"),
        ("POST", "/_bulk"),
    ]
    assert (
        verify_search(client, "synthetic", None, None)["queries"]["vector"][
            "ann_recall"
        ]
        == 1
    )
    with pytest.raises(ValueError):
        client.inspect(3)
    docs["demo0"]["representation_version"] = "stale"
    with pytest.raises(ValueError, match="representation drift"):
        verify_search(client, "synthetic", None, None)


def test_disabled(monkeypatch):
    monkeypatch.delenv("PB_APPROVE", raising=False)
    monkeypatch.setenv("PB_SEARCH_PREFIX", "fixture")
    monkeypatch.setenv("PB_RUN", "unit")
    monkeypatch.setenv("OPENSEARCH_ENDPOINT", "invalid")
    with pytest.raises(ValueError):
        search.Search("warm", True, True)
    with pytest.raises(ValueError):
        search.Search("synthetic").call("PUT")
    assert parse([]).mode == "offline"
    with pytest.raises(SystemExit):
        parse(["--offline", "--ingest"])
    for value in ("", "x'", "X.", "A/B"):
        with pytest.raises(ValueError):
            workbench.scope_name(value, "run")


@pytest.mark.parametrize(
    "field,bad",
    [
        (0, "pb1:e:NEXT_TRACK:1"),
        (1, "pb1:u:000000"),
        (2, "pb1:t:999999"),
        (4, "NaN"),
        (4, "-1"),
        (4, "1.5"),
    ],
)
def test_graph_rejects(tmp_path, field, bad):
    source = tmp_path / "original"
    graph.synthetic(source)
    path = source / "e_NEXT_TRACK.csv"
    with path.open() as f:
        rows = list(csv.reader(f))
    rows[1][field] = bad
    with path.open("w") as f:
        csv.writer(f).writerows(rows)
    with pytest.raises(ValueError):
        graph.convert(source, tmp_path / "new", "LOCAL_test")


def test_scope_conversion_and_mock_gremlin(tmp_path):
    root = tmp_path / "stage"
    manifest = graph.stage(root, "LOCAL", "test")
    with pytest.raises(FileExistsError):
        graph.stage(root, "LOCAL", "test")
    assert len(manifest["files"]) == 9
    for p in (root / "csv").glob("*.csv"):
        with p.open() as f:
            for row in csv.DictReader(f):
                for field in ("~id", "~from", "~to"):
                    if field in row:
                        assert (
                            row[field].startswith("LOCAL_") and "_test_" in row[field]
                        )

    def query(q):
        assert ".has('pb_scope','LOCAL_test')" in q and "drop(" not in q
        if q.startswith(("g.V()", "g.E()")):
            counts = manifest["edges" if q.startswith("g.E") else "vertices"]
            return [counts if "groupCount" in q else sum(counts.values())]
        assert ".limit(" in q
        user = "LOCAL_U_test_000000"
        items = ["LOCAL_T_test_000000", "LOCAL_T_test_000001"]
        if ".path()" in q:
            relation = next(label for label in manifest["edges"] if label in q)
            kind = {"NEXT_TRACK": "T", "HAS_TAG": "G", "PERFORMED_BY": "A"}[relation]
            return [
                {
                    "objects": [
                        items[0],
                        f"LOCAL_E_test_{relation}_0",
                        f"LOCAL_{kind}_test_000001",
                    ]
                }
            ]
        if ".project('node'" in q:
            return [{"node": items[1], "w": 1}]
        if ".project('user'" in q:
            return [{"user": user, "items": items}]
        return [user]

    result = workbench.verify_graph(query, manifest)
    assert result["path_checks"] == 3 and result["direct_and_aa_matches"] == 1
    with pytest.raises(ValueError):
        workbench.verify_graph(lambda q: [{}], manifest)


def test_staging_and_restart(tmp_path):
    manifest = graph.stage(tmp_path / "g", "LOCAL", "run")
    objects = {}

    class S3:
        def list_objects_v2(self, **kwargs):
            return {"Contents": [{"Key": k} for k in objects]}

        def put_object(self, **kwargs):
            assert kwargs["IfNoneMatch"] == "*" and kwargs["Key"] not in objects
            objects[kwargs["Key"]] = {
                "ChecksumSHA256": kwargs["ChecksumSHA256"],
                "ContentLength": len(kwargs["Body"].read()),
            }

        def head_object(self, **kwargs):
            return objects[kwargs["Key"]]

    s3 = S3()
    workbench.stage_objects(s3, "fixture", "assigned/", manifest, tmp_path / "g")
    workbench.stage_objects(s3, "fixture", "assigned/", manifest)
    assert len(objects) == 9
    objects["other"] = {}
    with pytest.raises(ValueError):
        workbench.stage_objects(s3, "fixture", "assigned/", manifest)


def test_loader(monkeypatch):
    source = "s3://fixture/run/csv/"
    role = "arn:aws:iam::" + "0" * 12 + ":role/fixture"
    payload = workbench.loader_request("fixture", "run/csv/", role, "ap-south-1")
    assert payload["source"] == source and payload["failOnError"] == "TRUE"
    status = {
        "fullUri": source,
        "status": "LOAD_COMPLETED",
        "parsingErrors": 0,
        "datatypeMismatchErrors": 0,
        "insertErrors": 0,
        "totalRecords": 15,
    }

    def read(path):
        assert path.startswith("loader/") and "errors=true" in path
        return {"payload": {"overallStatus": status}}

    load = str(uuid4())
    assert workbench.monitor(read, load, source)["records"] == 15
    with pytest.raises(ValueError):
        workbench.monitor(read, load, "other")
    status["insertErrors"] = 1
    with pytest.raises(ValueError):
        workbench.monitor(read, load, source)
    status.update(insertErrors=0, status="LOAD_IN_PROGRESS")
    with pytest.raises(TimeoutError):
        workbench.monitor(read, load, source, 1)


def test_metric_denominators():
    rows = [[[2, 3], [4]], [[1], [5]]]
    labels = np.asarray([[3, 4], [-1, 2]])
    m = tournament.summarize(rows, labels, 10, [1.0, 2.0])
    assert m["10"]["recall"] == 0.5 and m["10"]["precision"] == 0.05
    assert m["10"]["joint_hits"] == 1 and m["10"]["cold_hits"] == 0
    assert m["10"]["underfilled_slots"] == 4 and m["mrr"] == 0.375
    assert tournament.compare({"a": rows, "b": rows}, labels)["exclusive_hits500"] == {
        "a": 0,
        "b": 0,
    }


def test_approved_version_and_safe_routes(monkeypatch):
    from types import SimpleNamespace

    client = search.Search("synthetic", write=True)
    info = {"version": {"distribution": "opensearch", "number": "2.19.0"}}

    def root(url, **kwargs):
        assert (
            url.startswith("http://127.0.0.1:")
            and url.endswith("/")
            and not kwargs["allow_redirects"]
        )
        return SimpleNamespace(status_code=200, json=lambda: info)

    monkeypatch.setattr(client.session, "get", root)
    assert client.version() == {"major": 2, "minor": 19, "patch": 0}
    info["version"]["number"] = "2.8.9"
    with pytest.raises(ValueError):
        client.version()
    with pytest.raises(ValueError):
        client.call("DELETE")


def test_approval_scope(monkeypatch):
    manifest = {"mode": "warm", "scope": "FIX_run"}
    values = {
        "PB_RUN": "run",
        "PB_GRAPH_PREFIX": "FIX",
        "PB_S3_PREFIX": "demo",
        "PB_BUCKET": "fixture",
        "AWS_REGION": "ap-south-1",
        "PB_APPROVE": "load/warm/FIX_run/demo",
        "PB_IN_VPC": "yes",
    }
    for k, v in values.items():
        monkeypatch.setenv(k, v)
    assert workbench.settings(manifest, "load") == (
        "fixture",
        "demo/playlist-bridge/run/csv/",
    )
    for key in ("PB_GRAPH_PREFIX", "PB_S3_PREFIX", "PB_IN_VPC", "PB_RUN", "PB_APPROVE"):
        monkeypatch.setenv(key, "invalid")
        with pytest.raises(ValueError):
            workbench.settings(manifest, "load")
        monkeypatch.setenv(key, values[key])
    with pytest.raises(ValueError):
        workbench.settings(manifest, "stage")


def test_notebook_offline(tmp_path, monkeypatch, capsys):
    from pathlib import Path

    source = Path(workbench.__file__).read_text().split("if __name__")[0].strip()
    notebook = json.loads(Path("notebooks/Day11_Neptune_Workbench.ipynb").read_text())
    monkeypatch.chdir(tmp_path)
    monkeypatch.delenv("PB_APPROVE", raising=False)
    monkeypatch.setenv("PB_RUN", "example")
    monkeypatch.setenv("PB_GRAPH_PREFIX", "FIX")
    monkeypatch.setenv("PB_CATALOG", "synthetic")
    code = ["".join(c["source"]) for c in notebook["cells"] if c["cell_type"] == "code"]
    assert code[0].strip() == source
    state = {}
    for cell in code:
        exec(compile(cell, "workbench", "exec"), state)  # noqa: S102 - exercise the reviewed notebook offline
    assert capsys.readouterr().out.count("PENDING") == 3
    root = tmp_path / "pb-example"
    expected = graph.stage(tmp_path / "original", "FIX", "example")
    real = json.loads((root / "manifest.json").read_text())
    assert sorted(real["files"], key=lambda x: x["name"]) == sorted(
        expected["files"], key=lambda x: x["name"]
    )
    assert real["fixtures"] == expected["fixtures"]
    state["prepare"]()
    real["files"][0]["bytes"] += 1
    (root / "manifest.json").write_text(json.dumps(real))
    with pytest.raises(ValueError, match="Unexpected synthetic"):
        state["prepare"]()


def test_loopback_http_transport(monkeypatch):
    from http.server import BaseHTTPRequestHandler, HTTPServer
    from threading import Thread

    class Handler(BaseHTTPRequestHandler):
        def do_POST(self):
            assert self.path == "/pb_local_day11_v1_synthetic/_search"
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            assert "knn" in body["query"]
            self.send_response(200)
            self.end_headers()
            self.wfile.write(
                b'{"took":1,"hits":{"hits":[{"_id":"demo0","_index":"pb_local_day11_v1_synthetic"}]}}'
            )

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = Thread(target=server.handle_request, daemon=True)
        server.timeout = 5
        thread.start()
        monkeypatch.setenv("PB_LOCAL_PORT", str(server.server_port))
        ids, timing = search.Search("synthetic").search(
            search.vector(np.eye(1, 128)[0])
        )
        thread.join()
    assert ids == ["demo0"] and timing["server_ms"] == 1


def test_public_git_guardrails():
    import subprocess

    paths = [
        "key.pem",
        "key.key",
        "x/.env",
        "x/.env.local",
        "credentials.csv",
        "data/raw/x",
        "x.zip",
        "private.pt",
        "artifacts/day11/x",
        "x.private",
        "x.ndjson",
    ]
    ignored = subprocess.check_output(
        ["git", "check-ignore", "--no-index", *paths], text=True
    ).splitlines()
    assert ignored == paths
    # Gitignore has no size threshold. Apply the classroom limit to staged blobs as well.
    entries = subprocess.check_output(
        ["git", "diff", "--cached", "--name-only", "--diff-filter=AM", "-z"]
    ).split(b"\0")
    for path in filter(None, entries):
        assert (
            int(subprocess.check_output(["git", "cat-file", "-s", b":" + path]))
            <= 50_000_000
        )


def test_loader_receipt_and_ambiguous_timeout(tmp_path, monkeypatch):
    import hashlib
    import sys
    from types import SimpleNamespace

    root = tmp_path / "request"
    graph.stage(root, "FIX", "unit")
    digest = hashlib.sha256((root / "manifest.json").read_bytes()).hexdigest()
    for name, val in {
        "PB_RUN": "unit",
        "PB_GRAPH_PREFIX": "FIX",
        "PB_S3_PREFIX": "demo",
        "PB_BUCKET": "fixture",
        "AWS_REGION": "ap-south-1",
        "PB_APPROVE": "load/synthetic/FIX_unit/demo",
        "PB_IN_VPC": "yes",
        "PB_LOADER_ROLE": "arn:aws:iam::" + "0" * 12 + ":role/fixture",
        "PB_MANIFEST_SHA256": digest,
    }.items():
        monkeypatch.setenv(name, val)
    monkeypatch.setitem(
        sys.modules, "boto3", SimpleNamespace(client=lambda *a, **k: None)
    )
    monkeypatch.setattr(workbench, "stage_objects", lambda *args: None)
    monkeypatch.setattr(workbench, "gremlin", lambda q: [0])
    attempts = []

    def submit(path, body):
        attempts.append(body)
        raise TimeoutError()

    with pytest.raises(TimeoutError):
        workbench.execute("load", root, submit)
    with pytest.raises(FileExistsError):
        workbench.execute("load", root, submit)
    assert len(attempts) == 1
    monkeypatch.setenv("PB_MANIFEST_SHA256", "wrong")
    with pytest.raises(ValueError, match="checksum"):
        workbench.execute("load", root, submit)


def test_unexpected_versions_and_keys():
    doc = next(catalog.documents("synthetic"))
    for key in (
        "track_id",
        "artist_id",
        "catalog_version",
        "representation_version",
        "year",
    ):
        with pytest.raises(ValueError):
            list(search.batches([{**doc, key: ""}]))


def test_bulk_keeps_prior_failure(monkeypatch):
    monkeypatch.setattr(search, "sleep", lambda _: None)
    replies = iter(
        [
            (
                200,
                {
                    "items": [
                        {"index": {"_id": "a", "status": 400}},
                        {"index": {"_id": "b", "status": 429}},
                    ]
                },
            ),
            (403, {}),
        ]
    )
    with pytest.raises(search.BulkFailure) as exc:
        search.send_batch(lambda *args: next(replies), {"a": b"a", "b": b"b"})
    assert exc.value.failed == {"a": 400, "b": 403}


def test_search_response_scope(monkeypatch):
    from types import SimpleNamespace

    client = search.Search("synthetic", write=True)
    hit = {"_index": "wrong", "_id": "demo0"}
    response = SimpleNamespace(
        status_code=200,
        json=lambda: {"hits": {"hits": [hit]}, "items": [{"index": hit}], "took": 2},
    )
    monkeypatch.setattr(client.session, "request", lambda *a, **kw: response)
    with pytest.raises(ValueError, match="search index"):
        client.search(search.lexical("orchid"))
    with pytest.raises(ValueError, match="bulk response index"):
        client.call("POST", "/_bulk", b"")


def test_graph_benchmark_requires_verified_receipt(tmp_path, monkeypatch):
    import hashlib

    raw = json.dumps({"mode": "warm", "scope": "FIX_unit"}).encode()
    digest = hashlib.sha256(raw).hexdigest()
    (tmp_path / "manifest.json").write_bytes(raw)
    (tmp_path / "load.private").write_text(
        json.dumps({"manifest": digest, "id": str(uuid4())})
    )
    for k, v in {
        "PB_RUN": "unit",
        "PB_GRAPH_PREFIX": "FIX",
        "PB_S3_PREFIX": "demo",
        "PB_BUCKET": "fixture",
        "AWS_REGION": "ap-south-1",
        "PB_IN_VPC": "yes",
        "PB_APPROVE": "verify/warm/FIX_unit/demo",
        "PB_GRAPH_BENCHMARK": "FIX_unit",
        "PB_MANIFEST_SHA256": digest,
        "NEPTUNE_ENDPOINT": "dummy",
    }.items():
        monkeypatch.setenv(k, v)
    monkeypatch.setattr(workbench, "monitor", lambda *args: {})
    monkeypatch.setattr(workbench, "gremlin", lambda q: [{}])
    with pytest.raises(KeyError):
        workbench.execute("verify", tmp_path)
    assert not (tmp_path / "verified.private").exists()
    monkeypatch.setattr(workbench, "verify_graph", lambda q, m: {"path_checks": 3})
    assert workbench.execute("verify", tmp_path)["path_checks"] == 3
    assert workbench.benchmark_scope(tmp_path) == "FIX_unit"
    monkeypatch.setenv("NEPTUNE_ENDPOINT", "changed")
    with pytest.raises(ValueError, match="matching graph"):
        workbench.benchmark_scope(tmp_path)


def test_cloud_version_only_requires_host_and_cannot_query(monkeypatch):
    from types import SimpleNamespace

    host = "fixture.ap-south-1.es." + "amazonaws.com"
    for name in ("PB_SEARCH_PREFIX", "PB_RUN"):
        monkeypatch.delenv(name, raising=False)
    for name, value in {
        "OPENSEARCH_ENDPOINT": host,
        "OPENSEARCH_USERNAME": "demo",
        "OPENSEARCH_PASSWORD": "demo",
        "PB_APPROVE": "version/" + host,
    }.items():
        monkeypatch.setenv(name, value)
    client = search.Search("synthetic", cloud=True, version_only=True)
    calls = []

    def get(url, **kwargs):
        calls.append(url)
        assert not kwargs["allow_redirects"]
        return SimpleNamespace(
            status_code=200,
            json=lambda: {
                "version": {"number": "2.19.0", "distribution": "opensearch"}
            },
        )

    monkeypatch.setattr(client.session, "get", get)
    assert client.version()["minor"] == 19
    for method, route in (
        ("GET", ""),
        ("GET", "/_count"),
        ("POST", "/_search"),
        ("POST", "/_bulk"),
    ):
        with pytest.raises(ValueError, match="cannot access"):
            client.call(method, route)
    assert calls == ["https://" + host + "/"]
    with pytest.raises(ValueError, match="read-only"):
        search.Search("synthetic", cloud=True, version_only=True, write=True)
    monkeypatch.setenv("PB_SEARCH_PREFIX", "fixture")
    monkeypatch.setenv("PB_RUN", "unit")
    with pytest.raises(ValueError, match="disabled"):
        search.Search("synthetic", cloud=True, write=True)
    monkeypatch.setenv("PB_APPROVE", "version/wrong")
    with pytest.raises(ValueError, match="disabled"):
        search.Search("synthetic", cloud=True, version_only=True)
