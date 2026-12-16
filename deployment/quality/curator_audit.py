"""EXP-103. Sensitivity to repeated authors in the two archived validation samples."""

import csv
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

from data_pipeline.aotm import file_hash, playlists, windows
from deployment.day11.audit import ARCHIVE, CATALOG, DEFAULT_BUNDLE, FREEZE, FREEZE_SHA
from deployment.quality import cohorts
from deployment.quality.artist_audit import METRICS, OUT, SCORES
from experiments.cohort_design import select_panels
from mlops.bundle import require

REPORT = OUT / "curator_sensitivity.json"
PROTOCOL = Path("docs/archived_checks_protocol.md")
SECOND = SCORES.with_name("exp85.private")
OLD = OUT.parent / "cohort_design_v1/diagnostics.json"


def summarize(groups, paired):
    """Resample entire names. Equal-name means and playlist ratios differ by design."""
    ids = {}
    ix = [ids.setdefault(key, len(ids)) for key in groups]
    n, m = len(ix), len(ids)
    x = np.asarray(paired, float)
    require(
        x.shape == (n, 2, len(METRICS))
        and np.isfinite(x).all()
        and np.all((0 <= x) & (x <= 1)),
        "Invalid paired metrics",
    )
    out: dict = {"playlists": n, "clusters": m}
    if m < 10:
        return {**out, "suppressed": True}
    sizes = np.bincount(ix)
    diff = x[:, 1] - x[:, 0]
    sums = np.zeros((m, len(METRICS)))
    np.add.at(sums, ix, diff)
    means = sums / sizes[:, None]
    loo = (diff[:, 0].sum() - sums[:, 0]) / (n - sizes)
    out.update(
        max_playlists=int(sizes.max()),
        repeated_clusters=int((sizes > 1).sum()),
        leave_one_out_recall=[float(loo.min()), float(loo.max())],
    )
    # Block draws to bound memory, reusing the same clusters for every metric.
    rng = np.random.default_rng(42)
    weighted, equal = [], []
    for _ in range(20):
        take = rng.integers(m, size=(100, m))
        weighted.append(sums[take].sum(axis=1) / sizes[take].sum(axis=1)[:, None])
        equal.append(means[take].mean(axis=1))
    for name, samples, estimate in (
        ("playlist", weighted, diff.mean(axis=0)),
        ("equal_cluster", equal, means.mean(axis=0)),
    ):
        ci = np.percentile(np.concatenate(samples), [2.5, 97.5], axis=0)
        out[name] = {
            k: {"delta": float(estimate[j]), "ci95": ci[:, j].tolist()}
            for j, k in enumerate(METRICS)
        }
    for j, k in enumerate(METRICS):
        out["playlist"][k].update(
            reference=float(x[:, 0, j].mean()),
            boost=float(x[:, 1, j].mean()),
            wins=int((diff[:, j] > 0).sum()),
            losses=int((diff[:, j] < 0).sum()),
            ties=int((diff[:, j] == 0).sum()),
        )
    return out


def recover(panel, second):
    manifest = DEFAULT_BUNDLE / "manifest.json"
    require(file_hash(FREEZE) == FREEZE_SHA, "Release drift")
    frozen = json.loads(FREEZE.read_text())
    require(
        file_hash(ARCHIVE) == frozen["source_sha256"]
        and file_hash(CATALOG) == frozen["catalog_sha256"]
        and file_hash(manifest) == frozen["bundle_manifest_sha256"]
        and panel["start"] == json.loads(manifest.read_text())["training_cutoff"]
        and panel["stop"] == frozen["test_start"],
        "Source or boundary drift",
    )
    with CATALOG.open(newline="") as f:
        songs, artists = zip(
            *((r["song_id"], r["artist_id"]) for r in csv.DictReader(f))
        )
    index = {song: i for i, song in enumerate(songs)}
    require(len(index) == len(songs) == 85051 and all(index), "Catalog order")
    trained, seen, later, names = set(), set(), [], {}
    rows = 0
    for item in playlists(ARCHIVE):
        ts = item["timestamp"]
        if not ts or ts >= panel["stop"]:
            continue
        name = (item.get("user") or {}).get("name")
        segments = item["filtered_lists"]
        if ts < panel["start"]:
            rows += 1
            if name and any(s in index for seg in segments for s in seg):
                trained.add(name)
            for seg in segments:
                seen.update(windows(seg))
        else:
            source = item["mix_id"]
            require(source and source not in names, "Missing or duplicate source")
            names[source] = name
            later.append((ts, source, segments))
    require(
        rows == 70940 and len(trained) == 11916 and len(later) == 15201, "Split drift"
    )
    prior = json.loads(OLD.read_text())["cohort_hashes"]
    blocked = set()
    for label, sub in zip(
        ("original_head", "additional_head", "additional_broad"),
        select_panels(later, seen.copy(), index)[:3],
        strict=True,
    ):
        require(
            cohorts.digest([q for _, q in sub]) == prior[label], "Prior panel drift"
        )
        blocked.update(source for source, _ in sub)
    chosen, n = cohorts.sample(later, seen, index, blocked, 2000)
    require(
        n == panel["eligible"] == 3563
        and len(blocked) == panel["excluded"] == 1650
        and len({k for k, _ in chosen} - blocked) == len(chosen) == 2000
        and cohorts.digest([q for _, q in chosen[:1000]]) == panel["sha256"]
        and cohorts.digest([q for _, q in chosen[1000:]]) == second,
        "Sampling drift",
    )
    # Keys never leave memory, even as hashes.
    for source, q in chosen:
        name = names[source]
        status = ("returning" if name in trained else "unseen") if name else "missing"
        yield q, (status, name or source), both_different(q, artists)


