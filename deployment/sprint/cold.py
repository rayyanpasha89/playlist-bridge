"""Real metadata-only requests and low-support switching checks. No validation labels."""

import json
from time import perf_counter

import numpy as np
from threadpoolctl import threadpool_limits

from data_pipeline.aotm import file_hash
from deployment.day11.audit import COLD, REPLAY, frozen_service
from deployment.day11.catalog import expanded
from deployment.day11.tournament import percentiles
from deployment.sprint.scorecard import BASE, read
from deployment.sprint.serve import ColdRouter, Demo
from mlops.bundle import require


def main():
    s = frozen_service("mps")
    require(
        file_hash(COLD)
        == read(REPLAY)["source_and_catalog_sha256"]["cold_identity_catalog"],
        "Cold identity file",
    )
    t = perf_counter()
    router = ColdRouter(s)
    setup = perf_counter() - t
    ids = set(s.c.songs)
    times = []
    fill = []
    tracks = set()
    for r in expanded():
        require(
            r["song_id"] not in ids and not r["embedding_available"],
            "Cold start overlap",
        )
        text = r.get("artist_name", "") + " " + r.get("title", "")
        t = perf_counter()
        hits = router.route(text)
        times.append(1000 * (perf_counter() - t))
        require(
            len(hits) == len({i for i, _, _ in hits}) == 10
            and all(np.isfinite(x) for _, _, x in hits),
            "Cold slate",
        )
        fill.append(sum(reason == "metadata" for _, reason, _ in hits))
        tracks.update(i for i, _, _ in hits)
        if len(fill) == 200:
            break
    for text in ("", None, "zzzzzzunknownmetadata000"):
        require(
            all(reason == "popularity" for _, reason, _ in router.route(text)),
            "Missing metadata route",
        )
    demo = Demo(s)
    elapsed = []
    low = np.flatnonzero(s.c.popularity < 10)
    rng = np.random.default_rng(42)
    for _ in range(50):
        a, d = map(int, rng.choice(low, 2, replace=False))
        r = demo.request(a, d, "switch")
        require(r["switch_fallbacks"] == 2 and len(r["slate"]) == 5, "Switch contract")
        elapsed.append(r["total_ms"])
    p = demo.cascade.prior
    result = {
        "metadata_only": len(fill),
        "content_matches": sum(x > 0 for x in fill),
        "full_content": sum(x == 10 for x in fill),
        "content_positions": sum(fill),
        "distinct_tracks": len(tracks),
        "first_ms": times[0],
        "metadata_warm_ms": percentiles(times[1:]),
        "setup_s": setup,
        "unknown_inputs": 3,
        "switch_queries": len(elapsed),
        "switch_warm_ms": percentiles(elapsed[1:]),
        "switch_first_ms": elapsed[0],
        "prior_floor": float(p.min()),
        "clipped_items": int((p == 0.0005).sum()),
    }
    require(len(fill) == 200 and p.min() >= 0.0005, "Coverage")
    with (BASE / "propensities.json").open("x") as f:
        json.dump(p.tolist(), f)
    with (BASE / "cold.json").open("x") as f:
        json.dump(result, f, indent=2)
    print(result)


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        main()
