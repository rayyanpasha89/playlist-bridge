"""Offline depth sensitivity and exact RRF parity from the verified classroom ledger."""

import hashlib
import json
from pathlib import Path
from time import perf_counter

import numpy as np

from deployment.day11.audit import frozen_service
from deployment.day11.tournament import percentiles, transitions
from deployment.sprint.collect import DEPTH, development
from deployment.sprint.fusion import compact_fuse
from deployment.sprint.graph_probe import digest_plan, local_plan
from deployment.sprint.scorecard import ledger, paired
from evaluation.charter_metrics import slot_metrics
from mlops.bundle import require
from retrieval.modalities import fuse

DEPTHS = (100, 200, 500, DEPTH)


def audit(root):
    service = frozen_service()
    qs = development(service)
    items, _, proof = ledger(root, qs, service.n)
    earlier = json.loads(
        Path("experiments/results/sprint6_v1/evidence.json").read_text()
    )
    require(
        earlier["neptune"]["development"]["plan"]
        == digest_plan(list(local_plan(service, qs))),
        "Graph mismatch",
    )
    matrices = service.c.edges, service.c.edges.T.tocsr()
    records = {depth: [] for depth in DEPTHS}
    baseline, compact = [], []
    signature = hashlib.sha256()
    for i, (a, b, c, d) in enumerate(qs):
        for j, t in enumerate((b, c)):
            ex = (a, d)
            graph = transitions(matrices[j], ex[j], ex)
            lexical, ann = items[i, j, "A"], items[i, j, "ann"]
            channels = (lexical, ann, graph)
            start = perf_counter()
            ref = fuse(channels, service.n, 100, ex)
            baseline.append((perf_counter() - start) * 1000)
            signature.update(ref.astype("<i4").tobytes())
            for depth in DEPTHS:
                inputs = lexical[:depth], ann[:depth], graph
                start = perf_counter()
                found = compact_fuse(inputs)
                elapsed = (perf_counter() - start) * 1000
                if depth == DEPTH:
                    require(np.array_equal(ref, found), "RRF drift")
                    compact.append(elapsed)
                require(
                    len(found) == 100 and not set(found).intersection(ex),
                    "Pool violation",
                )
                records[depth].append(
                    [
                        int(t in found),
                        slot_metrics(t, found[:10].tolist())["ndcg"],
                        len(np.intersect1d(found, ref)),
                        int(np.array_equal(found, ref)),
                        len(inputs[0]) + len(inputs[1]),
                    ]
                )
    require(
        signature.hexdigest() == earlier["replay"]["pools_sha256"],
        "Prior candidate order changed",
    )
    report = {
        "queries": len(qs),
        "ledger": proof["hash"],
        "pools_sha256": signature.hexdigest(),
        "fusion_ms_per_slot": {
            "reference": percentiles(baseline),
            "compact": percentiles(compact),
        },
        "depths": {},
    }
    for depth, rows in records.items():
        arr = np.array(rows)
        diff = (arr - np.array(records[DEPTH])).reshape(len(qs), 2, -1).mean(axis=1)
        report["depths"][depth] = {
            "hits": int(arr[:, 0].sum()),
            "ndcg10": float(arr[:, 1].mean()),
            "mean_overlap100": float(arr[:, 2].mean() / 100),
            "identical_lists": int(arr[:, 3].sum()),
            "search_items": int(arr[:, 4].sum()),
            "recall_change": paired(diff[:, 0]),
            "ndcg_change": paired(diff[:, 1]),
        }
    return report


if __name__ == "__main__":
    import sys

    print(json.dumps(audit(Path(sys.argv[1])), allow_nan=False, indent=2))
