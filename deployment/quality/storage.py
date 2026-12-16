"""Private, training-only CSR membership using the audited Day 11 wire format."""

import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.sparse import csr_matrix

from mlops.bundle import require

PATH = Path("artifacts/quality/bundle/membership.private")
AUDIT = Path("experiments/results/day11_stage1_v1/report.json")
ROWS, COLS, ITEMS = 68312, 85051, 621027


def verify(payload):
    proof = json.loads(AUDIT.read_text())
    require(
        proof["checks"]["data"] == "PASSED"
        and len(payload) == 8 * (ROWS + ITEMS)
        and hashlib.sha256(payload).hexdigest()
        == proof["data"]["history"]["membership_sha256"],
        "Playlist membership integrity",
    )


def write(matrix):
    """Omit empty playlists exactly as in the chronological SVD membership audit."""
    require(
        matrix.shape == (70940, COLS)
        and matrix.nnz == ITEMS
        and matrix.has_canonical_format
        and (matrix.data == 1).all(),
        "Membership structure",
    )
    buf = bytearray()
    for a, b in zip(matrix.indptr[:-1], matrix.indptr[1:], strict=True):
        if a < b:
            buf.extend(np.asarray([b - a, *matrix.indices[a:b]], dtype="<i8").tobytes())
    verify(buf)
    PATH.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with PATH.open("xb") as stream:
        stream.write(buf)


def load():
    require(
        not PATH.is_symlink() and PATH.stat().st_size == 8 * (ROWS + ITEMS),
        "Membership file",
    )
    payload = PATH.read_bytes()
    verify(payload)
    words = np.frombuffer(payload, dtype="<i8")
    lengths = np.zeros(ROWS, dtype=np.int32)
    mask = np.ones(len(words), dtype=bool)
    cursor = 0
    for i in range(ROWS):
        mask[cursor] = False
        lengths[i] = words[cursor]
        cursor += 1 + int(lengths[i])
    require(cursor == len(words) and np.all(lengths > 0), "Membership offsets")
    matrix = csr_matrix(
        (np.ones(ITEMS, np.float32), words[mask], np.r_[0, lengths.cumsum()]),
        shape=(ROWS, COLS),
    )
    matrix.check_format(full_check=True)
    require(matrix.has_canonical_format, "Noncanonical membership")
    return matrix
