"""Portable Neptune runner. Workbench needs this file and the private manifest only."""

import argparse
import base64
import hashlib
import json
import math
import os
import re
from collections import Counter, defaultdict
from pathlib import Path
from time import perf_counter, sleep
from urllib.request import HTTPRedirectHandler, ProxyHandler, Request, build_opener
from uuid import UUID


def check(condition, message):
    if not condition:
        raise ValueError(message)


def scope_name(prefix, run):
    check(
        re.fullmatch(r"[A-Z][A-Z0-9]{0,19}", prefix)
        and re.fullmatch("[a-z][a-z0-9]{0,19}", run),
        "Check assigned graph prefix and unique run",
    )
    return prefix + "_" + run


def graph_id(scope, key):
    prefix, run = scope.split("_")
    scope_name(prefix, run)
    check(
        re.fullmatch(r"pb1:(?:[tu]:\d{6}|[ag]:[a-f0-9]{64}|e:[A-Z_]+:\d+)", key),
        "Invalid snapshot key",
    )
    _, kind, identity = key.split(":", 2)
    return f"{prefix}_{kind.upper()}_{run}_" + identity.replace(":", "_")


def settings(manifest, action):
    env = os.environ
    prefix = env["PB_S3_PREFIX"]
    run = env["PB_RUN"]
    scope = scope_name(env["PB_GRAPH_PREFIX"], run)
    check(
        manifest["scope"] == scope
        and manifest["mode"] in {"synthetic", "warm"}
        and env["PB_GRAPH_PREFIX"] != "LOCAL"
        and re.fullmatch("[a-z][a-z0-9_-]{1,39}", prefix),
        "Scope mismatch",
    )
    check(
        env.get("PB_APPROVE") == f"{action}/{manifest['mode']}/{scope}/{prefix}",
        "Cloud action disabled",
    )
    check(
        (action == "stage" or env.get("PB_IN_VPC") == "yes")
        and env["AWS_REGION"] == "ap-south-1",
        "Approved Mumbai VPC required",
    )
    bucket = env["PB_BUCKET"]
    check(re.fullmatch("[a-z0-9][a-z0-9.-]{2,62}", bucket), "Bucket")
    return bucket, f"{prefix}/playlist-bridge/{run}/csv/"


def loader_request(bucket, key, role, region):
    check(re.fullmatch(r"arn:aws:iam::\d{12}:role/[\w+=,.@/-]+", role), "Loader role")
    check(region == "ap-south-1" and key.endswith("/csv/"), "Staging path")
    return {
        "source": f"s3://{bucket}/{key}",
        "format": "csv",
        "iamRoleArn": role,
        "region": region,
        "mode": "NEW",
        "failOnError": "TRUE",
        "parallelism": "LOW",
        "updateSingleCardinalityProperties": "FALSE",
        "queueRequest": "FALSE",
    }


def stage_objects(s3, bucket, key, manifest, root=None):
    """A restart can reuse only byte-identical objects within the assigned run."""
    names = {"v_" + label + ".csv" for label in ("Track", "Artist", "Curator", "Tag")}
    names.update(
        "e_" + label + ".csv"
        for label in ("SELECTED", "NEXT_TRACK", "SKIP_TRACK", "HAS_TAG", "PERFORMED_BY")
    )
    check(
        len(manifest["files"]) == 9 and {f["name"] for f in manifest["files"]} == names,
        "Graph file inventory",
    )
    files = {key + f["name"]: f for f in manifest["files"]}
    response = s3.list_objects_v2(Bucket=bucket, Prefix=key, MaxKeys=10)
    existing = {x["Key"] for x in response.get("Contents", [])}
    check(
        not response.get("IsTruncated") and existing <= files.keys(),
        "Unexpected staging objects",
    )
    for name, record in files.items():
        digest = base64.b64encode(bytes.fromhex(record["sha256"])).decode()
        if name not in existing:
            check(root is not None, "Missing staged object")
            path = root / "csv" / record["name"]
            check(
                not path.is_symlink() and path.stat().st_size == record["bytes"],
                "Local CSV size",
            )
            with path.open("rb") as f:
                local = hashlib.sha256()
                for block in iter(lambda: f.read(1024 * 1024), b""):
                    local.update(block)
                check(local.hexdigest() == record["sha256"], "Staging checksum")
                f.seek(0)
                s3.put_object(
                    Bucket=bucket,
                    Key=name,
                    Body=f,
                    ChecksumSHA256=digest,
                    IfNoneMatch="*",
                )
        obj = s3.head_object(Bucket=bucket, Key=name, ChecksumMode="ENABLED")
        check(
            obj.get("ChecksumSHA256") == digest
            and obj["ContentLength"] == record["bytes"],
            "Remote staging checksum",
        )


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def request(path, payload=None):
    host = os.environ["NEPTUNE_ENDPOINT"]
    check(
        re.fullmatch(r"[a-z0-9.-]+\.ap-south-1\.neptune\.amazonaws\.com", host),
        "Expected private writer hostname",
    )
    req = Request(
        f"https://{host}:8182/{path}",
        data=json.dumps(payload).encode() if payload is not None else None,
        headers={"Content-Type": "application/json", "Accept": "application/json"},
    )
    with build_opener(ProxyHandler({}), NoRedirect()).open(req, timeout=40) as response:
        return json.load(response)


