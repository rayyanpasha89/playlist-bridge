"""EXP-107. Matched Streamlit CPU reruns with and without the cached application."""

import json
import os
import platform
import tempfile
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter
from unittest.mock import patch

import numpy as np
import streamlit as st
from streamlit.testing.v1 import AppTest

from data_pipeline.aotm import file_hash
from deployment.sprint import host, telemetry
from mlops.bundle import require

ROOT = Path(__file__).resolve().parents[2]
APP = ROOT / "app/app.py"
PROTOCOL = ROOT / "docs/cache_protocol.md"
REPORT = ROOT / "experiments/results/sprint6_v1/resource_cache.json"


def summarize(rows):
    # Axis order is [paired request, miss/hit, rerun/backend].
    x = np.array(rows, dtype=float)
    require(
        x.shape == (20, 2, 2)
        and np.isfinite(x).all()
        and np.all(x > 0)
        and np.all(x[:, :, 0] >= x[:, :, 1]),
        "Invalid timing evidence",
    )

    def distribution(v):
        return {f"p{p}": float(np.percentile(v, p)) for p in (50, 90, 95, 99)}

    ratio = x[:, 0, 0] / x[:, 1, 0]
    resample = np.random.default_rng(42).integers(20, size=(2000, 20))
    return {
        **{
            mode: {
                "rerun_ms": distribution(x[:, i, 0]),
                "backend_ms": distribution(x[:, i, 1]),
            }
            for i, mode in enumerate(("miss", "hit"))
        },
        "median_ratio": float(np.median(ratio)),
        "ci95": np.percentile(np.median(ratio[resample], axis=1), [2.5, 97.5]).tolist(),
        "over_20x": bool(np.median(ratio) > 20),
        "below_25ms": bool(np.percentile(x[:, 1, 0], 95) < 25),
    }


def endpoints(app):
    chosen = []
    for i in map(int, np.random.default_rng(42).permutation(2500)):
        label = app.labels[i]
        if label and i in app.search(label) and label not in {t for _, t in chosen}:
            chosen.append((i, label))
            if len(chosen) == 40:
                return chosen
    raise ValueError("Insufficient searchable inputs")


def measure():
    loader = host.application
    calls = 0
    selected = []

    def counted():
        nonlocal calls, selected
        obj = loader()
        calls += 1
        if not selected:
            selected = endpoints(obj)
        return obj

    rows = []
    with patch.object(host, "application", counted):
        at = AppTest.from_file(str(APP), default_timeout=120).run()
        require(calls == 1 and not at.exception and not at.error, "Startup failure")
        for i in range(20):
            (a, left), (d, right) = selected[2 * i : 2 * i + 2]
            at.text_input(key="a_query").set_value(left)
            at.text_input(key="d_query").set_value(right).run()
            at.selectbox(key="a_select").set_value(a)
            at.selectbox(key="d_select").set_value(d).run()
            if i == 0:
                at.button(key="generate_bridges").click().run()
                require(not at.exception and not at.error, "Warm-up failed")
            timings, slates = {}, []
            for miss in (True, False) if i % 2 == 0 else (False, True):
                if miss:
                    st.cache_resource.clear()
                before = calls
                last = at.session_state["impression"][0]
                start = perf_counter()
                at.button(key="generate_bridges").click().run()
                elapsed = (perf_counter() - start) * 1000
                require(
                    calls - before == int(miss)
                    and not at.exception
                    and not at.error
                    and at.session_state["impression"][0] != last,
                    "Rerun or cache state mismatch",
                )
                sig, result, _ = at.session_state["bridge_result"]
                require(
                    sig == (a, d, "mlp_aa_tags", 100, 0.25, False)
                    and len(result["bridges"]) == 5,
                    "Changed policy",
                )
                slates.append((result["candidate_ids"], result["bridges"]))
                timings[miss] = [elapsed, result["timing"]["total_ms"]]
            require(slates[0] == slates[1], "Display or candidate drift")
            rows.append([timings[True], timings[False]])
    require(calls == 21, "Unexpected loader calls")
    return rows


def bindings():
    return {
        p.name: file_hash(p)
        for p in (Path(__file__), APP, PROTOCOL, Path(host.__file__))
    }


def verify(saved):
    require(
        saved["inputs"] == bindings()
        and saved["matches"] == 20
        and saved["events"] == 41
        and saved["summary"] == summarize(saved["paired_ms"]),
        "Profile evidence changed",
    )


def main():
    if REPORT.exists():
        verify(json.loads(REPORT.read_text()))
        print("Reconciled the saved profile without starting Streamlit")
        return
    require(Path.cwd() == ROOT, "Run from checkout root")
    start = datetime.now(UTC).isoformat()
    with (
        tempfile.TemporaryDirectory() as tmp,
        patch.dict(
            os.environ,
            PB_BUNDLE_ONLY="yes",
            PB_STUDY="",
            PB_DEMO_LIVE="no",
            PB_QUALITY_BUNDLE="no",
            STREAMLIT_BROWSER_GATHER_USAGE_STATS="false",
        ),
        patch.object(telemetry, "LOG", Path(tmp) / "test.jsonl"),
    ):
        rows = measure()
        events = [json.loads(line) for line in telemetry.LOG.read_text().splitlines()]
        require(all(e["event"] == "impression" for e in events), "Unexpected feedback")
    saved = {
        "inputs": bindings(),
        "started_utc": start,
        "finished_utc": datetime.now(UTC).isoformat(),
        "python": platform.python_version(),
        "streamlit": st.__version__,
        "platform": [platform.system(), platform.machine()],
        "device": "cpu",
        "seed": 42,
        "bootstrap_draws": 2000,
        "events": len(events),
        "matches": len(rows),
        "summary": summarize(rows),
        "paired_ms": rows,
    }
    verify(saved)
    with REPORT.open("x") as f:
        print(json.dumps(saved, indent=2, allow_nan=False), file=f)
    print(saved["summary"])


if __name__ == "__main__":
    main()
