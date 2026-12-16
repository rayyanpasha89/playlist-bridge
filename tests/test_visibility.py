"""Check display ceilings and immutable retrospective comparisons."""

import json
import os

import pytest

from data_pipeline.aotm import file_hash
from deployment.quality import visibility as v


def test_repeated_positions_and_pair_membership():
    q = (0, 1, 10000, 2)
    rows = [1, 3, 1, 4, 7, 10000, 5, 6, 8, 9]
    a = v.visible(q, rows)
    assert a["positions"] == 2 and a["tail_positions"] == 1
    assert a["by_1"] == a["by_5"] == a["both_columns"] == 1
    assert not a["exact"] and not a["wrong_side_only"]
    b = v.visible(q, [10000, 1, 9, 4, 7, 8, 5, 6, 8, 9])
    assert b["wrong_side_only"] == 2 and b["positions"] == b["both_columns"] == 0
    assert b["reversed_only"] == b["both_anywhere"] == 1
    c = v.visible(q, [10000, 1, 9, 4, 7, 8, 5, 6, 1, 10000])
    assert c["by_5"] == c["exact"] == c["both_columns"] == 1
    assert not c["by_4"] and not c["reversed_only"] and not c["wrong_side_only"]
    d = v.visible((0, -1, -1, 2), rows)
    assert all(not count for key, count in d.items() if key != "tail_slates")


@pytest.mark.parametrize("bad", [[0, 3], [3, 3], [-1, 3], [5, 6], [True, 3], [1]])
def test_invalid_displays_rejected(bad):
    with pytest.raises(ValueError):
        v.visible((0, 1, 4, 2), bad + [8, 4, 7, 10, 5, 6, 8, 9])


def test_cluster_reduction_counts_each_playlist_and_keeps_names_private():
    names = list(range(9)) + ["private"] * 11
    changes = [-1] * 9 + [1] * 11
    contrast = v.contrast(names, changes)
    assert contrast["delta"] == 0.1
    assert contrast["wins"] == 11 and contrast["losses"] == 9
    assert contrast["ci95"][0] == -1 and "private" not in json.dumps(contrast)
    with pytest.raises(ValueError):
        v.contrast(names[:-1], changes)
    with pytest.raises(ValueError):
        v.contrast(names, changes[:-1] + [2])


def test_visible_aggregate_and_ceiling_order():
    result = json.loads(v.REPORT.read_text())
    assert result["protocol"] == file_hash(v.PROTOCOL)
    assert result["source"] == file_hash(v.__file__)
    assert result["archive"] == file_hash(v.EXPOSURE)
    assert result["curator_check"] == file_hash(v.curator_audit.REPORT)
    assert result["ledger"] == json.loads(v.EXPOSURE.read_text())["ledger"]
    for group in result["groups"].values():
        for name in v.ROUTES:
            r = group[name]
            assert r["exact"] <= r["both_columns"] <= r["both_anywhere"]
            assert r["by_5"] + r["both_columns"] == r["positions"]
            assert r["tail_positions"] <= r["positions"]
            assert all(r[f"by_{i}"] <= r[f"by_{i + 1}"] for i in range(1, 5))
        for model, base in (("boost", "reference"), ("reserve", "boost")):
            delta = group[f"{model}_minus_{base}"]
            assert delta["wins"] + delta["losses"] + delta["ties"] == group["playlists"]
            assert (
                delta["wins"] - delta["losses"]
                == group[model]["by_5"] - group[base]["by_5"]
            )
        assert group["reserve"]["by_4"] == group["boost"]["by_4"]


@pytest.mark.skipif(
    os.getenv("PLAYLIST_BRIDGE_UI_REAL") != "1", reason="Private archive"
)
def test_archive_reconciliation():
    assert v.audit() == json.loads(v.REPORT.read_text())
