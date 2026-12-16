"""OpenSearch REST adapter. Only explicit ingestion can create an index."""

import hashlib
import json
import os
import re
from collections import Counter
from time import perf_counter, sleep

import requests

from mlops.bundle import require

from .catalog import DIM, MODEL, MODES, VERSION, checked_vector, normalize

TEXT = ("artist_name", "title", "release", "tags")
FIELDS = {
    "A": dict.fromkeys(TEXT[:2], 1),
    "B": dict.fromkeys(TEXT[:3], 1),
    "C": dict.fromkeys(TEXT, 1),
    "D": dict(zip(TEXT, (3, 4, 1, 1.5))),
}
RETRY = {408, 429, 500, 502, 503, 504}


def mapping():
    props = {
        k: {"type": "keyword"}
        for k in (
            "song_id",
            "track_id",
            "artist_id",
            "catalog_version",
            "representation_version",
        )
    }
    props.update(
        {
            k: {"type": "boolean"}
            for k in ("embedding_available", "metadata_available", "cold_start")
        }
    )
    props.update({k: {"type": "integer"} for k in ("year", "training_popularity")})
    for field in TEXT:
        props[field] = {
            "type": "text",
            "analyzer": "pb_text",
            "similarity": "pb_bm25",
            "fields": {
                "exact": {
                    "type": "keyword",
                    "ignore_above": 256,
                    "normalizer": "pb_exact",
                }
            },
        }
    props["embedding"] = {
        "type": "knn_vector",
        "dimension": DIM,
        "method": {
            "name": "hnsw",
            "engine": "faiss",
            "space_type": "innerproduct",
            "parameters": {"m": 16, "ef_construction": 128},
        },
    }
    filters = ["lowercase", "asciifolding"]
    return {
        "settings": {
            "index": {
                "knn": True,
                "knn.algo_param.ef_search": 1024,
                "number_of_shards": 1,
                "similarity": {"pb_bm25": {"type": "BM25", "k1": 1.2, "b": 0.75}},
                "analysis": {
                    "analyzer": {
                        "pb_text": {
                            "type": "custom",
                            "tokenizer": "standard",
                            "filter": filters,
                        }
                    },
                    "normalizer": {"pb_exact": {"type": "custom", "filter": filters}},
                },
            }
        },
        "mappings": {
            "dynamic": "strict",
            "_meta": {"schema": "playlist-bridge-v1"},
            "properties": props,
        },
    }


def validate_mapping(actual):
    expected = mapping()
    m = actual["mappings"]
    require(
        m["dynamic"] == "strict" and m["_meta"] == expected["mappings"]["_meta"],
        "Mapping version",
    )
    require(
        set(m["properties"]) == set(expected["mappings"]["properties"]), "Field set"
    )

    # The server serializes several index settings and HNSW parameters as strings.
    def contains(actual, expected):
        if isinstance(expected, dict):
            return isinstance(actual, dict) and all(
                k in actual and contains(actual[k], v) for k, v in expected.items()
            )
        if isinstance(expected, (int, float)) and not isinstance(expected, bool):
            return float(actual) == expected
        return str(actual).lower() == str(expected).lower()

    settings = actual["settings"]["index"].copy()
    # Some versions flatten knn.* when the knn boolean occupies the root.
    if "knn.algo_param" in settings:
        settings["knn.algo_param.ef_search"] = settings["knn.algo_param"]["ef_search"]
    require(
        contains(m["properties"], expected["mappings"]["properties"])
        and contains(settings, expected["settings"]["index"]),
        "Index settings or field contract",
    )


