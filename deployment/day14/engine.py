"""One CPU bundle at boot. Reuse the measured sprint ranker without training."""

import re
from time import perf_counter
from uuid import uuid4

from deployment.sprint.cold_bridge import ColdBridges, Endpoint, metadata
from deployment.sprint.host import application
from deployment.sprint.serve import Demo

from .contract import STAGES, VERSION


def elapsed(start):
    return round(1000 * (perf_counter() - start), 4)


def key(term):
    return " ".join(re.findall(r"\w+", term.casefold()))


def item(label, score, reason):
    return {
        "song": " ".join(label.split())[:256],
        "score": round(float(score), 6),
        "reason": reason,
    }


def response(route, message, rows, start, **phases):
    times = {name: round(float(phases.get(name, 0)), 4) for name in STAGES}
    times["total"] = elapsed(start)
    return {
        "version": VERSION,
        "request_id": uuid4().hex,
        "route": route,
        "message": message,
        "bridges": rows,
        "timing_ms": times,
    }


def why(ev, slot, count):
    routes = ev["routes"]
    phrases = []
    if "NEXT_TRACK" in routes and count:
        side = (
            "followed the opening song" if slot == 0 else "came before the destination"
        )
        phrases.append(
            f"It {side} in {count} recorded playlist transition{'s' if count != 1 else ''}."
        )
    if "Exact MLP" in routes:
        phrases.append(
            f"The neural model ranked it #{routes['Exact MLP']} for this gap using both endpoints."
        )
    if not phrases:
        raise ValueError("Missing retrieval evidence")
    # This is the largest additive term in the exact normalized Day 13 blend.
    terms = (
        "the neural model",
        "shared playlist creators",
        "shared tags",
        "Cornac playlist patterns",
        "its original rank",
    )
    parts = ev["parts"]
    if len(parts) != 5 or abs(sum(parts) - ev["score"]) > 1e-5:
        raise ValueError("Contribution drift")
    if max(parts) > 0:
        phrases.append(
            "The largest part of its score came from "
            + terms[parts.index(max(parts))]
            + "."
        )
    return " ".join(phrases)


class Engine:
    def __init__(self):
        self.app = application()
        self.warm = Demo(self.app.service)
        self.cold = ColdBridges(self.app.service, dict(metadata()))
        self.names = {}
        for i, label in enumerate(self.app.labels):
            name = key(label)
            self.names[name] = i if name not in self.names else None
        self.popular = []
        for idx in self.cold.popular[:16]:
            i = int(idx)
            n = int(self.app.service.c.popularity[i])
            self.popular.append(
                (
                    i,
                    item(
                        self.app.labels[i],
                        n,
                        f"Playlist creators chose this song in {n:,} training playlists.",
                    ),
                )
            )

    def identify(self, q):
        return tuple(self.names.get(key(q[k])) for k in ("opening", "destination"))

    def defaults(self, q, start):
        excluded = {key(q[k]) for k in ("opening", "destination")}
        picks = [v for _, v in self.popular if key(v["song"]) not in excluded]
        pairs = [
            {"songs": picks[i : i + 2], "transitions": [None] * 3}
            for i in range(0, 10, 2)
        ]
        return response(
            "popular",
            "The ranker is busy or timed out. These are cached popular songs. The numbers show training playlist counts.",
            pairs,
            start,
        )

    def __call__(self, q):
        start = perf_counter()
        if q["mode"] == "warm":
            a, d = self.identify(q)
            if a is None or d is None or a == d:
                return response(
                    "empty",
                    "No unique match. Enter each title followed by its artist, or choose Cold start.",
                    [],
                    start,
                    lookup=elapsed(start),
                )
            lookup = elapsed(start)
            r = self.warm.request(a, d, policy="mmr")
            now = perf_counter()
            rows = []
            for row in r["slate"]:
                items = []
                for j, ev in enumerate(row["evidence"]):
                    items.append(
                        item(
                            self.app.labels[row["path"][j + 1]],
                            ev["score"],
                            why(ev, j, row["counts"][2 * j]),
                        )
                    )
                rows.append({"songs": items, "transitions": row["counts"]})
            return response(
                "blend",
                "Local neural and graph search, then the Day 13 blend and artist diversity. Scores are relative to each gap.",
                rows,
                start,
                lookup=lookup,
                retrieval=r["retrieval_ms"],
                features=r["feature_ms"],
                ranking=r["ranking_ms"],
                explanation=r["display_ms"] + elapsed(now),
            )
        # A new listener supplies only two sets of descriptive tags.
        ends = tuple(
            Endpoint(
                tags=tuple(
                    dict.fromkeys(
                        x.strip().casefold() for x in q[k].split(",") if x.strip()
                    )
                )
            )
            for k in ("opening", "destination")
        )
        if any(not set(e.tags).intersection(self.cold.vocab) for e in ends):
            return response(
                "empty",
                "No matching description for one or both sides. Try rock, indie or acoustic.",
                [],
                start,
                lookup=elapsed(start),
            )
        lookup = elapsed(start)
        before = perf_counter()
        pools, evidence = self.cold.retrieve(*ends)
        retrieval = elapsed(before)
        before = perf_counter()
        from retrieval.release_policy import artist_mmr, order_pairs

        pairs = artist_mmr(order_pairs(pools), self.cold.artists, 0.25)[:5]
        ranking = elapsed(before)
        now = perf_counter()
        rows = []
        for x, y in pairs:
            tracks = []
            for j, idx in enumerate((int(x), int(y))):
                rank = list(pools[j]).index(idx) + 1
                song = self.app.labels[idx]
                if idx in evidence[j].get("Tags", ()):
                    terms = [
                        tag
                        for e in ends
                        for tag in e.tags
                        if tag in self.cold.vocab
                        and self.app.service.tags[idx, self.cold.vocab[tag]] > 0
                    ]
                    if not terms:
                        raise ValueError("Missing tag evidence")
                    reason = (
                        "Its catalog tags match "
                        + ", ".join(dict.fromkeys(terms))[:145]
                        + ". No listening history was used."
                    )
                else:
                    reason = "Popular in training playlists. It fills a gap where too few songs matched the tags."
                tracks.append(item(song, 1 / (60 + rank), reason))
            rows.append(
                {
                    "songs": tracks,
                    "transitions": [None, int(self.app.service.c.edges[x, y]), None],
                }
            )
        return response(
            "tags",
            "New listener. Only the supplied tags and training popularity guide these choices. Scores reflect list position.",
            rows,
            start,
            lookup=lookup,
            retrieval=retrieval,
            ranking=ranking,
            explanation=elapsed(now),
        )
