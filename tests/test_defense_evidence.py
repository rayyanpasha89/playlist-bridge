"""Public aggregate checks. Never load models, playlist records or query labels."""

import json
from collections import Counter

import pytest

from deployment.sprint import defense


def test_reproduce_dashboard_and_csv():
    for path, content in defense.documents().items():
        assert path.read_bytes() == content.encode()
    html = (defense.QUALITY / "defense.html").read_text()
    data = json.loads(html.split("const data=", 1)[1].split(";\n", 1)[0])
    assert data["rows"] == defense.tournament()
    assert data["latency"] == [32.99, 16.82, 531.06, 27.90]
    assert data["resources"]["Warm primary index"] == 576095037
    assert data["resources"]["With optional challenger"] == 189416352
    assert data["parameters"] == {"mlp": 164352, "transformer": 298752}
    assert "https://" not in html and "http://" not in html


def test_panels_scopes_and_denominators():
    rows = defense.table(defense.QUALITY / "tournament.csv")
    assert Counter(r["panel"] for r in rows) == {
        "Original": 57,
        "Validation 1": 6,
        "Validation 2": 3,
        "Protected": 1,
    }
    assert len({(r["panel"], r["stage"], r["method"]) for r in rows}) == 67
    for r in rows:
        assert r["coverage_basis"] and r["timing_scope"]
        assert (defense.RESULTS / r["evidence"]).is_file()
        assert (r["panel"] == "Protected") == (r["method"] == "warm-v1")
        assert (r["panel"] == "Protected") == r["evidence"].startswith("protected_")
        n = int(r["queries"])
        assert n == (450 if r["panel"] == "Original" else 1000)
        assert 0 <= float(r["joint100"]) <= float(r["recall100"]) <= 1
        for key, denominator in [
            ("recall100", n * 2),
            ("joint100", n),
            ("precision10", n * 20),
            ("exact5", n),
        ]:
            if r[key]:
                count = float(r[key]) * denominator
                assert count == pytest.approx(round(count))
    pools = [r for r in rows if r["stage"] == "Same pools"]
    assert len(pools) == 14
    assert all(r["timing_scope"] == "ranking only" for r in pools)
    assert all(float(r["recall100"]) == pytest.approx(107 / 900) for r in pools)
    assert all(float(r["joint100"]) == pytest.approx(24 / 450) for r in pools)
    assert all(float(r["exact5"]) == 0 for r in pools)


def test_losses_reconcile_across_independent_reports():
    stages = defense.read(defense.QUALITY / "stage_losses.json")
    groups = defense.read(defense.QUALITY / "assignment.json")["pair_subgroups"]
    p, s = stages["pairs"], stages["positions"]["all"]
    assert p["n"] == p["mmr5"] + sum(stages["pair_losses_at"].values()) == 1000
    assert p["raw5"] - p["displaced"] + p["rescued"] == p["mmr5"]
    assert s["rank101_200"] + s["rank_over200"] == s["union"] - s["boost100"]
    assert s["rrf100"] + s["gain"] - s["loss"] == s["boost100"]
    for key, stage in [
        ("n", "n"),
        ("union", "union"),
        ("joint", "boost100"),
        ("shortlist", "shortlist100"),
        ("exact", "mmr5"),
    ]:
        assert sum(g[key] for g in groups.values()) == p[stage]
    assert groups["same_same"]["shortlist"] == p["shortlist100"] == 13
    assert groups["different_different"]["n"] == 588
    assert groups["different_different"]["joint"] == 22
    row = next(
        r
        for r in defense.tournament()
        if r["panel"] == "Validation 1" and r["method"] == "boost_mmr"
    )
    for metric, numerator, denominator in [
        ("recall100", s["boost100"], s["n"]),
        ("joint100", p["boost100"], p["n"]),
        ("exact5", p["mmr5"], p["n"]),
    ]:
        assert float(row[metric]) == pytest.approx(numerator / denominator)


def test_display_chart_uses_only_reconciled_aggregates():
    html = (defense.QUALITY / "visible.html").read_text()
    assert "http://" not in html and "https://" not in html
    data = json.loads(html.split("const data=", 1)[1].split(";\n", 1)[0])
    exposure = defense.read(defense.QUALITY / "exposure.json")
    assert data == {
        "groups": defense.read(defense.QUALITY / "visibility.json")["groups"],
        "retrieval": {
            name: [exposure[name]["hits"], exposure[name]["hits10"]]
            for name in ("reference", "boost", "reserve")
        },
    }