def lexical(text, variant="A", size=10, excluded=()):
    fields = FIELDS[variant]
    # Near and far endpoint terms are separate clauses so token duplication does not encode a boost.
    parts = [(text, 1)] if isinstance(text, str) else text
    clauses = []
    for raw, boost in parts:
        term = normalize(raw)
        if not term:
            continue
        clauses.append(
            {
                "multi_match": {
                    "query": term,
                    "type": "most_fields",
                    "fields": [f"{k}^{v}" for k, v in fields.items()],
                    "boost": boost,
                }
            }
        )
        if variant == "D":
            clauses.extend(
                {"term": {k + ".exact": {"value": term, "boost": boost * fields[k]}}}
                for k in ("artist_name", "title")
            )
    require(clauses, "Empty lexical query")
    query = {"should": clauses, "minimum_should_match": 1}
    if excluded:
        query["must_not"] = [{"ids": {"values": list(excluded)}}]
    return {
        "size": size,
        "_source": False,
        "query": {"bool": query},
        "sort": [{"_score": "desc"}, {"song_id": "asc"}],
    }


def vector(q, k=10, excluded=()):
    require(checked_vector(q).shape == (DIM,), "Expected single query")
    body = {"vector": list(map(float, q)), "k": k}
    if excluded:
        body["filter"] = {"bool": {"must_not": [{"ids": {"values": list(excluded)}}]}}
    return {"size": k, "_source": False, "query": {"knn": {"embedding": body}}}


def encode(obj):
    return (
        json.dumps(
            obj, ensure_ascii=False, allow_nan=False, separators=(",", ":")
        ).encode()
        + b"\n"
    )


def batches(stream, limit=250, max_bytes=4_000_000):
    batch = {}
    size = 0
    seen = set()
    props = mapping()["mappings"]["properties"]
    required = {
        "song_id",
        "catalog_version",
        "representation_version",
        "cold_start",
        "metadata_available",
        "embedding_available",
        "tags",
    }
    for doc in stream:
        key = doc["song_id"]
        require(
            isinstance(key, str) and key.strip() and key not in seen,
            "Missing or repeated ID",
        )
        seen.add(key)
        require(required <= doc.keys() <= props.keys(), "Document schema")
        expected_model = (
            "unit-fixture" if doc["catalog_version"] == "synthetic" else MODEL
        )
        require(
            doc["catalog_version"] in ("synthetic", VERSION)
            and doc["representation_version"]
            == ("metadata-only" if doc["cold_start"] else expected_model),
            "Document version mismatch",
        )
        require(
            all(
                isinstance(doc[k], str) and doc[k].strip()
                for k in ("track_id", "artist_id")
                if k in doc
            ),
            "Empty metadata key",
        )
        require(
            "year" not in doc or (type(doc["year"]) is int and 0 < doc["year"] < 2**31),
            "Invalid year",
        )
        require(
            isinstance(doc["tags"], list)
            and all(isinstance(t, str) and t.strip() for t in doc["tags"]),
            "Tag text",
        )
        require(
            all(
                isinstance(doc[k], str) and doc[k].strip()
                for k in TEXT[:-1]
                if k in doc
            ),
            "Text fields",
        )
        require(
            all(
                type(doc[k]) is bool
                for k in ("cold_start", "metadata_available", "embedding_available")
            ),
            "Availability flags",
        )
        require(
            doc["metadata_available"] == ("track_id" in doc) == ("artist_id" in doc),
            "Metadata mask",
        )
        require(
            doc["embedding_available"]
            == ("embedding" in doc)
            == ("training_popularity" in doc)
            == (not doc["cold_start"]),
            "Cold feature leak",
        )
        if doc["embedding_available"]:
            require(
                checked_vector(doc["embedding"]).shape == (DIM,)
                and type(doc["training_popularity"]) is int
                and doc["training_popularity"] > 0,
                "Warm feature",
            )
        line = encode({"index": {"_id": key}}) + encode(doc)
        require(len(line) <= max_bytes, "Oversize document")
        if batch and (len(batch) >= limit or size + len(line) > max_bytes):
            yield batch
            batch = {}
            size = 0
        batch[key] = line
        size += len(line)
    if batch:
        yield batch


