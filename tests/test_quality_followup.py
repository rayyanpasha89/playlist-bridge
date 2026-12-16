import json
import os
from types import SimpleNamespace

import numpy as np
import pytest
from scipy.sparse import csr_matrix

from data_pipeline.aotm import file_hash
from deployment.quality import directional, display, funnel, sampling
from deployment.quality.report import OUT
from retrieval.release_policy import order_pairs


def test_rank_ledger_guards_and_losses():
    assert funnel.position(np.array([0, 3]), 3) == 2
    assert funnel.position(np.array([3]), -1) == 0
    slot = {
        "rank": 50,
        "rrf": 101,
        "artist": "different",
        "support": "head",
        "raw": 0,
        "mmr": 0,
        "raw_display": 0,
        "mmr_display": 0,
    }
    row = {"slots": [slot, slot], "raw": 5, "mmr": 9}
    data = funnel.summarize([row])
    assert (
        data["pairs"]["displaced"] == 1 and data["positions"]["different"]["gain"] == 2
    )
    assert sum(data["pair_losses_at"].values()) == 1
    with pytest.raises(ValueError):
        funnel.summarize([{**row, "raw": 0}])


def test_artist_transfer_and_correct_orientation():
    m = csr_matrix(([2.0, 4.0], ([0, 1], [2, 2])), shape=(4, 4))
    u = SimpleNamespace(
        artist=np.array([0, 0, 1, 2]),
        known=np.array([1, 1, 1, 0], bool),
        s=SimpleNamespace(n=4, tags=csr_matrix(np.eye(4))),
        pop=np.ones(4),
        artist_pop=np.ones(4),
        by_artist=csr_matrix((3, 2)),
        edges=(m, m.T.tocsr()),
        skips=(m, m.T.tocsr()),
        year=np.array([1990, 1991, 1992, 0]),
    )
    direction = directional.Direction(SimpleNamespace(u=u, scale=np.ones(4)))
    assert direction.signals("next", 0, 1)[0][2] == 6
    assert direction.signals("skip", 1, 2)[1][0] == 6
    assert not direction.signals("next", 1, 1)[0].any()
    x = direction.transitions(np.array([0, 2, 3]), np.array([2, 0, 0]))
    assert np.allclose(x[0, :4], np.log1p([2, 6, 0, 0])) and np.allclose(
        x[1, :4], np.log1p([0, 0, 2, 6])
    )
    assert x[2, 6] == 1


def test_joint_preserves_budget_and_base_policy():
    pools = [np.arange(100), np.arange(50, 150)]
    d = SimpleNamespace(transitions=lambda b, c: np.arange(len(b)))
    model = SimpleNamespace(decision_function=lambda x: np.where(x == 3, 100, 0))
    raw, changed, _, _ = directional.reorder(pools, d, model)
    assert np.array_equal(raw, order_pairs(pools))
    assert np.array_equal(changed[100:], raw[100:])
    assert set(map(tuple, changed[:100])) == set(map(tuple, raw[:100]))
    assert np.array_equal(changed[0], raw[3])


def test_assignment_maximizes_valid_scores_with_locked_first():
    a = np.arange(5)
    b = np.array([5, 1, 2, 3, 4])
    weights = np.eye(5) * 100
    weights[1, 4] = 5
    pairs = display.assign(a, b, weights)
    assert list(pairs[0]) == [0, 5] and pairs[1, 1] == 4
    assert np.all(pairs[:, 0] != pairs[:, 1]) and set(pairs[:, 1]) == set(b)
    with pytest.raises(ValueError):
        display.assign(a, a, weights)


def test_reports_bound_to_code_protocol_and_counts():
    for module in (directional, display, funnel, sampling):
        r = json.loads(module.REPORT.read_text())
        assert r.get("fit", r)["source"] == file_hash(module.__file__)
    d = json.loads(directional.REPORT.read_text())
    assert d["fit"]["protocol"] == file_hash(directional.PROTOCOL)
    assert d["joint"]["known_hits_count"] == d["expanded"]["known_hits_count"]
    assert d["restricted"]["union_hits_count"] == d["archive"]["union_hits_count"]
    a = json.loads(display.REPORT.read_text())
    f = json.loads(funnel.REPORT.read_text())
    assert a["input"] == file_hash(funnel.REPORT)
    assert (
        sum(r["shortlist"] for r in a["pair_subgroups"].values())
        == f["pairs"]["shortlist100"]
    )
    assert a["archive"]["cross"] == f["positions"]["different"]["display"]
    assert a["rank"]["visible"] == a["music"]["visible"] >= a["archive"]["visible"]
    assert f["pair_losses_at"]["union"] == 575 and f["pairs"]["constructed"] == 72


@pytest.mark.skipif(
    os.getenv("PLAYLIST_BRIDGE_UI_REAL") != "1", reason="Optional local ledgers"
)
def test_private_reductions_and_service_parity():
    from deployment.sprint import host, serve

    app = host.application()
    demo = serve.Demo(app.service)
    for policy in ("blend", "mmr", "debias_mmr", "switch", "capped", "logistic_mmr"):
        assert (
            demo.request(0, 1, policy, compact=False)["slate"]
            == demo.request(0, 1, policy)["slate"]
        )
    for root, result, ledger in (
        (directional.PRIVATE, directional.REPORT, "check.private"),
        (sampling.ROOT, sampling.REPORT, "check.private"),
        (funnel.PRIVATE, funnel.REPORT, "ranks.private"),
    ):
        data = json.loads(result.read_text())
        path = root / ledger
        assert file_hash(path) == data.get("derived", data.get("ledger"))
        with path.open() as f:
            next(f)
            rows = [json.loads(line) for line in f]
        assert len(rows) == len({r["key"] for r in rows})
        if result == funnel.REPORT:
            assert funnel.summarize(rows)["pairs"] == data["pairs"]
            continue
        assert len(rows) == 1322
        for name in (
            ("restricted", "expanded", "joint")
            if result == directional.REPORT
            else ("context", "directional")
        ):
            assert (
                sum(r[name]["known_hits"] for r in rows)
                == data[name]["known_hits_count"]
            )
            assert np.mean([r[name]["ndcg10"] for r in rows]) == data[name]["ndcg10"]
    assert not (OUT / "answers.sqlite").exists()
