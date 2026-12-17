"""Read-only preflight for Studio and its evidence. No scoring or study actions."""

import argparse
import json
import math
from http.client import HTTPConnection, HTTPException
from pathlib import Path

from data_pipeline.aotm import file_hash
from deployment.day11.audit import FREEZE, FREEZE_SHA
from deployment.studio.evidence import ROOT, cards, read
from mlops.bundle import require

QUALITY = ROOT / "quality_v1"
WARM = ("blend", "boost", "distinct", "discover")
CHROME = "159.0.8154.59"
SOURCES = {
    "scripts/studio_browser.cjs",
    "docs/studio_protocol.md",
    "deployment/quality/distinct.py",
    *(
        "deployment/studio/" + item
        for item in (
            "model.py",
            "server.py",
            "contract.py",
            "evidence.py",
            "web/app.js",
            "web/index.html",
            "web/app.css",
            "web/sleeve.svg",
        )
    ),
}


def timings(report):
    require(
        set(report)
        == {
            "version",
            "chrome",
            "playwright",
            "sources",
            "navigation",
            "rows",
            "summary",
            "errors",
            "complete",
        }
        and report["version"] == "studio/1"
        and report["chrome"] == CHROME
        and report["playwright"] == "1.57.0"
        and report["complete"] is True
        and report["errors"] == 0
        and set(report["sources"]) == SOURCES
        and all(file_hash(p) == report["sources"][p] for p in SOURCES),
        "Invalid receipt or source drift",
    )
    series = {}
    expected = [
        (j + 1, WARM[(j + k) % 4], repeat)
        for j in range(30)
        for k in range(4)
        for repeat in (False, True)
    ]
    expected.extend(
        (i, mode, False) for mode in ("tags", "popular") for i in range(1, 31)
    )
    clocks = {"browser_ms", "server_ms"}
    for row, (number, mode, repeat) in zip(
        [report["navigation"], *report["rows"]],
        [(0, "blend", False), *expected],
        strict=True,
    ):
        fields = {"requested", "route", "cached", "fallback", "complete"} | clocks
        if number:
            fields.update(("case", "repeat"))
        require(
            set(row) == fields
            and row["requested"] == row["route"] == mode
            and row["fallback"] is False
            and row["complete"] is True
            and row["cached"] is repeat
            and row.get("repeat", False) is repeat
            and row.get("case", 0) == number
            and all(
                type(row[k]) in (int, float) and math.isfinite(row[k]) and row[k] > 0
                for k in clocks
            )
            and row["browser_ms"] >= row["server_ms"],
            "Invalid request observation",
        )
        if number:
            series.setdefault(mode + ("_repeat" if repeat else ""), []).append(row)
    require(set(series) == set(report["summary"]), "Wrong routes")
    for name, rows in series.items():
        stats = {"n": len(rows), "ok": True}
        for clock in clocks:
            values = sorted(row[clock] for row in rows)
            stats[clock] = {
                f"p{q}": values[math.ceil(q * len(rows) / 100) - 1]
                for q in (50, 90, 95, 99)
            }
        require(len(rows) == 30 and report["summary"][name] == stats, "Timing mismatch")


def phases(report):
    """Subtract clocks within each request, then sort the resulting residuals."""
    require(
        set(report) == {"source", "protocol", "build", "rows", "chrome", "complete"}
        and report["source"] == file_hash("scripts/studio_phases.cjs")
        and report["protocol"] == file_hash("docs/studio_phases_protocol.md")
        and report["build"] == file_hash(ROOT / "studio_v1/browser.json")
        and report["chrome"] == CHROME
        and report["complete"] is True
        and len(report["rows"]) == 30,
        "Stage trace provenance",
    )
    stages = ("retrieval_ms", "feature_ms", "ranking_ms", "display_ms")
    values = {
        name: []
        for name in (
            *stages,
            "server_ms",
            "browser_ms",
            "other_server_ms",
            "outside_ms",
        )
    }
    clocks = {*stages, "server_ms", "browser_ms"}
    for row in report["rows"]:
        require(
            set(row) == clocks | {"route", "ready", "cached", "fallback"}
            and row["route"] == "blend"
            and row["ready"] is True
            and row["cached"] is False
            and row["fallback"] is False
            and all(
                type(row[k]) in (int, float) and math.isfinite(row[k]) and row[k] > 0
                for k in clocks
            ),
            "Invalid phase row",
        )
        for name in clocks:
            values[name].append(row[name])
        other = row["server_ms"] - sum(row[k] for k in stages)
        outside = row["browser_ms"] - row["server_ms"]
        require(other >= 0 and outside >= 0, "Inconsistent clocks")
        values["other_server_ms"].append(other)
        values["outside_ms"].append(outside)
    return {
        name: [
            round(sorted(seq)[math.ceil(p * len(seq) / 100) - 1], 3)
            for p in (50, 90, 95, 99)
        ]
        for name, seq in values.items()
    }


