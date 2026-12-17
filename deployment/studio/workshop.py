"""Opt-in Studio view with a checked trace. Preserve the measured 8506 build."""

import os
from concurrent.futures import TimeoutError
from functools import lru_cache
from pathlib import Path
from time import perf_counter

import numpy as np
from threadpoolctl import threadpool_limits

from deployment.studio.server import ASSETS, Handler, Server
from deployment.studio.server_fast import editor
from mlops.bundle import require
from reranking.sprint import sort_pool
from retrieval.release_policy import artist_mmr, order_pairs

HERE = Path(__file__).with_name("workshop")
EXTRA = {"/remix.js": "text/javascript", "/remix.css": "text/css"}


def index():
    source = (ASSETS / "index.html").read_text()
    require(source.count("</head>") == 1, "Unexpected Studio template")
    return source.replace(
        "</head>",
        '<link rel="stylesheet" href="/remix.css" />\n'
        '    <script src="/remix.js" defer></script>\n  </head>',
    ).encode()


def ranks(pools, signals, artists):
    """Recover both per-slot ranks, full pre-diversity row and displayed order."""
    ordered = [
        sort_pool(pool, signal[0]["blend"])
        for pool, signal in zip(pools, signals, strict=True)
    ]
    pairs = order_pairs(ordered)
    result = []
    for pair in artist_mmr(pairs, artists, 0.25)[:5]:
        (before,) = np.flatnonzero((pairs[:100] == pair).all(axis=1))
        slots = []
        for col, song in enumerate(pair):
            (initial,) = np.flatnonzero(pools[col] == song)
            (ranked,) = np.flatnonzero(ordered[col] == song)
            slots.append(
                (
                    int(initial + 1),
                    int(ranked + 1),
                    float(signals[col][0]["blend"][initial]),
                )
            )
        result.append((tuple(map(int, pair)), int(before + 1), slots))
    return result


def trace(balanced, a, d):
    """Replay a user request against the local CPU model, without target labels."""
    demo = balanced.demo
    with demo.lock, threadpool_limits(limits=1):
        neural, _, pools = balanced.retrieve(a, d)
        signals, _, _ = demo.cascade.signals(a, d, pools, compact=True, neural=neural)
        return ranks(pools, signals, demo.cascade.artists)


def checked_trace(rows, result):
    require(len(rows) == len(result["pairs"]) == 5, "Incomplete rank trace")
    output = []
    for (ids, before, slots), pair in zip(rows, result["pairs"], strict=True):
        require(ids == tuple(song["id"] for song in pair["songs"]), "Different pair")
        require(len(slots) == 2 and 1 <= before <= 100, "Invalid pair rank")
        for (initial, ranked, score), fact in zip(slots, pair["facts"], strict=True):
            require(
                1 <= initial <= 100 and 1 <= ranked <= 100 and score == fact["score"],
                "Different scores",
            )
        output.append({"before": before, "slots": [s[:2] for s in slots]})
    return output


class WorkshopHandler(Handler):
    def do_GET(self):
        if not self.allowed():
            return self.reply(403, {"error": "origin"})
        try:
            if self.path == "/":
                return self.reply(200, index(), "text/html")
            if self.path in EXTRA:
                data = (HERE / self.path[1:]).read_bytes()
                return self.reply(200, data, EXTRA[self.path])
            if self.path == "/v1/workshop":
                return self.reply(200, {"workshop": True})
        except (OSError, ValueError):
            return self.reply(503, {"error": "unavailable"})
        return super().do_GET()


class Workshop(Server):
    def __init__(self, studio, port=8507):
        super().__init__(studio, port)
        self.RequestHandlerClass = WorkshopHandler
        self.explain = lru_cache(maxsize=128)(
            lambda a, d: trace(studio.base.warm, a, d)
        )

    def build(self, mode, ends):
        start = perf_counter()
        result = super().build(mode, ends)
        if result["route"] != "blend":
            return result
        # Use the same bounded worker as the base app. The optional trace can be
        # unavailable when busy. A mismatched replay must never reach the UI.
        result["trace"] = None
        if self.gate.acquire(blocking=False):
            task = self.worker.submit(self.explain, *ends)
            task.add_done_callback(lambda _: self.gate.release())
            try:
                result["trace"] = checked_trace(task.result(timeout=self.limit), result)
            except TimeoutError:
                pass
        result["server_ms"] = round((perf_counter() - start) * 1000, 3)
        return result


def main():
    os.umask(0o077)
    with Workshop(editor()) as server:
        print("Studio with comparison on http://" + server.host + "/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass


if __name__ == "__main__":
    main()
