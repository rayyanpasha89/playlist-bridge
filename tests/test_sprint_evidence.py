"""Public, offline reconciliation. No private inputs required."""

import csv
import json
from pathlib import Path

import pytest

ROOT = Path("experiments/results/sprint6_v1")


def test_live_receipts_and_matched_denominators():
    evidence = json.loads((ROOT / "evidence.json").read_text())
    graph = evidence["neptune"]
    expected = json.loads(
        Path("experiments/results/graph_export_v1/manifest.json").read_text()
    )
    proof = graph["warm"]["verify"]
    assert proof["loader"]["status"] == "LOAD_COMPLETED"
    assert all(
        proof["loader"][k] == 0
        for k in ("insertErrors", "parsingErrors", "datatypeMismatchErrors")
    )
    assert (
        proof["vertices"] == expected["vertices"]
        and proof["edges"] == expected["edges"]
    )
    assert graph["development"]["matched"] == 900
    r = evidence["replay"]
    assert graph["development"]["plan"] == r["graph_plan"]
    assert r["pools_sha256"] == evidence["calibrated"]["pool_hash"]
    assert r["search"]["requests"] == 4500
    assert evidence["search"]["warm"]["cloud_search"]["vector_flags"] == 85051
    raw = r["retrieval"]["A+ann+graph"]
    ranking = {**r["ranking"], **evidence["calibrated"]["ranking"]}
    with (ROOT / "ranking.csv").open() as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == len(ranking) == 14
    for row in rows:
        v = ranking[row["policy"]]
        assert int(row["hits10"]) == round(v["slot_hit10"] * 900)
        assert v["precision10"] == pytest.approx(int(row["hits10"]) / 9000)
        assert v["raw_ndcg_delta"] == pytest.approx(v["ndcg10"] - raw["ndcg10"])
        assert v["raw_precision_delta"] == pytest.approx(
            v["precision10"] - raw["10"]["precision"]
        )
    assert all(
        p["successes"] == 201 and p["errors"] == []
        for p in evidence["profiles"].values()
    )
    assert all(json.loads((ROOT / "live-ui.json").read_text()).values())
