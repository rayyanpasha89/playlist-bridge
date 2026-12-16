"""Guard chronological sampling, channel direction, display, and scored evidence."""

import csv
import json
import os
from types import SimpleNamespace

import numpy as np
import pytest
from scipy.sparse import csr_matrix, eye

from deployment.quality.candidates import FEATURES, Union, best
from deployment.quality.cohorts import sample
from deployment.quality.evaluate import assess, rank
from deployment.quality.exposure import fifth
from deployment.quality.fit import PARAMS, binding
from deployment.quality.report import OUT
from retrieval.playlist_context import Structural


def test_disjoint_source_sampling_and_unknowns():
    records = [
        (1, 11, [list("abcd")]),
        (2, 12, [list("abcd")]),
        (3, 13, [list("aefd")]),
        (4, 13, [list("aghz")]),
        (5, 14, [list("az"), list("bd")]),
        (6, 15, [list("axyd")]),
    ]
    args = ({"a": 0, "d": 1, "z": 2}, {11}, 1000)
    chosen, n = sample(records, {tuple("axyd")}, *args)
    assert n == 1 and chosen == [(13, (0, -1, -1, 1))]
    assert sample(records[::-1], {tuple("axyd")}, *args) == (chosen, n)


def test_boundary_ties_and_invalid_values():
    values = np.array([1, 3, 1, 1, np.inf, np.nan, -1, 0], float)
    assert best(values, (1,), 2).tolist() == [0, 2]
    assert best(values, (0, 1), positive=False).tolist() == [2, 3, 7, 6]


def fixture():
    n = 120
    membership = eye(n, format="csr", dtype=np.float32)
    edges = csr_matrix(([2.0, 3.0], ([0, 3], [2, 1])), shape=(n, n))
    skips = csr_matrix(([4.0, 5.0], ([0, 2], [3, 1])), shape=(n, n))
    c = SimpleNamespace(popularity=np.ones(n), edges=edges, skips=skips)
    snapshot = SimpleNamespace(
        support=np.ones(n, bool), scores=lambda a, d: np.ones((2, n))
    )
    s = SimpleNamespace(
        n=n, c=c, aa=Structural(membership), tags=membership, snapshot=snapshot
    )
    return s, membership, (np.full(n, ""), np.zeros(n))


def test_no_false_artist_links_or_direction_reversal():
    s, m, static = fixture()
    u = Union(s, m, static)
    slots = list(u.generate(0, 1))
    for (ids, _, features), track, direct, skip in zip(
        slots, (2, 3), (2, 3), (5, 4), strict=True
    ):
        assert len(set(ids)) == 118 and not {0, 1}.intersection(ids)
        values = dict(zip(FEATURES, features[np.searchsorted(ids, track)], strict=True))
        assert (values["direct"], values["skip"]) == (direct, skip)
        for key in (
            "same_near",
            "near_artist",
            "rr_artist",
            "reverse_skip",
            "reverse_direct",
        ):
            assert values[key] == 0
        assert values["near_year_gap"] == -1
    with pytest.raises(ValueError, match="endpoints"):
        list(u.generate(0, 0))
    with pytest.raises(ValueError, match="count"):
        Union(s, m * 2, static)
    with pytest.raises(ValueError, match="Nonfinite"):
        rank(
            slots, SimpleNamespace(decision_function=lambda x: np.full(len(x), np.nan))
        )


def test_unknown_misses_and_budget():
    s, _, _ = fixture()
    pools = [np.arange(2, 102), np.arange(3, 103)]
    q = (0, 2, -1, 1)
    row = assess(s, ["unknown"] * 120, q, pools, 1)["mmr"]
    assert row["recall"] == 0.5 and row["known_positions"] == 1 and row["joint"] == 0
    assert row["precision10"] == 0.05
    with pytest.raises(ValueError, match="pool"):
        assess(s, [], q, [np.arange(100), pools[1]], 0)


def test_fifth_is_bounded_and_preserves_all_pairs():
    pairs = np.arange(210).reshape(-1, 2)
    pairs[100, 0] = 10000
    assert fifth(pairs)[1] == -1
    pairs[99, 0] = 10001
    changed, pos = fifth(pairs)
    assert pos == 100 and np.array_equal(changed[:4], pairs[:4])
    assert changed[4, 0] == 10001 and pairs[4, 0] == 8
    assert np.array_equal(changed[5:100], pairs[4:99])
    assert np.array_equal(changed[100:], pairs[100:])
    assert fifth(changed)[1] == 0