def both_different(q, artists):
    if any(i < 0 or not artists[i] for i in q):
        return False
    a, b, c, d = (artists[i] for i in q)
    return not {a, d}.intersection((b, c))


def verify_metrics(q, row):
    require(
        row["known_positions"] == sum(t >= 0 for t in q[1:3])
        and row["known_hits"] == 2 * row["recall"] <= row["known_positions"]
        and row["joint"] == (row["known_hits"] == 2)
        and row["exact5"] <= row["joint"]
        and row["slot_hit10"] == row["precision10"] * 10 <= row["recall"],
        "Metric inconsistency",
    )
    return [row[k] for k in METRICS]


def audit():
    first = json.loads((OUT / "evidence.json").read_text())
    second = json.loads((OUT / "exposure.json").read_text())
    run = first["run"]
    require(
        file_hash(SCORES) == run["residual_hash"]
        and file_hash(SECOND) == second["ledger"]
        and run["model"] == second["model"]
        and file_hash(cohorts.__file__) == first["fit"]["binding"]["cohorts.py"],
        "Archive drift",
    )
    cases = list(recover(run["panel"], second["panel"]))
    strata = defaultdict(list)
    groups, paired = [], []
    for i, (label, path, proof) in enumerate(
        (("first", SCORES, run), ("second", SECOND, second))
    ):
        with path.open() as f:
            header = json.loads(next(f))
            require(
                all(header[k] == proof[k] for k in ("model", "source", "panel")),
                "Header drift",
            )
            for (q, key, cross), line in zip(
                cases[i * 1000 : (i + 1) * 1000], f, strict=True
            ):
                row = json.loads(line)
                require(row["key"] == cohorts.digest(q), "Wrong query")
                pos = len(groups)
                groups.append(key)
                for k in ("all", label, key[0]):
                    strata[k].append(pos)
                if cross:
                    strata["both_different"].append(pos)
                    strata[label + "_different"].append(pos)
                paired.append(
                    [
                        verify_metrics(q, row[m] if i else row[m]["mmr"])
                        for m in ("reference", "boost")
                    ]
                )
    require(len(strata["first_different"]) == 588, "Artist assignment drift")
    result = {
        k: summarize([groups[i] for i in idx], [paired[i] for i in idx])
        for k, idx in strata.items()
    }
    for label, ref in (
        ("first", first["panels"]["residual"]["routes"]),
        ("second", second),
    ):
        for model in ("reference", "boost"):
            prior = ref[model + "_mmr" if label == "first" else model]
            require(
                all(
                    abs(result[label]["playlist"][k][model] - prior[k]) < 1e-12
                    for k in METRICS
                ),
                "Results drift",
            )
    return {
        "protocol": file_hash(PROTOCOL),
        "source": file_hash(__file__),
        "ledger_hashes": [run["residual_hash"], second["ledger"]],
        "seed": 42,
        "draws": 2000,
        "overlap_clusters": len(set(groups[:1000]) & set(groups[1000:])),
        "groups": result,
    }


if __name__ == "__main__":
    result = audit()
    if REPORT.exists():
        require(result == json.loads(REPORT.read_text()), "Saved result mismatch")
    else:
        with REPORT.open("x") as f:
            print(json.dumps(result, indent=2, allow_nan=False), file=f)
    print(REPORT)