def monitor(call, load_id, source, attempts=60):
    identifier = str(UUID(load_id))
    for attempt in range(attempts):
        data = call(
            "loader/" + identifier + "?details=true&errors=true&page=1&errorsPerPage=10"
        )["payload"]
        info = data["overallStatus"]
        check(info.get("fullUri") == source, "Loader scope mismatch")
        status = info["status"]
        errors = {
            k: int(info[k])
            for k in ("parsingErrors", "datatypeMismatchErrors", "insertErrors")
        }
        if (
            status == "LOAD_COMPLETED"
            and not any(errors.values())
            and not data.get("failedFeeds")
        ):
            return {"status": status, **errors, "records": int(info["totalRecords"])}
        if status not in {
            "LOAD_IN_PROGRESS",
            "LOAD_IN_QUEUE",
            "LOAD_NOT_STARTED",
            "LOAD_INITIALIZING",
        }:
            codes = Counter(
                str(e.get("errorCode", "other"))
                for e in data.get("errors", {}).get("errorLogs", [])
            )
            raise ValueError(f"Loader {status}, counts {errors}, codes {dict(codes)}")
        if attempt + 1 < attempts:
            sleep(5)
    raise TimeoutError("Loader pending. Resume monitoring the same private load ID.")


def graphson(value):
    """Decode the response subset used by the scoped Gremlin queries."""
    if isinstance(value, list):
        return [graphson(v) for v in value]
    if not isinstance(value, dict):
        return value
    if "@type" not in value:
        return {k: graphson(v) for k, v in value.items()}
    kind = value["@type"]
    raw = value["@value"]
    if kind in ("g:Int32", "g:Int64", "g:Float", "g:Double"):
        check(type(raw) in (float, int) and math.isfinite(raw), "Invalid number")
        return raw
    if kind in ("g:List", "g:Set"):
        check(isinstance(raw, list), "Invalid list")
        return graphson(raw)
    if kind == "g:Path":
        check(isinstance(raw, dict), "Invalid path")
        return graphson(raw)
    check(
        kind == "g:Map" and isinstance(raw, list) and len(raw) % 2 == 0,
        "Unsupported GraphSON",
    )
    pairs = graphson(raw)
    result = dict(zip(pairs[::2], pairs[1::2]))
    check(len(result) * 2 == len(raw), "Duplicate keys")
    return result


def gremlin(query):
    response = request("gremlin", {"gremlin": query})
    check(response["status"]["code"] == 200, "Gremlin status")
    data = graphson(response["result"]["data"])
    check(isinstance(data, list), "Expected GraphSON list")
    return data