def dry_run(stream):
    digest = hashlib.sha256()
    stats = Counter()
    start = perf_counter()
    for batch in batches(stream):
        stats["batches"] += 1
        for key, line in batch.items():
            op, doc = map(json.loads, line.split(b"\n")[:2])
            require(op["index"]["_id"] == doc["song_id"] == key, "NDJSON identity")
            stats["documents"] += 1
            stats["bytes"] += len(line)
            stats["vectors"] += int("embedding" in doc)
            stats["tagged"] += bool(doc["tags"])
            stats["without_text"] += not any(doc.get(k) for k in TEXT)
            digest.update(line)
    seconds = perf_counter() - start
    return {
        **stats,
        "seconds": seconds,
        "documents_per_s": stats["documents"] / seconds,
        "sha256": digest.hexdigest(),
    }


class BulkFailure(RuntimeError):
    def __init__(self, failed):
        # IDs stay in the private retry ledger. Public diagnostics contain status counts only.
        self.failed = failed
        super().__init__(str(dict(Counter(failed.values()))))


def send_batch(call, batch, attempts=4):
    require(attempts >= 1 and batch, "No bulk attempts or items")
    pending = batch
    failed = {}
    for attempt in range(attempts):
        if attempt:
            sleep(0.25 * 2 ** (attempt - 1))
        try:
            status, data = call("POST", "/_bulk", b"".join(pending.values()))
        except (requests.Timeout, requests.ConnectionError):
            status, data = 503, {}
        if status in RETRY:
            if attempt + 1 == attempts:
                failed.update(dict.fromkeys(pending, status))
            continue
        if status != 200:
            failed.update(dict.fromkeys(pending, status))
            raise BulkFailure(failed)
        require(len(data["items"]) == len(pending), "Bulk response length")
        again = {}
        for key, entry in zip(pending, data["items"]):
            item = entry["index"]
            require(item["_id"] == key, "Unexpected bulk response ID")
            code = item["status"]
            if code in RETRY and attempt + 1 < attempts:
                again[key] = pending[key]
            elif code not in (200, 201) or "error" in item:
                failed[key] = code
        if not again:
            break
        pending = again
    if failed:
        raise BulkFailure(failed)


