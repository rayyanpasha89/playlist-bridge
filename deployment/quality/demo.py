"""Offline challenger. Inputs are endpoints only. No validation windows at serving time."""

import itertools
import json
from pathlib import Path
from threading import Lock
from time import perf_counter

import numpy as np
from scipy.sparse import csr_matrix
from threadpoolctl import threadpool_limits

from data_pipeline.aotm import EXPECTED_SHA, file_hash, playlists
from deployment.day11.audit import ARCHIVE, frozen_service
from deployment.quality.candidates import CHANNELS, FEATURES, Union, metadata
from deployment.quality.evaluate import model_and_info, rank
from deployment.quality.exposure import fifth
from deployment.quality.fit import ROOT
from mlops.bundle import require
from retrieval.release_policy import artist_mmr, order_pairs


class Challenger:
    def __init__(self, app, *, bundled=False):
        run = json.loads(
            Path("experiments/results/quality_v1/evidence.json").read_text()
        )["run"]
        require(
            file_hash(ROOT / "model.private") == run["model"]
            and (bundled or file_hash(ARCHIVE) == EXPECTED_SHA),
            "Unverified local assets",
        )
        self.model, _ = model_and_info()
        self.lock = Lock()
        s = frozen_service(app.device)
        require(app.service.c.songs == s.c.songs, "Catalog mismatch")
        self.artists = [str(a).strip().casefold() or "unknown" for a in s.c.artists]
        if bundled:
            from deployment.quality.storage import load

            require(app.device == "cpu", "Challenger bundle requires CPU mode")
            matrix = load()
        else:
            matrix = self._membership(s)
        self.union = Union(s, matrix, metadata(s.c.songs))

    @staticmethod
    def _membership(s):
        index = {key: i for i, key in enumerate(s.c.songs)}
        cols, offsets = [], [0]
        for p in playlists(ARCHIVE):
            if p.get("timestamp") and p["timestamp"] < s.c.summary["training_cutoff"]:
                cols.extend(
                    sorted(
                        {
                            index[x]
                            for segment in p["filtered_lists"]
                            for x in segment
                            if x in index
                        }
                    )
                )
                offsets.append(len(cols))
        return csr_matrix(
            (np.ones(len(cols), np.float32), cols, offsets),
            shape=(len(offsets) - 1, s.n),
        )

    def recommend(self, a, d, reserve):
        start = perf_counter()
        with self.lock, threadpool_limits(limits=1):
            slots = list(self.union.generate(a, d))
            pools = rank(slots, self.model)
            pairs = artist_mmr(order_pairs(pools), self.artists, 0.25)
            pairs, pos = fifth(pairs) if reserve else (pairs, None)
            bridges = []
            for b, c in pairs[:5]:
                path = [a, int(b), int(c), d]
                require(len(set(path)) == 4, "Invalid bridge")
                facts = []
                for j, track in enumerate(path[1:3]):
                    ids, _, features = slots[j]
                    row = features[np.searchsorted(ids, track)]
                    channels = [
                        ch for ch in CHANNELS if row[FEATURES.index("rr_" + ch)] > 0
                    ]
                    facts.append(
                        {
                            "rank": int(np.flatnonzero(pools[j] == track)[0]) + 1,
                            "common": int(row[FEATURES.index("near_common")]),
                            "channels": channels,
                            "tail": track >= 10000,
                        }
                    )
                edges = self.union.s.c.edges
                counts = [int(edges[x, y]) for x, y in itertools.pairwise(path)]
                bridges.append({"path": path, "facts": facts, "counts": counts})
            return {
                "bridges": bridges,
                "position": pos,
                "sizes": [len(x[0]) for x in slots],
                "ms": (perf_counter() - start) * 1000,
            }
