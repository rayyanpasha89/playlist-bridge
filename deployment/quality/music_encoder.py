"""EXP-114/115. Training-prefix representations. No access to evaluation outcomes."""

import csv
import re
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from scipy.sparse import csr_matrix
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfTransformer
from sklearn.preprocessing import normalize

from data_pipeline.aotm import file_hash
from deployment.day11.audit import CATALOG
from mlops.bundle import require

SOURCE = Path("data/raw/mxm_dataset_train.txt.zip")
DIGEST = "ef7550ea85e95acca0a7feb7ad0235319684c782f0489a05dd31e990367527ac"
LYRICS = (
    "near_cos",
    "far_cos",
    "both_cos_min",
    "near_covered",
    "far_covered",
    "song_covered",
)
WALKS = (
    "near_step",
    "far_step",
    "near_second",
    "far_second",
    "near_step_adjusted",
    "far_step_adjusted",
    "near_second_adjusted",
    "far_second_adjusted",
    "both_step",
    "both_second",
)


def counts(lines, index, n, width=5000):
    """Only retain joined counts. No dictionary text or per-record export."""
    cols, rows, values = [], [], []
    seen, providers = set(), set()
    require(
        len(set(index.values())) == len(index)
        and all(0 <= i < n for i in index.values()),
        "Bad lookup",
    )
    declared = False
    for line in lines:
        if line.startswith(b"#"):
            continue
        if line.startswith(b"%"):
            words = line[1:].rstrip().split(b",")
            require(
                not declared and len(words) == len(set(words)) == width and all(words),
                "Dictionary drift",
            )
            declared = True
            continue
        tid, provider, *pairs = line.rstrip().split(b",")
        require(
            declared
            and re.fullmatch(rb"TR[A-Z0-9]{16}", tid)
            and tid not in seen
            and provider.isdigit()
            and provider not in providers
            and bool(pairs),
            "Bad or duplicate recording",
        )
        seen.add(tid)
        providers.add(provider)
        pos = index.get(tid)
        if pos is None:
            continue
        last = 0
        for pair in pairs:
            idx, _, value = pair.partition(b":")
            j, v = int(idx), int(value)
            require(
                idx.isdigit()
                and value.isdigit()
                and last < j <= width
                and 0 < v <= 100000,
                "Bad count",
            )
            last = j
            rows.append(pos)
            cols.append(j - 1)
            values.append(v)
    return csr_matrix((values, (rows, cols)), shape=(n, width), dtype=np.float32), len(
        seen
    )


def embed(matrix, k=64):
    active = np.flatnonzero(np.diff(matrix.indptr))
    require(
        len(active) > k
        and matrix.shape[1] > k
        and np.all(matrix.data > 0)
        and np.isfinite(matrix.data).all(),
        "Bad count support",
    )
    weighted = TfidfTransformer(sublinear_tf=True).fit_transform(matrix[active])
    svd = TruncatedSVD(n_components=k, random_state=42)
    vectors = np.zeros((matrix.shape[0], k), np.float32)
    vectors[active] = normalize(svd.fit_transform(weighted))
    require(
        np.isfinite(vectors).all()
        and np.allclose(np.linalg.norm(vectors[active], axis=1), 1, atol=1e-5),
        "Invalid lyric vectors",
    )
    return vectors, float(svd.explained_variance_ratio_.sum())


def lyrics(songs):
    require(
        file_hash(SOURCE) == DIGEST and SOURCE.stat().st_size == 36502856,
        "Unverified lyric file",
    )
    with CATALOG.open(newline="") as f:
        by_song = {row["song_id"]: row["track_id"] for row in csv.DictReader(f)}
    ids = [by_song[s] for s in songs]
    index = {tid.encode(): i for i, tid in enumerate(ids) if tid}
    require(len(index) == sum(map(bool, ids)), "Ambiguous track mapping")
    with ZipFile(SOURCE) as z:
        require(
            z.namelist() == ["mxm_dataset_train.txt"]
            and z.infolist()[0].file_size == 102756388,
            "Wrong archive",
        )
        with z.open(z.infolist()[0]) as lines:
            matrix, rows = counts(lines, index, len(ids))
    require(rows == 210519, "Unexpected lyric archive")
    vectors, variance = embed(matrix)
    return vectors, {
        "archive_sha256": DIGEST,
        "records": rows,
        "catalog": len(ids),
        "strict": len(index),
        "joined": int(np.sum(np.diff(matrix.indptr) > 0)),
        "dimensions": vectors.shape[1],
        "explained_variance": variance,
        "bytes": vectors.nbytes,
    }


def semantic(vectors, a, d, ids):
    sub = vectors[ids]
    near, far = (sub @ vectors[[a, d]].T).T
    have = np.any(sub != 0, axis=1)
    ok1, ok2 = have & np.any(vectors[a]), have & np.any(vectors[d])
    return np.column_stack(
        (
            np.where(ok1, near, np.nan),
            np.where(ok2, far, np.nan),
            np.where(ok1 & ok2, np.minimum(near, far), np.nan),
            ok1,
            ok2,
            have,
        )
    ).astype(np.float32)


class Walks:
    """Sparse bipartite random walks. No sequence edges inferred across gaps."""

    def __init__(self, membership):
        mat = membership.astype(np.float32).tocsr()
        require(
            mat.has_canonical_format and np.all(mat.data == 1),
            "Membership must be binary",
        )
        self.items = normalize(mat.T.tocsr(), norm="l1")
        self.playlists = normalize(mat, norm="l1")
        self.scale = np.sqrt(3 + np.asarray(mat.sum(axis=0)).ravel())

    def steps(self, a, d):
        initial = self.items[[a, d]] @ self.playlists
        initial = initial.tocsr()
        # Suppress the return without renormalizing a nearly isolated endpoint.
        for j, i in enumerate((a, d)):
            row = slice(initial.indptr[j], initial.indptr[j + 1])
            initial.data[row] *= initial.indices[row] != i
        initial.eliminate_zeros()
        second = (initial @ self.items) @ self.playlists
        return initial.toarray(), second.toarray()

    def features(self, steps, j, ids):
        one, two = steps
        near, far = one[j, ids], one[1 - j, ids]
        left, right = two[j, ids], two[1 - j, ids]
        s = self.scale[ids]
        return np.column_stack(
            (
                near,
                far,
                left,
                right,
                near / s,
                far / s,
                left / s,
                right / s,
                np.sqrt(near * far),
                np.sqrt(left * right),
            )
        )
