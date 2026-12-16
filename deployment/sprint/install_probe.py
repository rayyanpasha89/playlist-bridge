"""Label-free CPU parity checks for an isolated project. No network or listener input."""

import hashlib
import itertools
import json
import os
import sys
from pathlib import Path

import numpy as np

from mlops.bundle import require

STRATEGIES = ("mmr", "blend", "switch", "capped", "debias_mmr", "logistic_mmr")


def capacity(edges):
    """Use the same endpoint draw and pre-exclusion edge cap as the joint profile."""
    rng = np.random.default_rng(42)
    planned = np.array([rng.choice(2500, 2, replace=False) for _ in range(201)])
    result = {}
    for j, name in enumerate(("outgoing", "incoming")):
        degree = np.diff((edges if not j else edges.T.tocsr()).indptr)
        selected = degree[planned[:, j]]
        result[name] = {
            "catalog_max": int(degree.max()),
            "planned_max": int(selected.max()),
            "planned_rows": int(selected.sum()),
            "over_320": int((selected > 320).sum()),
        }
    return result


def endpoints(app):
    rng = np.random.default_rng(42)
    pop = app.service.c.popularity
    chosen = []
    for target, group in (
        (2, np.flatnonzero(pop >= 10)[:2500]),
        (3, np.flatnonzero(pop < 10)),
    ):
        for idx in rng.permutation(group):
            i = int(idx)
            if i in app.search(app.labels[i]) and all(
                app.labels[j] != app.labels[i] for j in chosen
            ):
                chosen.append(i)
                if len(chosen) == target:
                    break
    require(len(chosen) == 3, "No searchable endpoints")
    return chosen


def check_paths(rows, a, d, edges):
    require(len(rows) == 5, "Underfilled display")
    pairs = set()
    for row in rows:
        path = row["path"] if "path" in row else row["tracks"]
        counts = row["counts"] if "counts" in row else row["observed_transition_counts"]
        require(
            len(path) == len(set(path)) == 4
            and path[0] == a
            and path[-1] == d
            and all(type(x) is int and 0 <= x < edges.shape[0] for x in path)
            and counts == [int(edges[x, y]) for x, y in itertools.pairwise(path)]
            and len(row["evidence"]) == 2
            and all(row["evidence"]),
            "Invalid path or transition evidence",
        )
        pairs.add(tuple(path[1:3]))
    require(len(pairs) == 5, "Duplicate alternative")


def exercise():
    from streamlit.testing.v1 import AppTest

    from deployment.sprint import host, telemetry

    require(
        os.getenv("PB_BUNDLE_ONLY") == "yes" and not Path("data/raw").exists(),
        "Temporary bundle fixture required",
    )
    telemetry.LOG = Path.home() / "impressions.jsonl"
    require(not telemetry.LOG.exists(), "Fresh telemetry required")
    app = host.application()
    require(app.device == "cpu" and not app.service.c.validation, "Expected CPU bundle")
    edges = app.service.c.edges
    a, head, tail = endpoints(app)
    at = AppTest.from_file(str(Path("app/app.py").resolve()), default_timeout=90)
    outputs = []

    def step():
        at.run()
        require(not at.exception and not at.error and not at.warning, "App run failed")

    def select(d):
        at.text_input(key="a_query").set_value(app.labels[a])
        at.text_input(key="d_query").set_value(app.labels[d])
        step()
        at.selectbox(key="a_select").set_value(a)
        at.selectbox(key="d_select").set_value(d)
        step()

    def reference(d, policy):
        at.button(key="generate_bridges").click()
        step()
        result = at.session_state["bridge_result"][1]
        require(
            result["policy"] == policy and result["candidate_counts"] == [100, 100],
            "Wrong reference or budget",
        )
        check_paths(result["bridges"], a, d, edges)
        outputs.append([policy, result["candidate_ids"], result["bridges"]])

    step()
    require(
        "Quality experiment" not in at.selectbox(key="demo_mode").options,
        "Challenger exposed",
    )
    for d in (head, tail):
        at.selectbox(key="demo_mode").set_value("Reference")
        step()
        select(d)
        reference(d, "mlp_aa_tags")
        at.selectbox(key="demo_mode").set_value("Sprint cascade")
        step()
        select(d)
        for policy in STRATEGIES:
            at.selectbox(key="sprint_policy").set_value(policy)
            step()
            at.button(key="sprint_generate").click()
            step()
            result = at.session_state["sprint_result"][1]
            require(
                result["policy"] == policy
                and result["search"] == "local exact"
                and result["graph"] == "training snapshot"
                and result["switch_fallbacks"]
                == (2 if d == tail and policy == "switch" else 0),
                "Unexpected policy or fallback",
            )
            check_paths(result["slate"], a, d, edges)
            outputs.append(
                [
                    policy,
                    result["slate"],
                    result["backfills"],
                    result["switch_fallbacks"],
                ]
            )
    at.toggle(key="popularity_only").set_value(True)
    step()
    select(head)
    reference(head, "popularity")
    at.button(key="clear_session").click()
    step()
    require(
        not at.text_input(key="a_query").value
        and not at.text_input(key="d_query").value
        and "bridge_result" not in at.session_state
        and not at.toggle(key="popularity_only").value,
        "Incomplete reset",
    )
    at.selectbox(key="demo_mode").set_value("Cold start")
    step()
    at.button(key="rescue").click()
    step()
    rows = at.session_state["rescue_result"][2]
    require(
        len(rows) == len({i for i, _, _ in rows}) == 10
        and all(k == "popularity" and np.isfinite(x) for _, k, x in rows),
        "Anonymous fallback",
    )
    outputs.append(["anonymous", rows])
    at.toggle(key="cold_bridge").set_value(True)
    step()
    at.radio(key="cold_side").set_value("Both")
    step()
    for i, tags in enumerate(("rock, folk", "jazz, blues")):
        at.text_input(key=f"cold_name_{i}").set_value(f"zzfixturexyz{i}")
        at.text_input(key=f"cold_tags_{i}").set_value(tags)
    step()
    at.button(key="cold_build").click()
    step()
    slate = at.session_state["cold_bridge_result"][1]
    require(
        len(slate) == len({tuple(r["middle"]) for r in slate}) == 5, "Cold bridge fill"
    )
    for row in slate:
        b, c = row["middle"]
        require(
            b != c
            and row["counts"] == [None, int(edges[b, c]), None]
            and all("Tags" in ev for ev in row["evidence"]),
            "Cold provenance",
        )
    outputs.append(["two_new", slate])
    events = [json.loads(line) for line in telemetry.LOG.read_text().splitlines()]
    require(
        len(events) == len({e["impression_id"] for e in events}) == 16
        and all(e["event"] == "impression" for e in events),
        "Telemetry drift",
    )
    payload = json.dumps(outputs, sort_keys=True, allow_nan=False)
    return {
        "digest": hashlib.sha256(payload.encode()).hexdigest(),
        "cases": len(outputs),
        "impressions": len(events),
        "directions": capacity(edges),
    }


def main():
    attempts = []

    def offline(event, args):
        if event in {"socket.connect", "socket.getaddrinfo", "socket.sendto"}:
            attempts.append(event)
            raise RuntimeError("Network disabled during installation probe")

    sys.addaudithook(offline)
    result = exercise()
    require(not attempts, "Unexpected network attempt")
    print(json.dumps(result, allow_nan=False))


if __name__ == "__main__":
    main()
