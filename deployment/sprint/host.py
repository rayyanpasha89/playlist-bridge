"""Minimal private CPU runtime. No raw data, training jobs, downloads or cloud calls."""

import csv
import json
from pathlib import Path

from data_pipeline.aotm import file_hash
from deployment.day11.audit import CATALOG, DEFAULT_BUNDLE, FREEZE, frozen_service
from mlops.bundle import FILES, require
from retrieval.application import Application

SPRINT = Path("artifacts/day11/sprint")
EVIDENCE = Path("experiments/results/sprint6_v1/evidence.json")


def check_ranking_assets():
    evidence = json.loads(EVIDENCE.read_text())
    bpr = SPRINT / "bpr"
    expected = evidence["replay"]["bpr"]
    require(
        json.loads((bpr / "meta.json").read_text()) == expected
        and file_hash(bpr / "items.npy") == expected["hash"]
        and file_hash(CATALOG) == expected["catalog"],
        "Unverified Cornac factors",
    )
    require(
        file_hash(SPRINT / "logistic/model.json")
        == evidence["calibrated"]["model_hash"],
        "Unverified logistic model",
    )


def application():
    service = frozen_service("cpu")
    check_ranking_assets()
    with CATALOG.open(newline="") as stream:
        rows = csv.DictReader(stream)
        labels = [
            f"{r['title']} — {r['artist_name']}"
            if r["title"] and r["artist_name"]
            else r["fallback_text"]
            for r in rows
        ]
    require(
        len(labels) == service.n and not service.c.validation,
        "Serving catalog mismatch",
    )
    return Application(
        service,
        labels,
        [str(a).strip().casefold() or "unknown" for a in service.c.artists],
        json.loads(FREEZE.read_text())["catalog_sha256"],
        file_hash(DEFAULT_BUNDLE / "model/manifest.json"),
        "cpu",
        "Verified warm-v1 inference bundle · CPU",
    )


def inventory():
    """Call after application() has checked the corresponding bytes."""
    paths = [DEFAULT_BUNDLE / name for name in (*FILES, "manifest.json")]
    paths.extend(
        SPRINT / name
        for name in ("bpr/meta.json", "bpr/items.npy", "logistic/model.json")
    )
    return {
        "private_files": len(paths),
        "private_bytes": sum(p.stat().st_size for p in paths),
        "sha256": {str(p): file_hash(p) for p in paths},
    }


if __name__ == "__main__":
    app = application()
    print(
        json.dumps(
            {"songs": app.service.n, "device": app.device, **inventory()}, indent=2
        )
    )
