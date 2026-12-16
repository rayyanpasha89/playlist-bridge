import json

import numpy as np
import pytest

from data_pipeline.aotm import file_hash
from deployment.sprint import displacement as analysis
from deployment.sprint.fusion import compact_fuse


def test_rank_matches_fusion_on_overlaps_ties_and_absences():
    rng = np.random.default_rng(42)
    for _ in range(8):
        groups = [rng.choice(200, n, replace=False) for n in (55, 120, 15)]
        pooled = compact_fuse(groups).tolist()
        lists = [
            {int(song): rank for rank, song in enumerate(row, 1)} for row in groups
        ]
        for item in range(-1, 201):
            rank = analysis.rank(item, lists)
            if item in pooled:
                assert rank == pooled.index(item) + 1
            else:
                assert rank == 0 or rank > 100
    assert analysis.rank(5, [{6: 1}, {5: 1}]) == 1
    assert analysis.rank(6, [{6: 1}, {5: 1}]) == 2


def test_symmetric_effects_keep_interactions_and_clusters():
    # Only the joint addition changes the hit, split this loss equally.
    effect = analysis.shares(
        np.tile([1, 1, 1, 0], (20, 1)), [i // 2 for i in range(20)]
    )
    assert effect["combined"]["delta"] == -1
    assert effect["bm25"]["delta"] == effect["graph"]["delta"] == -0.5
    assert effect["bm25_minus_graph"]["ci95"] == [0, 0]
    with pytest.raises(ValueError, match="paired"):
        analysis.shares(np.zeros((20, 4)), [1] * 20)


def test_public_results_reconcile_both_definitions_and_regrouping():
    report = json.loads(analysis.REPORT.read_text())
    assert report["protocol"] == file_hash(analysis.PROTOCOL)
    assert report["source"] == file_hash(analysis.__file__)
    assert report["display"] == file_hash(analysis.trace.REPORT)
    original = json.loads(analysis.trace.host.EVIDENCE.read_text())["replay"][
        "retrieval"
    ]
    for key, metric in (("positions", "hits"), ("joint", "joint_hits")):
        for route in analysis.ROUTES:
            assert report["all"][key][route] == original[route]["100"][metric]
            assert report["all"][key][route] == sum(
                report[g][key][route] for g in ("remainder", "both_different")
            )
    for group in ("all", "remainder", "both_different"):
        d = report[group]
        n = d["playlists"]
        for field, effect, size in (
            ("positions", "position_effects", 2 * n),
            ("joint", "joint_effects", n),
        ):
            diff = d[field]["A+ann+graph"] - d[field]["ann"]
            assert diff / size == pytest.approx(d[effect]["combined"]["delta"])
            assert diff / size == pytest.approx(
                d[effect]["bm25"]["delta"] + d[effect]["graph"]["delta"]
            )
        assert (
            sum(d["lost"].values())
            == sum(d["lost_ann_band"].values())
            == sum(d["lost_support"].values())
        )


def test_walkthrough_groups_reconcile_to_checked_aggregate_files():
    html = analysis.REPORT.with_name("walkthrough.html").read_text()
    data = json.loads(html.split("const data=", 1)[1].split(";\n", 1)[0])
    report = json.loads(analysis.REPORT.read_text())
    visibility = json.loads(analysis.trace.REPORT.read_text())
    for key in ("all", "both_different", "remainder"):
        actual = data[key]
        results = report[key]
        assert actual["counts"] == [results["positions"][k] for k in analysis.ROUTES]
        assert actual["n"] == results["playlists"]
        assert actual["gain"] == sum(results["gained"].values())
        assert (
            actual["loss"]
            == results["lost_support"]["neither"]
            == sum(results["lost"].values())
        )
        if key == "remainder":
            for name, value in actual.items():
                total = data["all"][name]
                cross = data["both_different"][name]
                if isinstance(value, list):
                    assert value == [u - v for u, v in zip(total, cross, strict=True)]
                else:
                    assert value == total - cross
            continue
        x = visibility[key]
        b, m, c = x["stage1"], x["mmr"], x["retrieval"]
        comp = x["contrasts"]["mmr_minus_stage1"]
        assert actual["hits"] == [c["raw10"], b["hits10"], m["hits10"]]
        assert actual["visible"] == [b["by_5"], m["by_5"]]
        assert actual["pair"] == [
            c["known_joint"],
            c["union_joint"],
            c["kept100_joint"],
            m["shortlist"],
            m["exact"],
        ]
        assert actual["win"] == comp["wins"] and actual["lose"] == comp["losses"]
