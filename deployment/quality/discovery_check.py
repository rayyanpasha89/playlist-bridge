"""EXP-110 selection pass. Archive both choices before resolving any cold labels."""

import argparse
import json
import os
import resource
import sys
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter

from data_pipeline.aotm import file_hash
from deployment.quality import (
    cohorts,
    curator_audit,
    visibility,
)
from deployment.quality import cold_discovery as cold
from mlops.bundle import require

PRIVATE = Path("artifacts/quality/exp110/selections.private")
PROTOCOL = Path("docs/cold_discovery_protocol.md")
OUT = curator_audit.OUT / "cold_discovery.json"


def read(path):
    return json.loads(path.read_text())


def bindings():
    return {
        str(p.resolve().relative_to(Path.cwd())): file_hash(p)
        for p in (
            PROTOCOL,
            Path(__file__),
            Path(cold.__file__),
            Path("experiments/cold_retrieval.py"),
            cold.REPLAY,
            visibility.EXPOSURE,
            curator_audit.REPORT,
            visibility.REPORT,
        )
    }


def originals():
    first = read(curator_audit.OUT / "evidence.json")
    second = read(visibility.EXPOSURE)
    authors = read(curator_audit.REPORT)
    require(
        file_hash(curator_audit.SECOND)
        == second["ledger"]
        == authors["ledger_hashes"][1]
        and file_hash(curator_audit.__file__) == authors["source"]
        and file_hash(cohorts.__file__) == first["fit"]["binding"]["cohorts.py"]
        and first["run"]["model"] == second["model"],
        "Archive mismatch",
    )
    panel = list(curator_audit.recover(first["run"]["panel"], second["panel"]))[1000:]
    with curator_audit.SECOND.open() as f:
        require(
            json.loads(next(f)) == {k: second[k] for k in ("model", "source", "panel")},
            "Wrong header",
        )
        for (q, key, _), line in zip(panel, f, strict=True):
            row = json.loads(line)
            require(row["key"] == cohorts.digest(q), "Query order")
            yield q, key, row["boost"]["display"]


def select():
    require(sys.platform == "darwin", "Mac RSS units required")
    require(not PRIVATE.exists() and not OUT.exists(), "Preserve the original trial")
    start = perf_counter()
    index = cold.Discovery()
    setup = perf_counter() - start
    rows = []
    for (a, _, _, d), _, shown in originals():
        request = cohorts.digest([a, d, shown])
        t = perf_counter()
        chosen = index.choose(a, d, shown, compare=True)
        rows.append(
            {
                "input": request,
                "choice": chosen,
                "ms": 1000 * (perf_counter() - t),
            }
        )
    require(len(rows) == 1000, "Wrong request count")
    result = {
        "rows": rows,
        "binding": bindings(),
        "index_bytes": index.index_bytes,
        "prepared_s": setup,
        "peak_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        "timestamp": datetime.now(UTC).isoformat(),
    }
    PRIVATE.parent.mkdir(exist_ok=True, parents=True, mode=0o700)
    with PRIVATE.open("x") as f:
        os.fchmod(f.fileno(), 0o600)
        print(json.dumps(result, allow_nan=False), file=f)
    print("Sealed 1,000 local choices", file_hash(PRIVATE))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--select", action="store_true", required=True)
    parser.parse_args()
    select()