def check_freeze():
    require(file_hash(FREEZE) == FREEZE_SHA, "Freeze drift")
    manifest = json.loads(FREEZE.read_text())
    files = manifest["code_hashes"]
    require(
        len(files) == 15 and all(file_hash(p) == digest for p, digest in files.items()),
        "Changed source",
    )
    original = read("protected_evaluation_v1_mps/run_metadata")
    require(
        original["panel_sha256"] == manifest["panel_sha256"]
        and original["freeze_sha256"] == FREEZE_SHA,
        "Existing evaluation manifest drift",
    )


def check_training(base, music, neural):
    """Reconcile the saved internal checks without loading any fitted model."""
    from deployment.quality.music_check import delta
    from deployment.quality.report import METRICS

    def ledger(path):
        with (base / path).open() as f:
            next(f, None)
            return [json.loads(line) for line in f]

    controls = ledger("exp88/check.private")
    size = len(controls)
    require(
        size == len({r["key"] for r in controls}) == 1322
        and size == music["queries"] == neural["playlists"],
        "Training cohort mismatch",
    )
    for report, path, arms, metric in (
        (
            music,
            "music_v1/check.private",
            ("control", "lyrics", "walks", "combined"),
            "recall",
        ),
        (
            neural,
            "listwise_v1/ledger.private",
            ("restricted", "42", "43", "44", "ensemble"),
            "ndcg10",
        ),
    ):
        rows = ledger(path)
        first, last = arms[0], arms[-1]
        require(
            len(rows) == size
            and all(
                r["key"] == c["key"]
                and r[first] == c[first]
                and r["cross"] == c["cross"]
                for r, c in zip(rows, controls, strict=True)
            )
            and sum(r[first]["known_positions"] for r in rows) == report["known"]
            and sum(r["cross"] for r in rows) == report["cross"],
            "Training control drift",
        )
        for arm in arms:
            expected = report[arm]
            values = [r[arm] for r in rows]
            require(
                all(
                    math.isclose(
                        math.fsum(v[k] for v in values) / size,
                        expected[k],
                        rel_tol=1e-12,
                        abs_tol=1e-15,
                    )
                    for k in METRICS
                )
                and sum(v["known_hits"] for v in values) == expected["known_hits"]
                and sum(v["cross_hits"] for v in values) == expected["cross_hits"]
                and sum(v["joint"] for v in values) == expected["joint_count"]
                and sum(v["exact5"] for v in values) == expected["exact5_count"]
                and sum(2 * v["slot_hit10"] for v in values) == expected["hits10"],
                "Training summary drift",
            )
        differences = [r[last][metric] - r[first][metric] for r in rows]
        require(
            delta(differences) == report[f"{last}_minus_{first}"][metric],
            "Training interval drift",
        )
        if report is music:
            require(
                all(
                    sum(r["probe"][k] for r in rows) == v
                    for k, v in music["lyrics_only"].items()
                    if k != "local_ms"
                ),
                "Lyric probe drift",
            )


