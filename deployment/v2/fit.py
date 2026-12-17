"""Write-once training batches and models for the registered V2 comparison."""

import json
import os
import pickle
import resource
from pathlib import Path
from time import perf_counter

import numpy as np
from sklearn.ensemble import HistGradientBoostingClassifier
from threadpoolctl import threadpool_limits

from data_pipeline.aotm import file_hash
from deployment.quality.fit import PARAMS
from deployment.v2.features import PRIVATE, WIDTHS, Snapshot, binding, inputs
from mlops.bundle import require


def recipe():
    return {
        **binding(),
        "runner": file_hash(Path(__file__)),
        "params": PARAMS,
        "widths": WIDTHS,
    }


def sample_block(snap, rows, block, info):
    # Seed per block allows a stopped run to restart from a completed block.
    path = PRIVATE / f"batch-{block}.npz"
    stamp = json.dumps(info, sort_keys=True)
    if not path.exists():
        rng = np.random.default_rng([42, block])
        xs, ys, count = [], [], 0
        for a, b, c, d in rows:
            for j, (ids, _, base, signals, steps) in enumerate(snap.build(a, d)):
                label = ids == (b, c)[j]
                keep = label | (rng.random(len(ids)) < 1 / 32)
                xs.append(snap.matrix(a, d, j, ids[keep], base[keep], signals, steps))
                ys.append(label[keep])
                count += len(ids)
        with path.open("xb") as f:
            np.savez(
                f,
                x=np.concatenate(xs),
                y=np.concatenate(ys),
                binding=stamp,
                count=count,
            )
    with np.load(path, allow_pickle=False) as saved:
        require(saved["binding"].item() == stamp, "Stale batch")
        return saved["x"], saved["y"], int(saved["count"])


def main():
    require(not (PRIVATE / "fit.json").exists(), "Completed training")
    start = perf_counter()
    info = recipe()
    ctx, past, blocks, _, _, lyric, audio = inputs()
    batches, history = [], []
    for k, (cut, rows) in enumerate(blocks):
        snap = Snapshot(ctx, past, cut, lyric, audio)
        history.append({**snap.history, "supervision": len(rows)})
        batches.append(sample_block(snap, rows, k, info))
        print("Batch", k + 1, len(rows), round(perf_counter() - start, 1), flush=True)
    x, y = (np.concatenate([t[i] for t in batches]) for i in (0, 1))
    info.update(
        history=history,
        total_candidates=sum(t[2] for t in batches),
        sampled=len(y),
        positives=int(y.sum()),
        prepare_s=perf_counter() - start,
        audio_available=np.isfinite(audio).sum(axis=0).tolist(),
        lyric_available=int(np.any(lyric != 0, axis=1).sum()),
        models={},
    )
    del batches
    for name, width in WIDTHS.items():
        target = PRIVATE / (name + ".private")
        receipt = PRIVATE / (name + ".meta")
        if not target.exists():
            before = perf_counter()
            with threadpool_limits(limits=3, user_api="openmp"):
                model = HistGradientBoostingClassifier(**PARAMS).fit(x[:, :width], y)
            with target.open("xb") as stream:
                pickle.dump(model, stream)
            with receipt.open("x") as out:
                json.dump(
                    {
                        "sha256": file_hash(target),
                        "s": perf_counter() - before,
                        "runner": info["runner"],
                    },
                    out,
                )
        model_info = json.loads(receipt.read_text())
        require(
            model_info["runner"] == info["runner"]
            and file_hash(target) == model_info["sha256"],
            "Stale fit",
        )
        info["models"][name] = model_info
        print(name, round(model_info["s"], 2), flush=True)
    info.update(
        seconds=perf_counter() - start,
        peak_mac_bytes=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
    )
    with (PRIVATE / "fit.json").open("x") as out:
        json.dump(info, out, indent=2)


if __name__ == "__main__":
    os.umask(0o077)
    with threadpool_limits(limits=1):
        main()
