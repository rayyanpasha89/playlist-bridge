"""Read only the named warm index. Checkpoint each request privately without labels."""

import csv
import hashlib
import json
import os
import threading
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from time import perf_counter

from data_pipeline.aotm import file_hash, load_corpus
from deployment.day11.audit import ARCHIVE, CATALOG, REPLAY, frozen_service
from deployment.day11.catalog import queries
from deployment.day11.search import FIELDS, Search, lexical, vector
from mlops.bundle import require

DEPTH = 1000
ROUTES = (*FIELDS, "ann")


def development(service):
    prior = json.loads(REPLAY.read_text())
    require(
        file_hash(ARCHIVE) == prior["source_and_catalog_sha256"]["aotm"], "Source drift"
    )
    c = load_corpus(ARCHIVE, 1000000, 450, endpoint_catalog_size=2500)
    require(
        c.songs == service.c.songs
        and len(c.validation) == 450
        and hashlib.sha256(json.dumps(c.validation).encode()).hexdigest()
        == prior["panel_sha256"],
        "Development alignment",
    )
    return c.validation


def texts():
    with CATALOG.open(newline="") as f:
        return [
            (r["artist_name"] + " " + r["title"]).strip()
            or r["fallback_text"]
            or "unknown"
            for r in csv.DictReader(f)
        ]


def collect(root):
    client = Search("warm", cloud=True)
    require(
        client.index == os.environ["PB_SEARCH_BENCHMARK"],
        "Named search benchmark approval required",
    )
    client.version()
    client.inspect(85051)
    service = frozen_service()
    cohort = development(service)
    ids = service.c.songs
    idx = {s: i for i, s in enumerate(ids)}
    docs = texts()
    require(root.name == "search-" + os.environ["PB_RUN"], "Wrong checkpoint")
    root.mkdir(exist_ok=True, parents=True, mode=0o700)
    require(not (root / "done.json").exists(), "Already complete")
    prior = root / "search.private"
    binding = root / "binding.private"
    expected = {
        "index": client.index,
        "catalog": file_hash(CATALOG),
        "panel": json.loads(REPLAY.read_text())["panel_sha256"],
        "source": file_hash(Path(__file__)),
    }
    if binding.exists():
        require(
            json.loads(binding.read_text()) == expected, "Mismatched resume parameters"
        )
    else:
        require(not prior.exists(), "Unbound checkpoint")
        with binding.open("x") as f:
            json.dump(expected, f)
    seen = set()
    if prior.exists():
        with prior.open() as f:
            for line in f:
                row = json.loads(line)
                key = row["i"], row["slot"], row["key"]
                require(
                    key not in seen
                    and 0 <= key[0] < len(cohort)
                    and key[1] in (0, 1)
                    and key[2] in ROUTES
                    and line.endswith("\n"),
                    "Damaged checkpoint",
                )
                seen.add(key)
    local = threading.local()

    def read(task):
        i, slot, key, payload, excluded = task
        if not hasattr(local, "client"):
            local.client = Search("warm", cloud=True)
        found, metrics = local.client.search(payload)
        require(not set(found).intersection(excluded), "Endpoint leak")
        return dict(i=i, slot=slot, key=key, items=[idx[s] for s in found], **metrics)

    def tasks(i):
        a, _, _, d = cohort[i]
        exclude = [ids[a], ids[d]]
        q = queries(service, a, d)
        for offset in range(len(ROUTES)):
            key = ROUTES[(i + offset) % len(ROUTES)]
            for slot, (x, y) in enumerate(((a, d), (d, a))):
                payload = (
                    vector(q[slot], DEPTH, exclude)
                    if key == "ann"
                    else lexical([(docs[x], 2), (docs[y], 1)], key, DEPTH, exclude)
                )
                if (i, slot, key) not in seen:
                    yield i, slot, key, payload, exclude

    started = perf_counter()
    with (
        ThreadPoolExecutor(max_workers=2) as pool,
        (root / "search.private").open("a") as log,
    ):
        for i in range(len(cohort)):
            for row in pool.map(read, tasks(i)):
                log.write(json.dumps(row, separators=(",", ":")) + "\n")
                log.flush()
            if (i + 1) % 25 == 0:
                print(
                    i + 1, "pairs", round(perf_counter() - started, 2), "s", flush=True
                )
    (root / "done.json").write_text(
        json.dumps(
            {
                "resumed": len(seen),
                "final_segment_seconds": perf_counter() - started,
                "requests": len(cohort) * 10,
                "hash": file_hash(root / "search.private"),
                "cohort": json.loads(REPLAY.read_text())["panel_sha256"],
                "source": file_hash(Path(__file__)),
            }
        )
    )


if __name__ == "__main__":
    collect(Path("artifacts/day11") / ("search-" + os.environ["PB_RUN"]))
