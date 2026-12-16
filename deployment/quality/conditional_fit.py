"""Fit only the isolated EXP-101 challenger. Hashes bind the later training audit."""

import json
import pickle
import resource
import sys
from datetime import UTC, datetime
from pathlib import Path
from time import perf_counter

from threadpoolctl import threadpool_limits

from data_pipeline.aotm import file_hash
from deployment.quality import conditional, context_fit
from deployment.quality.report import OUT
from mlops.bundle import require

ROOT = context_fit.ROOT.parent / "exp101"
WEIGHTS = ROOT / "model.private"
FIT = ROOT / "fit.json"
PROTOCOL = Path("docs/conditional_artist_protocol.md")
REFERENCE = OUT / "context.json"
REPORT = OUT / "conditional.json"


def binding():
    return {
        "protocol": file_hash(PROTOCOL),
        "source": file_hash(conditional.__file__),
        "fit_source": file_hash(__file__),
        "control": file_hash(REFERENCE),
    }


def inputs():
    proof = json.loads(REFERENCE.read_text())
    ctx, train, cases, split = context_fit.inputs()
    require(
        split == proof["fit"]["config"]
        and (len(train), len(cases), split["rows"]) == (3963, 1322, 56752)
        and split["prefix_end"] < split["holdout_start"] < split["stop"],
        "EXP-88 split or prefix drift",
    )
    return ctx, train, cases, proof


def main():
    require(not ROOT.exists() and not REPORT.exists(), "Preserve EXP-101")
    bound = binding()
    started = datetime.now(UTC).isoformat()
    ctx, train, _, proof = inputs()
    start = perf_counter()
    evidence = conditional.Evidence(ctx)
    table = evidence.tables["conditional"]
    require(table.shape == (4236, 4236), "Unexpected artist support")
    gram_time = perf_counter() - start
    ROOT.mkdir(mode=0o700)
    print("built artist coefficients", round(gram_time, 2), flush=True)
    match = proof["fit"]["expanded"]
    model = conditional.fit(evidence, train, match)
    seconds = perf_counter() - start
    require(binding() == bound, "Source drift during fit")
    with WEIGHTS.open("xb") as stream:
        pickle.dump((model, evidence.mapping, evidence.tables), stream)
    info = {
        **bound,
        "started_utc": started,
        "features_added": list(conditional.COLUMNS),
        "sampled": match["sampled"],
        "hits": match["hits"],
        "prefix_artists": len(table) - 1,
        "supported_songs": int(evidence.supported.sum()),
        "artist_matrix_seconds": gram_time,
        "fit_including_features_seconds": seconds,
        "peak_rss_bytes": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        * (1 if sys.platform == "darwin" else 1024),
        "table_bytes_each": table.nbytes,
        "private_bytes": WEIGHTS.stat().st_size,
        "weights": file_hash(WEIGHTS),
    }
    with FIT.open("x") as f:
        print(json.dumps(info, allow_nan=False, indent=2), file=f)
    print("trained one new tree", len(train), model.n_features_in_, flush=True)


def restore(ctx):
    info = json.loads(FIT.read_text())
    require(
        all(info[k] == v for k, v in binding().items())
        and info["weights"] == file_hash(WEIGHTS),
        "Fit or source drift",
    )
    with WEIGHTS.open("rb") as f:
        model, mapping, tables = pickle.load(f)
    evidence = conditional.Evidence(ctx, (mapping, tables))
    require(
        len(evidence.index) == ctx.u.s.n
        and int(evidence.supported.sum()) == info["supported_songs"],
        "Artist lookup mismatch",
    )
    return evidence, model, info


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        main()
