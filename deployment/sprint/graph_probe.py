"""Compare directed edges including order and weights. No targets in Workbench."""

import hashlib
import json
import math
from time import perf_counter


def digest(rows):
    return hashlib.sha256(
        json.dumps([(int(i), float(w)) for i, w in rows]).encode()
    ).hexdigest()


def probe(root):
    import workbench as wb

    scope = wb.benchmark_scope(root)
    plan = json.loads((root / "anchors.private").read_text())
    wb.check(len(plan) == 900, "Probe count")
    elapsed = []
    for j, (anchor, expected) in enumerate(plan):
        wb.check(0 <= anchor < 2500, "Development anchor")
        start = perf_counter()
        rows = wb.neighbours(wb.gremlin, scope, f"pb1:t:{anchor:06d}", bool(j % 2))
        elapsed.append((perf_counter() - start) * 1000)
        wb.check(digest(rows) == expected, "Directed ranking mismatch")
    return {
        "matched": len(elapsed),
        "plan": digest_plan(plan),
        "first_ms": elapsed[0],
        "warm_ms": {
            f"p{k}": sorted(elapsed[1:])[math.ceil(k * 899 / 100) - 1]
            for k in (50, 90, 95, 99)
        },
        "request_ms": elapsed,
    }


def digest_plan(plan):
    return hashlib.sha256(json.dumps(plan).encode()).hexdigest()


def local_plan(service, cohort):
    matrices = [service.c.edges, service.c.edges.T.tocsr()]
    for a, _, _, d in cohort:
        for matrix, i in zip(matrices, (a, d)):
            row = matrix.getrow(i)
            order = sorted(zip(row.indices, row.data), key=lambda x: (-x[1], x[0]))
            yield [int(i), digest(order)]


if __name__ == "__main__":
    from pathlib import Path

    from deployment.sprint.collect import development, frozen_service

    s = frozen_service()
    with Path("artifacts/day11/sprint/anchors.private").open("x") as f:
        json.dump(list(local_plan(s, development(s))), f)
