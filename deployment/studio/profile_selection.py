"""EXP-122. Reconcile the public receipt by default. Measuring needs a new private file."""

import argparse
import json
from pathlib import Path

import numpy as np
from threadpoolctl import threadpool_limits

from data_pipeline.aotm import file_hash
from deployment.sprint.collect import DEPTH
from deployment.sprint.host import application
from deployment.sprint.serve import Demo
from deployment.studio.selection import Balanced
from mlops.bundle import require
from retrieval.modalities import fuse
from retrieval.offline import topk

ROOT = Path("experiments/results/studio_v1")
BINDINGS = (
    "docs/studio_retrieval_protocol.md",
    "deployment/studio/profile_selection.py",
    "deployment/studio/selection.py",
    "deployment/studio/server_fast.py",
    "deployment/studio/model.py",
    "deployment/studio/server.py",
    "deployment/sprint/serve.py",
    "deployment/sprint/fusion.py",
    "reranking/sprint.py",
    "retrieval/modalities.py",
    "retrieval/offline.py",
    "retrieval/release_policy.py",
    "scripts/studio_selection.cjs",
)
CPU = ("original_retrieval", "original_total", "partial_retrieval", "partial_total")
WEB = ("retrieval", "server", "browser")


def cases():
    rng = np.random.default_rng(1222026)
    seen = set()
    for i in range(210):
        lo, hi = (1000, 85051) if i % 2 else (0, 1000)
        while True:
            ends = tuple(map(int, lo + rng.choice(hi - lo, 2, replace=False)))
            if ends not in seen:
                seen.add(ends)
                yield ends
                break


def verify_lists(candidate, a, d):
    """Independent full-catalog oracle, outside both timers."""
    demo = candidate.demo
    with demo.lock, threadpool_limits(limits=1):
        _, channels, pools = candidate.retrieve(a, d)
        scores = demo.s.snapshot.scores(a, d)
        for j, graph in enumerate(demo.graph(a, d)):
            expected = (topk(scores[j], DEPTH, (a, d)), graph)
            for actual, reference in zip(channels[j], expected, strict=True):
                require(np.array_equal(actual, reference), "Channel mismatch")
            require(
                np.array_equal(pools[j], fuse(expected, demo.s.n, 100, (a, d))),
                "Pool mismatch",
            )


def measure(log):
    original = Demo(application().service)
    require(original.s.n == 85051 and DEPTH == 1000, "Unexpected catalog")
    partial = Balanced(original)
    for i, ends in enumerate(cases(), start=-10):
        models = (original, partial) if i % 4 < 2 else (partial, original)
        results = {m: m.request(*ends) for m in models}
        reference = results[original]["slate"]
        require(
            reference == results[partial]["slate"]
            and len({tuple(row["path"]) for row in reference}) == 5
            and all(len(set(row["path"])) == 4 for row in reference),
            "Display or evidence mismatch",
        )
        if i < 0:
            continue
        verify_lists(partial, *ends)
        log["rows"].append(
            [
                round(results[model][key], 6)
                for model in (original, partial)
                for key in ("retrieval_ms", "total_ms")
            ]
        )
    log["complete"] = True


def matrix(rows, count, width):
    require(
        type(rows) is list
        and len(rows) == count
        and all(
            type(r) is list
            and len(r) == width
            and all(type(x) in (float, int) and np.isfinite(x) and x > 0 for x in r)
            for r in rows
        ),
        "Unexpected receipt shape or clock",
    )
    return np.array(rows, dtype=float)


def percentiles(data, names):
    q = np.quantile(data, [0.50, 0.95, 0.99], axis=0, method="inverted_cdf")
    return dict(zip(names, q.T.round(4).tolist(), strict=True))


def summary(cpu, browser):
    data = matrix(cpu, 200, 4)
    web = matrix(browser, 20, 3)
    require(
        np.all(data[:, ::2] <= data[:, 1::2]) and np.all(web[:, 0] <= web[:, 1]),
        "Inconsistent clocks",
    )
    savings = data[:, 0] - data[:, 2]
    rng = np.random.default_rng(122)
    samples = np.hstack(
        [rng.choice(g, (10000, 100)) for g in (savings[::2], savings[1::2])]
    )
    interval = np.quantile(np.median(samples, axis=1), [0.025, 0.975])
    return {
        "first_1000": percentiles(data[::2], CPU),
        "remaining": percentiles(data[1::2], CPU),
        "all": percentiles(data, CPU),
        "median_retrieval_saved": round(float(np.median(savings)), 4),
        "paired_ci95": interval.round(4).tolist(),
        "web": percentiles(web, WEB),
    }


def verify(report):
    require(
        set(report) == {"hashes", "cpu", "browser", "summary_ms"}
        and report["hashes"] == {p: file_hash(p) for p in BINDINGS},
        "Source drift",
    )
    cpu, browser = report["cpu"], report["browser"]
    require(
        set(cpu) == {"complete", "rows"}
        and cpu["complete"] is True
        and set(browser) == {"complete", "rows", "chrome", "playwright"}
        and browser["complete"] is True
        and browser["chrome"] == "159.0.8154.59"
        and browser["playwright"] == "1.57.0",
        "Incomplete receipt",
    )
    actual = summary(cpu["rows"], browser["rows"])
    require(actual == report["summary_ms"], "Summary drift")
    return actual


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--measure", type=Path, metavar="PRIVATE_FILE")
    group.add_argument(
        "--combine", type=Path, nargs=3, metavar=("CPU", "BROWSER", "OUT")
    )
    args = parser.parse_args()
    if args.measure:
        require(
            Path("artifacts").resolve() in args.measure.resolve().parents,
            "Private log only",
        )
        with args.measure.open("x") as stream:
            log = {"complete": False, "rows": []}
            try:
                measure(log)
            finally:
                json.dump(log, stream)
        print("200 paired requests matched on all channels, pools and displays.")
        return
    if args.combine:
        cpu, browser, out = args.combine
        report = {
            "hashes": {p: file_hash(p) for p in BINDINGS},
            "cpu": json.loads(cpu.read_text()),
            "browser": json.loads(browser.read_text()),
        }
        report["summary_ms"] = summary(report["cpu"]["rows"], report["browser"]["rows"])
        verify(report)
        with out.open("x") as stream:
            json.dump(report, stream, separators=(",", ":"), allow_nan=False)
            stream.write("\n")
    else:
        report = json.loads((ROOT / "selection.json").read_text())
    print(json.dumps(verify(report), indent=2))


if __name__ == "__main__":
    main()
