"""Synthetic trace and exposure checks. Read only sanitized aggregate evidence."""

import csv
import json
from copy import deepcopy
from http.client import HTTPConnection
from pathlib import Path
from threading import Thread

import numpy as np
import pytest

from deployment.quality.curator_audit import both_different
from deployment.studio.workshop import Workshop, checked_trace, ranks
from evaluation.charter_metrics import query_metrics


def test_group_definition_neither_middle_artist_is_an_endpoint():
    query = (0, 1, 2, 3)
    assert both_different(query, ["A", "B", "B", "D"])
    assert not both_different(query, ["A", "B", "A", "D"])
    assert not both_different(query, ["A", "", "B", "D"])
    assert not both_different((0, -1, 2, 3), ["A", "B", "C", "D"])


def rank_fixture():
    pools = [np.arange(100), np.arange(100, 200)]
    signal = ({"blend": np.arange(100, dtype=float) / 100},)
    return ranks(pools, [signal, signal], list(range(200)))


def test_trace_distinguishes_slot_order_and_pair_order():
    rows = rank_fixture()
    assert rows[0] == ((99, 199), 1, [(100, 1, 0.99), (100, 1, 0.99)])
    assert len(rows) == 5
    assert any(original != i for i, (_, original, _) in enumerate(rows, 1))
    assert len({ids for ids, _, _ in rows}) == 5


def test_trace_rejects_mismatches_and_exposes_only_ranks():
    rows = rank_fixture()
    result = {
        "pairs": [
            {
                "songs": [{"id": i} for i in ids],
                "facts": [{"score": x[2]} for x in scores],
            }
            for ids, _, scores in rows
        ]
    }
    trace = checked_trace(rows, result)
    assert trace[0] == {"before": 1, "slots": [(100, 1), (100, 1)]}
    for field, key in (("songs", "id"), ("facts", "score")):
        changed = deepcopy(result)
        changed["pairs"][-1][field][-1][key] += 1
        with pytest.raises(ValueError):
            checked_trace(rows, changed)
    with pytest.raises(ValueError):
        checked_trace(rows[:4], result)


def test_top_ten_hits_may_appear_below_the_display():
    pairs = np.array([(x, x + 10) for x in range(10)])
    pools = [list(range(10)), list(range(10, 20))]
    metrics, ids = query_metrics((5, 15), pools, pairs, list(range(20)), np.ones(20))
    assert metrics["slot_hit10"] == metrics["exact10"] == 1
    assert metrics["exact5"] == 0
    assert len(ids) == 20
    assert metrics["ndcg10"] == pytest.approx(1 / np.log2(7))


def test_same_candidate_pool_three_distinct_baselines():
    root = Path("experiments/results/sprint6_v1")
    display = json.loads((root / "classroom_display.json").read_text())["all"]
    with (root / "ranking.csv").open(newline="") as f:
        rows = {r["policy"]: r for r in csv.DictReader(f)}
    search = display["retrieval"]
    assert (
        search["ann100"] - search["lost_ann"] + search["gained_ann"]
        == search["kept100"]
    )
    assert search["raw10"] == 31
    for name, hits, visible in (("stage1", 29, 17), ("blend", 41, 19), ("mmr", 41, 18)):
        assert int(rows[name]["hits10"]) == display[name]["hits10"] == hits
        assert float(rows[name]["precision10"]) == pytest.approx(hits / 9000)
        assert display[name]["by_5"] == visible
        assert display[name]["exact"] == 0


def test_workshop_keeps_loopback_and_origin_checks():
    with Workshop(None, 0) as app:
        thread = Thread(target=app.serve_forever, kwargs={"poll_interval": 0.01})
        thread.start()
        try:

            def get(path, **headers):
                client = HTTPConnection("127.0.0.1", app.server_port, timeout=2)
                try:
                    client.request("GET", path, headers=headers)
                    response = client.getresponse()
                    return response.status, response.read()
                finally:
                    client.close()

            assert app.server_address[0] == "127.0.0.1"
            status, data = get("/")
            assert status == 200 and data.index(b"/app.js") < data.index(b"/remix.js")
            for path in ("/", "/remix.js", "/remix.css", "/v1/workshop", "/v1/health"):
                assert get(path)[0] == 200
                assert get(path, Origin="https://invalid.example")[0] == 403
            assert get("/workshop.py")[0] == 404
        finally:
            app.shutdown()
            thread.join()