def check_research(private=False):
    src = Path("deployment/quality")
    for result, source, protocol in (
        ("music", "music_check", "encoder"),
        ("listwise", "listwise_check", "listwise"),
        ("transfer", "transfer", "transfer"),
        ("endpoint_support", "endpoint_support", "endpoint_support"),
        ("distinct", "distinct_check", "distinct"),
    ):
        doc = read("quality_v1/" + result)
        require(doc["source"] == file_hash(src / (source + ".py")), "Source changed")
        path = Path("docs") / (protocol + "_protocol.md")
        if "training" in doc:
            bindings = doc["training"]["binding"]
            require(
                bindings[path.name] == file_hash(path)
                and bindings["context.json"] == file_hash(QUALITY / "context.json")
                and all(
                    file_hash(src / k) == v
                    for k, v in bindings.items()
                    if k.endswith(".py")
                ),
                "Training bindings",
            )
        else:
            require(doc["protocol"] == file_hash(path), "Protocol changed")
    m = read("quality_v1/music")
    net = read("quality_v1/listwise")
    context = read("quality_v1/context")
    transfer = read("quality_v1/transfer")
    shared = read("quality_v1/endpoint_support")
    diverse = read("quality_v1/distinct")
    original = read("quality_v1/curator_sensitivity")
    stage = read("quality_v1/stage_losses")
    require(
        m["control_ledger"] == net["control"] == context["ledger"]
        and m["training"]["split"]
        == net["training"]["train"]
        == context["fit"]["config"]["train_digest"]
        and m["training"]["positives"] == net["training"]["slots"] == 2592
        and transfer["trace"] == read("sprint6_v1/classroom_display")["trace"]
        and transfer["model"] == read("quality_v1/evidence")["run"]["model"]
        and shared["ledgers"] == original["ledger_hashes"]
        and shared["membership"]
        == read("day11_stage1_v1/report")["data"]["history"]["membership_sha256"]
        and diverse["policy"] == file_hash(src / "distinct.py")
        and diverse["inputs"] == file_hash(QUALITY / "stage_losses.json")
        and len(cards()) == 10,
        "Research lineage",
    )
    if not private:
        return
    base = Path("artifacts/quality")
    music = base / "music_v1"
    neural = base / "listwise_v1"
    assets = {
        music / "fit.json": m["fit"],
        music / "check.private": m["ledger"],
        music / "vectors.npy": m["training"]["vectors"],
        neural / "fit.json": net["fit"],
        neural / "scale.npz": net["training"]["scale"],
        neural / "ledger.private": net["ledger"],
        base / "exp88/check.private": context["ledger"],
        base / "exp111/requests.private": transfer["trace"],
        base / "exp84/model.private": transfer["model"],
        base / "exp84/residual.private": shared["ledgers"][0],
        base / "exp84/exp85.private": shared["ledgers"][1],
        base / "bundle/membership.private": shared["membership"],
        base / "funnel/ranks.private": stage["derived"],
        Path("data/raw/mxm_dataset_train.txt.zip"): m["training"]["lyrics"][
            "archive_sha256"
        ],
    }
    for name in ("lyrics", "walks", "combined"):
        assets[music / (name + ".private")] = m["training"]["models"][name]["sha256"]
    for seed in ("42", "43", "44"):
        assets[neural / f"model-{seed}.pt"] = net["training"]["models"][seed]["hash"]
    require(
        all(not p.is_symlink() and file_hash(p) == h for p, h in assets.items()),
        "Private evidence changed",
    )
    check_training(base, m, net)


def live():
    client = HTTPConnection("127.0.0.1", 8506, timeout=4)
    try:
        for path, expected in (
            ("/v1/health", {"version": "studio/1", "ready": True}),
            ("/results.json", cards()),
        ):
            client.request("GET", path)
            reply = client.getresponse()
            require(
                reply.status == 200 and json.loads(reply.read()) == expected,
                "Unexpected server reply",
            )
        for url, name in (
            ("/", "index.html"),
            ("/app.css", "app.css"),
            ("/app.js", "app.js"),
            ("/sleeve.svg", "sleeve.svg"),
        ):
            client.request("GET", url)
            reply = client.getresponse()
            require(
                reply.status == 200
                and reply.read() == (Path(__file__).parent / "web" / name).read_bytes(),
                "Wrong editor assets",
            )
    finally:
        client.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--private",
        action="store_true",
        help="Hash private local artifacts without loading models",
    )
    parser.add_argument(
        "--server", action="store_true", help="Check the local Studio process on 8506"
    )
    args = parser.parse_args()
    checks = [
        ("Frozen sources and original evaluation identifiers", check_freeze),
        ("EXP-114 to 119 and research cards", check_research),
        ("EXP-120 browser measurements", lambda: timings(read("studio_v1/browser"))),
        ("EXP-121 stage breakdown", lambda: phases(read("studio_v1/phases"))),
    ]
    if args.private:
        checks.append(
            (
                "Private hashes, training scores and paired intervals",
                lambda: check_research(True),
            )
        )
    if args.server:
        checks.append(("Studio health, assets and evidence", live))
    failed = False
    for label, test in checks:
        try:
            test()
            print("OK   ", label)
        except (
            OSError,
            TypeError,
            LookupError,
            ValueError,
            ArithmeticError,
            HTTPException,
        ) as err:
            print("FAIL ", label, type(err).__name__)
            failed = True
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
