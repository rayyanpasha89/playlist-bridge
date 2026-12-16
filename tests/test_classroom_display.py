"""Aggregate and synthetic audit controls. No cloud calls, study writes or fitted models."""

import json

import numpy as np
import pytest
from scipy.sparse import csr_matrix

from data_pipeline.aotm import file_hash
from deployment.sprint import archive_trace as trace
from deployment.sprint import classroom_display as display
from deployment.sprint import show_trace


def test_archive_only_and_observers_restore_on_failure(monkeypatch):
    def no_live(*args, **kwargs):
        pytest.fail("No active search client allowed")

    def offline(self, service, live):
        assert not live
        self.clients = []

    monkeypatch.setattr(trace.serve, "Search", no_live)
    monkeypatch.setattr(trace.serve.Demo, "__init__", offline)
    items = {
        (0, j, route): np.array([i])
        for i, (j, route) in enumerate(((0, "A"), (0, "ann"), (1, "A"), (1, "ann")), 20)
    }
    demo = trace.ArchivedDemo(None, [(8, None, None, 9)], items)
    for a, d, reuse in ((8, 9, False), (9, 8, False), (8, 9, True)):
        demo.position = -1 if (a, d, reuse) == (8, 9, False) else 0
        with pytest.raises(ValueError, match="Unbound"):
            demo.remote(a, d, reuse=reuse, parallel=False)
    demo.position = 0
    assert demo.remote(8, 9, reuse=False, parallel=False) == (
        [[[20], [21]], [[22], [23]]],
        [],
    )
    previous = trace.serve.compact_fuse, trace.serve.order_pairs

    def fail(*args, **kwargs):
        raise RuntimeError("test interruption")

    monkeypatch.setattr(demo, "request", fail)
    with pytest.raises(RuntimeError, match="interruption"):
        trace.observe(demo, 0)
    assert previous == (trace.serve.compact_fuse, trace.serve.order_pairs)


def test_existing_output_prevents_inference(tmp_path, monkeypatch):
    file = tmp_path / "existing.private"
    file.write_text("unchanged")
    monkeypatch.setattr(trace, "PRIVATE", file)
    monkeypatch.setattr(trace, "REPORT", tmp_path / "missing.json")
    monkeypatch.setattr(trace.sys, "platform", "darwin")
    monkeypatch.setattr(trace.host, "application", lambda: pytest.fail("No inference"))
    with pytest.raises(ValueError, match="Preserve"):
        trace.capture()
    with pytest.raises(ValueError, match="archive changed"):
        display.archive()
    assert file.read_text() == "unchanged" and not trace.REPORT.exists()


def test_reordered_candidates_fail_against_both_digests():
    rows = [{"pools": [[0, 1], [2, 3]]} for _ in range(450)]
    digest = trace.pool_hash(rows)
    proof = {"replay": {"pools_sha256": digest}, "calibrated": {"pool_hash": digest}}
    trace.verify_pools(rows, proof)
    rows[250]["pools"][0].reverse()
    with pytest.raises(ValueError, match="order drift"):
        trace.verify_pools(rows, proof)


@pytest.mark.parametrize(
    "override",
    [
        {"score": float("nan")},
        {"rank": 2},
        {"routes": {"BM25": 2}},
        {"parts": [0.1] * 4},
        {"parts": [0.2] * 5},
        {"parts": [0.1, -0.1, 0.1, 0.2, 0.2]},
    ],
)
def test_explanations_require_exact_channel_and_fused_ranks_and_sum(override):
    ev = {"score": 0.5, "rank": 1, "routes": {"BM25": 1}, "parts": [0.1] * 5}
    args = 8, [8, 9], {"BM25": {8: 1}, "HNSW": {9: 1}}
    display.check_explanation(ev, *args, False)
    display.check_explanation({**ev, "parts": None}, *args, True)
    with pytest.raises(ValueError):
        display.check_explanation({**ev, **override}, *args, False)
    with pytest.raises(ValueError, match="decomposition"):
        display.check_explanation(ev, *args, True)


def test_visibility_counts_duplicates_once_and_preserves_unavailable_targets():
    pairs = np.array(
        [[2, 3], [2, 4], [2, 5], [2, 6], [2, 7]] + [[i, i + 1] for i in range(8, 18)]
    )
    edges = csr_matrix(([1, 2, 1], ([0, 2, 3], [2, 3, 1])), shape=(20, 20))
    artists = [str(i) for i in range(20)]
    metrics = display.observe((0, 2, 8, 1), pairs, artists, edges)
    assert metrics["hits10"] == metrics["positions"] == metrics["by_5"] == 1
    assert metrics["all_observed"] == metrics["middle_observed"] == 1
    assert metrics["distinct"] == 6 and metrics["none_observed"] == 0
    hidden = display.observe((0, -1, 9, 1), pairs, artists, edges)
    assert hidden["hits10"] == 1 and hidden["positions"] == 0
    with pytest.raises(ValueError, match="Underfilled"):
        display.distinct([1] * 20)


def test_visible_example_uses_stable_aliases_and_hides_identifiers(
    tmp_path, monkeypatch, capsys
):
    left, right = 90215, 90216
    ev = {"rank": 1, "routes": {"BM25": 2}, "score": 0.5, "parts": [0.1] * 5}
    step = {
        "path": [88996, left, right, 88777],
        "counts": [0, 2, 3],
        "evidence": [ev, ev],
    }
    row = {
        method: {"ordered": [[left], [right]], "slate": [step]}
        for method in trace.POLICIES
    }
    result = show_trace.render(row, "mmr", 1)
    assert "A → S1 → S2 → D" in result and "BM25 2" in result and "HNSW —" in result
    assert all(str(x) not in result for x in step["path"])
    monkeypatch.setattr(trace, "PRIVATE", tmp_path / "hidden.private")
    monkeypatch.setattr("sys.argv", ["show_trace"])
    assert show_trace.main() == 1
    assert "hidden.private" not in capsys.readouterr().out


def test_stored_counts_and_contrasts_match_public_day12_day13_tables():
    report = json.loads(trace.REPORT.read_text())
    evidence = json.loads(trace.host.EVIDENCE.read_text())
    assert report["source"] == file_hash(display.__file__)
    assert report["bindings"] == trace.bindings()
    assert report["trace"] == display.SEALED
    assert report["requests"] == 1800 and report["explanations"] == 18000
    display.check_metrics(report["all"], evidence)
    for group in (report["all"], report["both_different"]):
        r = group["retrieval"]
        assert r["known_joint"] >= r["union_joint"] >= r["kept100_joint"]
        for name in display.METHODS:
            x = group[name]
            assert x["positions"] <= x["hits10"] <= r["kept100"]
            assert x["exact"] <= x["shortlist"] <= r["kept100_joint"]
            assert (
                x["all_observed"]
                <= x["middle_observed"]
                <= group["playlists"] * 5 - x["none_observed"]
            )
        for label, test in group["contrasts"].items():
            method, base = label.split("_minus_")
            delta = group[method]["by_5"] - group[base]["by_5"]
            assert test["wins"] - test["losses"] == delta
            assert test["wins"] + test["losses"] + test["ties"] == group["playlists"]
            assert test["delta"] == pytest.approx(delta / group["playlists"])
    report["all"]["mmr"]["ndcg10"] += 0.01
    with pytest.raises(ValueError, match="ranking mismatch"):
        display.check_metrics(report["all"], evidence)
