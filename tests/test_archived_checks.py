import json
import os

import numpy as np
import pytest

from data_pipeline.aotm import file_hash
from deployment.quality import curator_audit as authors
from deployment.sprint import schedule_audit as timing


def test_repeated_authors_change_weight_not_query_count():
    keys = ["frequent"] * 9 + list(range(9))
    paired = np.zeros((18, 2, 5))
    paired[:9, 1, 0] = 1
    out = authors.summarize(keys, paired)
    assert out["playlist"]["recall"]["delta"] == 0.5
    assert out["equal_cluster"]["recall"]["delta"] == 0.1
    assert out["leave_one_out_recall"] == [0, 9 / 17]
    assert out["repeated_clusters"] == 1
    assert out["playlist"]["recall"]["ci95"][0] == 0
    assert "frequent" not in json.dumps(out)
    assert authors.summarize(keys[:-1], paired[:-1])["suppressed"]
    paired[0, 1, 0] = np.nan
    with pytest.raises(ValueError):
        authors.summarize(keys, paired)


def test_artist_relation_does_not_impute_missing_values():
    artists = ["one", "two", "two", "three", ""]
    assert authors.both_different((0, 1, 2, 3), artists)
    for q in ((0, 1, 2, -1), (0, 1, 4, 3), (0, 1, 3, 2)):
        assert not authors.both_different(q, artists)


def test_paired_totals_and_immutable_bindings():
    a = json.loads(authors.REPORT.read_text())
    b = json.loads(timing.REPORT.read_text())
    assert a["protocol"] == b["protocol"] == file_hash(authors.PROTOCOL)
    assert a["source"] == file_hash(authors.__file__)
    assert b["source"] == file_hash(timing.__file__)
    assert (
        b["trace"]
        == json.loads(timing.EVIDENCE.read_text())["replay"]["search"]["hash"]
    )
    g = a["groups"]
    assert (
        g["all"]["clusters"] + a["overlap_clusters"]
        == g["first"]["clusters"] + g["second"]["clusters"]
    )
    for group in g.values():
        n = group["playlists"]
        for m in group["playlist"].values():
            assert m["wins"] + m["losses"] + m["ties"] == n
            assert m["boost"] - m["reference"] == pytest.approx(m["delta"])
    for parts in [("first", "second"), ("returning", "unseen")]:
        for route, total in (("boost", 638), ("reference", 472)):
            hits = [
                2 * g[k]["playlists"] * g[k]["playlist"]["recall"][route] for k in parts
            ]
            assert sum(hits) == pytest.approx(total)
    assert g["both_different"]["playlists"] == 1171
    assert g["both_different"]["playlist"]["exact5"]["boost"] == 0


def test_duration_binding_rejects_partial_or_malformed_trace():
    rows = [
        {
            "i": 0,
            "slot": j,
            "key": k,
            "client_ms": 12,
            "server_ms": 10,
            "client_minus_server_ms": 2,
        }
        for k in timing.ROUTES
        for j in range(2)
    ]
    rows[-1]["client_ms"] = 13
    rows[-1]["client_minus_server_ms"] = 3
    x = timing.durations(rows[::-1], 1)
    assert x.shape == (1, 2, 2, 2) and x[0, 1, 1, 0] == 13
    for bad in [rows[:-1], rows + rows[:1], [*rows[:-1], rows[0]]]:
        with pytest.raises(ValueError):
            timing.durations(bad, 1)
    for bad in [
        {"i": True},
        {"key": "other"},
        {"slot": 2},
        {"server_ms": -1},
        {"client_ms": np.nan},
        {"client_minus_server_ms": 0},
    ]:
        with pytest.raises(ValueError):
            timing.durations([{**rows[0], **bad}, *rows[1:]], 1)


def test_schedules_preserve_slot_and_budget_boundary():
    x = np.array([[[150, 120], [80, 130]], [[50, 80], [60, 110]]])
    assert {k: v.tolist() for k, v in timing.schedules(x).items()} == {
        "serial": [480, 300],
        "parallel_positions": [270, 170],
        "ideal_overlap": [150, 110],
    }
    report = timing.summarize(x)
    assert report["ideal_overlap"]["below_150"] == 1
    assert report["at_or_above_150_by_channel"] == {
        "neither": 1,
        "lexical_only": 1,
        "ann_only": 0,
        "both": 0,
    }
    for key in ("client_ms", "server_ms"):
        group = json.loads(timing.REPORT.read_text())[key]
        assert sum(group["at_or_above_150_by_channel"].values()) == 450
        assert (
            group["ideal_overlap"]["p95"]
            < group["parallel_positions"]["p95"]
            < group["serial"]["p95"]
        )


@pytest.mark.skipif(
    os.getenv("PLAYLIST_BRIDGE_UI_REAL") != "1", reason="Private archives"
)
def test_verified_archive_reductions_without_model_or_aws():
    assert authors.audit() == json.loads(authors.REPORT.read_text())
    assert timing.audit() == json.loads(timing.REPORT.read_text())
