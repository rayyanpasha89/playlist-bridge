"""Compare CPU serving with and without the private training archive. Label-free."""

import json
from time import perf_counter

import numpy as np

from data_pipeline.aotm import file_hash
from deployment.day11.tournament import percentiles
from deployment.quality import demo, storage
from deployment.quality.fit import ROOT
from deployment.quality.report import OUT
from deployment.sprint.host import application, inventory
from mlops.bundle import require

REPORT = OUT / "cpu_portability.json"


def run():
    require(not REPORT.exists(), "Preserve CPU comparison")
    app = application()
    start = perf_counter()
    original = demo.Challenger(app)
    raw_init = perf_counter() - start
    if not storage.PATH.exists():
        storage.write(original.union.play)
    start = perf_counter()
    compact = demo.Challenger(app, bundled=True)
    bundle_init = perf_counter() - start
    raw = original.union.play
    require(
        (raw[np.diff(raw.indptr) > 0] != compact.union.play).nnz == 0,
        "Changed membership",
    )
    rng = np.random.default_rng(9018)
    timings = {"archive": [], "bundle": []}
    for i in range(129):
        a, d = map(int, rng.choice(app.service.n, 2, replace=False))
        reserve = bool(i % 2)
        replies = []
        for name, service in (
            (("archive", original), ("bundle", compact))
            if i % 2
            else (("bundle", compact), ("archive", original))
        ):
            result = service.recommend(a, d, reserve)
            timings[name].append(result.pop("ms"))
            replies.append(result)
        require(replies[0] == replies[1], "Challenger serving drift")
    files = [storage.PATH, ROOT / "model.private", ROOT / "fit.json"]
    extra = sum(p.stat().st_size for p in files)
    report = {
        "source": file_hash(__file__),
        "storage": file_hash(storage.__file__),
        "service": file_hash(demo.__file__),
        "assets": {p.name: file_hash(p) for p in files},
        "additional_bytes": extra,
        "private_bytes": inventory()["private_bytes"] + extra,
        "seed": 9018,
        "device": "cpu",
        "matches": 129,
        "reserve_queries": 64,
        "archive_init_s": raw_init,
        "bundle_init_s": bundle_init,
        "first_ms": {k: t[0] for k, t in timings.items()},
        "warm_ms": {k: percentiles(t[1:]) for k, t in timings.items()},
    }
    with REPORT.open("x") as f:
        print(json.dumps(report, indent=2, allow_nan=False), file=f)
    print(report)


if __name__ == "__main__":
    run()
