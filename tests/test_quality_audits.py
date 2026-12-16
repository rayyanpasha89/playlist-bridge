import json
from pathlib import Path

import numpy as np
import pytest

from deployment.quality.pair_audit import events, losses
from deployment.sprint import review_notebook
from deployment.sprint.fusion import compact_fuse
from deployment.sprint.interim import graph_cells
from retrieval.modalities import fuse

RESULTS = Path("experiments/results/quality_v1")


def test_diagnostic_funnels_and_historical_integrity():
    audit = json.loads((RESULTS / "pair_audit.json").read_text())
    prior = json.loads((RESULTS / "evidence.json").read_text())["panels"]["residual"][
        "routes"
    ]["boost_mmr"]
    other = json.loads((RESULTS / "exposure.json").read_text())["boost"]
    for panel, ref in zip(("first", "second"), (prior, other), strict=True):
        counts = audit[panel]["counts"]
        assert counts["queries"] == 1000
        assert counts["hits10"] == ref["hits10"]
        assert counts["joint100"] == round(1000 * ref["joint"])
        assert counts["exact5"] == round(1000 * ref["exact5"])
        assert counts["seen_middle"] <= counts["warm_pair"]
        assert losses(counts) == audit[panel]["lost_pairs"]
    depth = json.loads((RESULTS / "depth_audit.json").read_text())
    proof = json.loads((RESULTS.parent / "sprint6_v1/evidence.json").read_text())[
        "replay"
    ]
    assert proof["pools_sha256"] == depth["pools_sha256"]
    assert depth["depths"]["1000"]["identical_lists"] == 2 * depth["queries"] == 900


def test_unknowns_are_not_indexed_and_inconsistent_output_fails():
    record = {
        "joint": 0,
        "exact5": 0,
        "exact10": 0,
        "known_positions": 1,
        "known_hits": 1,
        "slot_hit10": 0.5,
        "ids": list(range(3, 23)),
    }
    row = {"boost": {"mmr": record}, "channels": [[], ["tags"]]}
    assert events((1, -1, 13, 2), row, True, None)["warm_pair"] == 0
    record["exact5"] = 1
    with pytest.raises(ValueError, match="Nested"):
        events((1, -1, 13, 2), row, True, None)


def test_compact_fusion_matches_dense_including_ties_and_sparse_graph():
    rng = np.random.default_rng(42)
    for n in (8, 101, 2500):
        for length in (0, 1, 5, 1000):
            for _ in range(3):
                channels = [rng.permutation(n)[:k] for k in [1000, 1000, length]]
                assert np.array_equal(
                    compact_fuse(channels), fuse(channels, n, 100, ())
                )
    groups = [[7, 1], [1, 7], []]
    assert compact_fuse(groups).tolist() == [1, 7]


def test_notebook_contains_only_approved_read_cells(monkeypatch):
    commands = graph_cells("TEST_lab", "pb1:t:000000")
    monkeypatch.setattr(review_notebook, "graph_demo", lambda: (commands, []))
    cells = [c for c in review_notebook.notebook()["cells"] if c["cell_type"] == "code"]
    assert [c["source"] for c in cells] == list(commands.values())
    assert all(not c["outputs"] and c["execution_count"] is None for c in cells)