def neighbours(query, scope, anchor, reverse=False):
    vertex = graph_id(scope, anchor)
    step, target = ("inE", "outV") if reverse else ("outE", "inV")
    scoped = f".has('pb_scope','{scope}')"
    rows = query(
        f"g.V('{vertex}')"
        + scoped
        + f".{step}('NEXT_TRACK')"
        + scoped
        + ".limit(321).project('node','w').by(__."
        + target
        + "()"
        + scoped
        + ".id()).by('weight')"
    )
    check(len(rows) <= 320, "Transition cap exceeded")
    result = []
    for row in rows:
        i = int(row["node"].rsplit("_", 1)[1])
        check(
            row["node"] == graph_id(scope, f"pb1:t:{i:06d}") and row["w"] > 0,
            "Transition outside scope",
        )
        result.append((i, row["w"]))
    return sorted(result, key=lambda x: (-x[1], x[0]))


def collaborative(query, scope, anchor):
    scoped = f".has('pb_scope','{scope}')"
    users = query(
        f"g.V('{graph_id(scope, anchor)}')"
        + scoped
        + ".inE('SELECTED')"
        + scoped
        + ".limit(601).outV()"
        + scoped
        + ".id()"
    )
    check(len(users) <= 600 and len(set(users)) == len(users), "Curator cap")
    scores = defaultdict(float)
    for user in users:
        check(
            user == graph_id(scope, "pb1:u:" + user.rsplit("_", 1)[1]), "Curator scope"
        )
    # Limit both per-user and per-request expansion. Keep query order deterministic for tied scores.
    users.sort()
    for start in range(0, len(users), 8):
        ids = ",".join("'" + u + "'" for u in users[start : start + 8])
        rows = query(
            "g.V("
            + ids
            + ")"
            + scoped
            + ".project('user','items').by(id()).by(__.outE('SELECTED')"
            + scoped
            + ".limit(4701).inV()"
            + scoped
            + ".id().fold())"
        )
        check(
            sorted(r["user"] for r in rows) == users[start : start + 8],
            "Curator coverage",
        )
        for r in sorted(rows, key=lambda x: x["user"]):
            items = r["items"]
            check(
                1 <= len(items) <= 4700
                and len(set(items)) == len(items)
                and graph_id(scope, anchor) in items,
                "Membership cap or missing anchor",
            )
            prefix, run = scope.split("_")
            check(
                all(
                    re.fullmatch(f"{prefix}_T_{run}_[0-9]{{6}}", item) for item in items
                ),
                "Membership outside scope",
            )
            if len(items) > 1:
                weight = 1 / math.log(len(items))
                for item in items:
                    scores[item] += weight
    scores.pop(graph_id(scope, anchor), None)
    return scores


def verify_graph(query, manifest):
    scope = manifest["scope"]
    scope_name(*scope.split("_"))
    scoped = f".has('pb_scope','{scope}')"
    times = []

    def timed(q):
        start = perf_counter()
        rows = query(q)
        times.append(1000 * (perf_counter() - start))
        return rows

    result = {}
    for step, key in (("V", "vertices"), ("E", "edges")):
        root = "g." + step + "()" + scoped
        counts = timed(root + ".groupCount().by(label())")
        check(counts == [manifest[key]], "Scoped label count " + key)
        total = sum(manifest[key].values())
        check(timed(root + ".count()") == [total], "Scoped total " + key)
        result[key] = counts[0]
    fixtures = manifest["fixtures"]
    check(
        len(fixtures) == (6 if manifest["mode"] == "warm" else 1),
        "Parity fixture count",
    )
    for fixture in fixtures:
        anchor = fixture["anchor"]
        rows = neighbours(timed, scope, anchor)
        check(
            [[f"pb1:t:{i:06d}", w] for i, w in rows[:20]] == fixture["next_top20"],
            "NEXT_TRACK parity",
        )
        aa = collaborative(timed, scope, anchor)
        expected = fixture["aa_top20"]
        check(len(expected) == min(20, len(aa)), "AA support")
        for (key, score), value in zip(expected, sorted(aa.values(), reverse=True)):
            check(
                math.isclose(aa.get(graph_id(scope, key), 0), score, abs_tol=1e-8)
                and math.isclose(value, score, abs_tol=1e-8),
                "AA parity",
            )
    start = graph_id(scope, fixtures[0]["anchor"])
    prefix, run = scope.split("_")
    for relation, kind in (
        ("NEXT_TRACK", "T"),
        ("HAS_TAG", "G"),
        ("PERFORMED_BY", "A"),
    ):
        path = timed(
            f"g.V('{start}')"
            + scoped
            + f".outE('{relation}')"
            + scoped
            + ".limit(1).inV()"
            + scoped
            + ".path().by(id())"
        )
        check(
            len(path) == 1
            and len(path[0]["objects"]) == 3
            and path[0]["objects"][0] == start
            and path[0]["objects"][1].startswith(f"{prefix}_E_{run}_{relation}_")
            and path[0]["objects"][2].startswith(f"{prefix}_{kind}_{run}_"),
            "Scoped path " + relation,
        )
    ordered = sorted(times)
    return {
        **result,
        "path_checks": 3,
        "direct_and_aa_matches": len(fixtures),
        "requests": len(times),
        "first_ms": times[0],
        "client_ms": {
            f"p{p}": ordered[math.ceil(p * len(times) / 100) - 1]
            for p in (50, 90, 95, 99)
        },
    }


