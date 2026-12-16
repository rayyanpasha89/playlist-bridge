"""Local-only timing and consented reactions. No song IDs, search terms or people."""

import json
import math
import os
from datetime import UTC, datetime
from pathlib import Path
from uuid import UUID, uuid4

LOG = Path("artifacts/day11/demo/events.jsonl")


def event(
    kind,
    identifier=None,
    *,
    model=None,
    warm=True,
    ms=0,
    slate=0,
    reaction=None,
    path=None,
):
    if kind not in {"impression", "feedback", "failure"} or not (
        math.isfinite(ms) and ms >= 0
    ):
        raise ValueError("Invalid event")
    if kind == "feedback" and (
        not identifier or type(reaction) is not int or reaction not in (0, 1)
    ):
        raise ValueError("Explicit feedback required")
    if model not in {
        "mlp_aa_tags",
        "aa_tags",
        "tags",
        "opener",
        "popularity",
        "metadata",
        "blend",
        "mmr",
        "capped",
        "debias_mmr",
        "switch",
        "logistic_mmr",
        "exp84",
        "exp85",
    }:
        raise ValueError("Unsupported model")
    key = str(UUID(identifier)) if identifier else str(uuid4())
    data = {
        "utc": datetime.now(UTC).isoformat(),
        "event": kind,
        "impression_id": key,
        "model_version": "pb-sprint-v1/" + model,
        "is_warm": bool(warm),
        "latency_ms": float(ms),
        "slate_size": int(slate),
        "alpha_eff": None,
    }
    if kind == "feedback":
        data["reaction"] = reaction
    file = path or LOG
    file.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    fd = os.open(file, os.O_APPEND | os.O_CREAT | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "a") as f:
        f.write(json.dumps(data, allow_nan=False) + "\n")
    return key