class Search:
    def __init__(
        self, mode, cloud=False, write=False, *, version_only=False, search_run=None
    ):
        require(mode in MODES, "Mode")
        require(not (version_only and write), "Version probe is read-only")
        require(
            search_run is None
            or (cloud and mode == "warm" and not write and not version_only),
            "Separate run requires read-only warm search",
        )
        self.version_only = version_only
        self.session = requests.Session()
        self.session.trust_env = False
        if cloud:
            require(os.getenv("PB_APPROVE"), "Cloud operation disabled")
            host = os.environ["OPENSEARCH_ENDPOINT"]
            require(
                re.fullmatch(r"[a-z0-9.-]+\.ap-south-1\.es\.amazonaws\.com", host),
                "Expected Mumbai hostname",
            )
            base = "https://" + host
            if version_only and os.getenv("PB_APPROVE") == "version/" + host:
                self.index = ""
            else:
                prefix = os.environ["PB_SEARCH_PREFIX"]
                run = os.environ["PB_RUN"] if search_run is None else search_run
                require(
                    re.fullmatch("[a-z][a-z0-9]{0,31}", prefix)
                    and re.fullmatch("[a-z][a-z0-9]{0,19}", run),
                    "Assigned index scope",
                )
                self.index = f"{prefix}_playlist_bridge_v1_{mode}_{run}"
                if search_run is not None:
                    require(
                        self.index == os.getenv("PB_SEARCH_BENCHMARK"),
                        "Unapproved search run",
                    )
                action = "index" if write else "search"
                require(
                    os.getenv("PB_APPROVE") == action + "/" + self.index,
                    "Cloud operation disabled",
                )
            self.session.auth = (
                os.environ["OPENSEARCH_USERNAME"],
                os.environ["OPENSEARCH_PASSWORD"],
            )
            require(all(self.session.auth), "Missing authentication")
        else:
            port = int(os.environ.get("PB_LOCAL_PORT") or 9200)
            require(0 < port < 65536, "Local port")
            base = f"http://127.0.0.1:{port}"
            self.index = "pb_local_day11_v1_" + mode
        self.url = base + "/" + self.index
        self.write = write

    def version(self):
        response = self.session.get(
            self.url.rsplit("/", 1)[0] + "/", allow_redirects=False, timeout=(4, 10)
        )
        require(
            response.status_code == 200,
            f"OpenSearch information HTTP {response.status_code}",
        )
        version = response.json()["version"]
        match = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)(?:[-+][\w.-]+)?", version["number"])
        require(
            version.get("distribution") == "opensearch" and match,
            "OpenSearch distribution required",
        )
        major, minor, _ = map(int, match.groups())
        require(
            (major == 2 and minor >= 9) or major == 3,
            "Faiss HNSW filtering version unsupported",
        )
        return {"major": major, "minor": minor, "patch": int(match[3])}

    def call(self, method, path="", body=None):
        require(not self.version_only, "Version probe cannot access an index")
        require(
            (method, path)
            in {
                ("GET", ""),
                ("PUT", ""),
                ("POST", "/_search"),
                ("GET", "/_count"),
                ("POST", "/_count"),
                ("POST", "/_refresh"),
                ("POST", "/_bulk"),
                ("GET", "/_stats/store"),
            },
            "Unsafe route",
        )
        require(
            self.write
            or method == "GET"
            or (method == "POST" and path in {"/_search", "/_count"}),
            "Read-only search",
        )
        start = perf_counter()
        response = self.session.request(
            method,
            self.url + path,
            data=body,
            headers={
                "Content-Type": "application/x-ndjson"
                if path == "/_bulk"
                else "application/json"
            },
            allow_redirects=False,
            timeout=(4, 30),
        )
        received = perf_counter()
        data = response.json() if response.status_code == 200 else {}
        if path == "/_search":
            self.http_ms = (received - start) * 1000
            self.decode_ms = (perf_counter() - received) * 1000
        if path == "/_bulk":
            require(
                all(
                    item["index"]["_index"] == self.index
                    for item in data.get("items", [])
                ),
                "Unexpected bulk response index",
            )
        return response.status_code, data

    def checked(self, method, path="", body=None):
        start = perf_counter()
        encoded = encode(body) if body is not None else None
        if path == "/_search":
            self.encode_ms = (perf_counter() - start) * 1000
        status, data = self.call(method, path, encoded)
        require(
            status == 200
            and not data.get("timed_out")
            and not data.get("_shards", {}).get("failed"),
            f"OpenSearch {path} HTTP {status} or partial response",
        )
        return data

    def inspect(self, expected):
        result = self.checked("GET")
        require(list(result) == [self.index], "Wrong index or alias")
        validate_mapping(result[self.index])
        count = self.checked("GET", "/_count")["count"]
        require(count == expected, "Index count drift")
        return count

    def ingest(self, stream, expected):
        start = perf_counter()
        require(self.checked("PUT", "", mapping())["acknowledged"], "Index creation")
        self.inspect(0)
        total = 0
        for batch in batches(stream):
            send_batch(self.call, batch)
            total += len(batch)
        require(total == expected, "Input underfill")
        self.checked("POST", "/_refresh")
        self.inspect(expected)
        seconds = perf_counter() - start
        return {"documents": total, "build_s": seconds, "docs_per_s": total / seconds}

    def search(self, body):
        start = perf_counter()
        data = self.checked("POST", "/_search", body)
        hits = data["hits"]["hits"]
        require(
            all(hit["_index"] == self.index for hit in hits), "Unexpected search index"
        )
        ids = [hit["_id"] for hit in hits]
        elapsed = (perf_counter() - start) * 1000
        require(
            len(set(ids)) == len(ids) and len(ids) <= body["size"],
            "Duplicate or excessive hits",
        )
        return ids, {
            "client_ms": elapsed,
            "server_ms": data["took"],
            "client_minus_server_ms": elapsed - data["took"],
            "encode_ms": self.encode_ms,
            "decode_ms": getattr(self, "decode_ms", 0.0),
            "http_ms": getattr(self, "http_ms", 0.0),
        }