def approved_manifest(root):
    raw = (root / "manifest.json").read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    check(
        digest == os.getenv("PB_MANIFEST_SHA256"),
        "Confirm the private staging manifest checksum",
    )
    return json.loads(raw), digest


def verification_key(digest, job):
    # Bind the successful readback to this run, writer and load receipt.
    target = [os.environ[k] for k in ("NEPTUNE_ENDPOINT", "PB_BUCKET", "PB_S3_PREFIX")]
    return hashlib.sha256(
        json.dumps([digest, job, target], sort_keys=True).encode()
    ).hexdigest()


def benchmark_scope(root):
    manifest, digest = approved_manifest(root)
    scope = scope_name(os.environ["PB_GRAPH_PREFIX"], os.environ["PB_RUN"])
    check(
        scope == manifest["scope"] == os.getenv("PB_GRAPH_BENCHMARK")
        and manifest["mode"] == "warm"
        and os.getenv("PB_IN_VPC") == "yes"
        and os.getenv("AWS_REGION") == "ap-south-1"
        and os.environ["PB_GRAPH_PREFIX"] != "LOCAL",
        "Graph tournament disabled",
    )
    job = json.loads((root / "load.private").read_text())
    check(
        job["manifest"] == digest
        and (root / "verified.private").read_text() == verification_key(digest, job),
        "Missing matching graph verification",
    )
    return scope


def execute(action, root, call=request):
    manifest, digest = approved_manifest(root)
    bucket, key = settings(manifest, action)
    if action in {"stage", "load"}:
        import boto3

        s3 = boto3.client("s3", region_name="ap-south-1")
        stage_objects(s3, bucket, key, manifest, root if action == "stage" else None)
        if action == "stage":
            return {"verified_staged_objects": 9}
        for step in ("V", "E"):
            check(
                gremlin(
                    f"g.{step}().has('pb_scope','{manifest['scope']}').limit(1).count()"
                )
                == [0],
                "Scope occupied",
            )
        payload = loader_request(
            bucket, key, os.environ["PB_LOADER_ROLE"], os.environ["AWS_REGION"]
        )
        # Exclusive marker prevents accidental resubmission, including ambiguous HTTP timeouts.
        with (root / "load.private").open("x") as f:
            load_id = call("loader", payload)["payload"]["loadId"]
            json.dump({"manifest": digest, "id": str(UUID(load_id))}, f)
        return {"submitted": True}
    check(action == "verify", "Unknown action")
    job = json.loads((root / "load.private").read_text())
    check(job["manifest"] == digest, "Loader receipt mismatch")
    result = monitor(call, job["id"], f"s3://{bucket}/{key}")
    evidence = {"loader": result, **verify_graph(gremlin, manifest)}
    proof = verification_key(digest, job)
    marker = root / "verified.private"
    if marker.exists():
        check(marker.read_text() == proof, "Different graph verification receipt")
    else:
        with marker.open("x") as f:
            f.write(proof)
    return evidence


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=["stage", "load", "verify"])
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(execute(args.action, args.root)))
    except Exception as error:  # noqa: BLE001 - keep private service errors out of console logs
        raise SystemExit(type(error).__name__ + " during " + args.action) from None