def test_aggregate_reconciliation():
    proof = json.loads((OUT / "evidence.json").read_text())
    second = json.loads((OUT / "exposure.json").read_text())
    assert proof["fit"]["binding"] == binding() and proof["fit"]["params"] == PARAMS
    assert proof["fit"]["stop"] == proof["run"]["panel"]["start"]
    assert proof["run"]["panel"]["excluded"] == 1650
    assert proof["run"]["panel"]["sha256"] != second["panel"]
    assert proof["fit"]["sha256_model"] == proof["run"]["model"] == second["model"]
    with (OUT / "scores.csv").open() as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == 22
    for row in rows:
        panel = proof["panels"][row["cohort"]]
        route = panel["routes"][row["route"]]
        n = int(row["n"])
        assert panel["cold_misses"] + panel["known"] == 2 * n
        assert int(row["hits100"]) == route["hits"] <= panel["known"]
        assert int(row["hits10"]) == route["hits10"] <= route["hits"]
        assert float(row["recall"]) == pytest.approx(route["hits"] / (2 * n))
        assert float(row["precision10"]) == pytest.approx(route["hits10"] / (20 * n))
    assert second["boost"]["hits"] == second["reserve"]["hits"]
    assert (
        second["changed"]
        + second["unavailable"]
        + round(second["boost"]["any_tail"] * second["n"])
        == second["n"]
    )
    assert second["reserve_minus_boost"]["any_tail"]["mean"] == pytest.approx(
        second["changed"] / second["n"]
    )


@pytest.mark.skipif(
    os.getenv("PLAYLIST_BRIDGE_UI_REAL") != "1", reason="Local EXP-84 model required"
)
def test_quality_demo(monkeypatch, tmp_path):
    from streamlit.testing.v1 import AppTest

    from deployment.day11.audit import CATALOG
    from deployment.quality import ui
    from deployment.sprint import telemetry

    monkeypatch.setattr(telemetry, "LOG", tmp_path / "events.jsonl")
    with CATALOG.open() as f:
        rows = csv.DictReader(f)
        names = [
            r["title"] + " — " + r["artist_name"] for r in (next(rows), next(rows))
        ]
    at = AppTest.from_file("../app/app.py", default_timeout=120).run()
    at.selectbox(key="demo_mode").set_value("Quality experiment").run()
    assert at.button(key="quality_generate").disabled
    at.text_input(key="a_query").set_value(names[0])
    at.text_input(key="d_query").set_value(names[1]).run()
    paths = []
    for reserve in (False, True):
        at.toggle(key="quality_tail").set_value(reserve).run()
        at.button(key="quality_generate").click().run()
        assert not at.exception and not at.error
        bridges = at.session_state["quality_result"][1]["bridges"]
        assert len(bridges) == 5
        paths.append([row["path"] for row in bridges])
        for row in bridges:
            assert len(set(row["path"])) == 4 and len(row["counts"]) == 3
            assert all(f["channels"] and 1 <= f["rank"] <= 100 for f in row["facts"])
    assert paths[0][:4] == paths[1][:4]

    def fail(*args):
        raise ValueError("private")

    monkeypatch.setattr(ui, "challenger", fail)
    at.button(key="quality_generate").click().run()
    assert at.warning and not at.exception and "quality_result" not in at.session_state


def test_private_boundaries_and_published_error_slices():
    from data_pipeline.aotm import file_hash
    from deployment.quality import evaluate, exposure

    first = json.loads((OUT / "evidence.json").read_text())
    second = json.loads((OUT / "exposure.json").read_text())
    audit = json.loads((OUT / "diagnostics.json").read_text())
    assert file_hash(evaluate.__file__) == first["run"]["source"]
    assert file_hash(exposure.__file__) == second["source"]
    for group in ("support", "artist"):
        rows = audit[group].values()
        assert sum(row["positions"] for row in rows) == 2000
        assert (
            sum(row["boost"] for row in rows)
            == first["panels"]["residual"]["routes"]["boost_mmr"]["hits10"]
        )
    assert audit["support"]["unknown"]["union"] == 0
    assert sum(audit["second_query_top10"].values()) == second["n"]
