"""EXP-110. Verify saved choices, then join validation identities and audio."""

import argparse
import json
import math
from collections import Counter
from pathlib import Path

import numpy as np

from data_pipeline.aotm import file_hash, playlists, windows
from data_pipeline.multimodal import read_summary
from deployment.day11.audit import ARCHIVE, REPLAY, SOURCES
from deployment.day11.tournament import percentiles
from deployment.quality import cohorts, curator_audit, visibility
from deployment.quality import cold_discovery as cold
from deployment.quality import discovery_check as trial
from evaluation.charter_metrics import artist_ild
from experiments.cohort_design import select_panels
from mlops.bundle import require

ROUTES = ("original", *cold.ARMS)


def resolve(warm, extra, expected):
    """Same endpoint eligibility, exclusions and draw as EXP-85. Preserve raw song keys."""
    panel = trial.read(curator_audit.OUT / "evidence.json")["run"]["panel"]
    index = {s: i for i, s in enumerate(warm)}
    seen, later = set(), []
    for record in playlists(ARCHIVE):
        ts = record["timestamp"]
        if not ts or ts >= panel["stop"]:
            continue
        segments = record["filtered_lists"]
        if ts < panel["start"]:
            for segment in segments:
                seen.update(windows(segment))
        else:
            later.append((ts, record["mix_id"], segments))
    prior = trial.read(curator_audit.OLD)["cohort_hashes"]
    blocked = set()
    for label, group in zip(
        ("original_head", "additional_head", "additional_broad"),
        select_panels(later, seen.copy(), index)[:3],
        strict=True,
    ):
        require(
            cohorts.digest([q for _, q in group]) == prior[label], "Exclusion drift"
        )
        blocked.update(source for source, _ in group)

    # sample() checks endpoint membership separately from the values it emits.
    class RawSongs:
        def __contains__(self, song):
            return song in index

        def get(self, song, default):
            return song

    chosen, n = cohorts.sample(later, seen, RawSongs(), blocked, 2000)
    require(n == 3563 and len(blocked) == 1650 and len(chosen) == 2000, "Cohort drift")
    raw = [q for _, q in chosen[1000:]]
    require(
        [tuple(index.get(s, -1) for s in q) for q in raw] == expected,
        "Raw window mismatch",
    )
    unresolved = {s for q in raw for s in q[1:3] if s not in index}
    index.update((s, cold.WARM + i) for i, s in enumerate(extra) if s in unresolved)
    return [(index.get(q[1], -1), index.get(q[2], -1)) for q in raw]


def jump(left, song, right, field):
    if None in (left, song, right):
        return None
    if field == "loudness":
        return max(abs(left - song), abs(right - song))
    require(field == "tempo" and min(left, song, right) > 0, "Invalid tempo")
    return max(abs(math.remainder(math.log2(x / song), 1.0)) for x in (left, right))


def compare(records):
    """Keep only triplets complete for all three policies. Resample whole curators."""
    groups = {}
    keys, values = [], []
    for key, row in records:
        if None not in row:
            keys.append(groups.setdefault(key, len(groups)))
            values.append(row)
    n, m = len(values), len(groups)
    result = {"complete": n, "missing": len(records) - n, "clusters": m}
    if m < 10:
        return {**result, "suppressed": True}
    data = np.asarray(values)
    require(data.shape == (n, 3) and np.isfinite(data).all(), "Invalid measurements")
    diff = data[:, 2] - data[:, 1]
    sums = np.bincount(keys, weights=diff)
    sizes = np.bincount(keys)
    draws = np.random.default_rng(42).integers(m, size=(2000, m))
    samples = sums[draws].sum(axis=1) / sizes[draws].sum(axis=1)
    return {
        **result,
        "means": dict(zip(ROUTES, data.mean(axis=0).tolist(), strict=True)),
        "balanced_minus_endpoint": float(diff.mean()),
        "ci95": np.percentile(samples, [2.5, 97.5]).tolist(),
        "lower": int((diff < 0).sum()),
        "higher": int((diff > 0).sum()),
        "same": int((diff == 0).sum()),
    }


def acoustics(selected, tracks):
    path = Path(SOURCES["msd_audio_summary"])
    require(
        file_hash(path)
        == trial.read(REPLAY)["source_and_catalog_sha256"]["msd_audio_summary"],
        "Summary drift",
    )
    needed = {i for _, row in selected for i in row}
    identity = {tracks[i][1]: tracks[i][0] for i in needed if tracks[i][1]}
    require(len(identity) == sum(bool(tracks[i][1]) for i in needed), "Duplicate track")
    values, _, _, _ = read_summary(path, identity)
    output: dict = {}
    for field in ("tempo", "loudness"):
        vals = {i: values.get(tracks[i][1], {}).get(field) for i in needed}
        records = [
            (key, [jump(vals[left], vals[t], vals[right], field) for t in items])
            for key, (left, right, *items) in selected
        ]
        output[field] = compare(records)
    primary = output["loudness"]
    output["meets_threshold"] = bool(
        not primary.get("suppressed")
        and primary["balanced_minus_endpoint"] <= -1.0
        and primary["ci95"][1] < 0
    )
    return output


def metrics(shown, target, names):
    pairs = list(zip(shown[::2], shown[1::2], strict=True))
    require(
        len(pairs) == len(set(pairs)) == 5 and all(x != y for x, y in pairs),
        "Invalid alternatives",
    )
    hits = [t for j, t in enumerate(target) if t >= 0 and t in shown[j::2]]
    return {
        "visible": len(hits),
        "warm_hits": sum(t < cold.WARM for t in hits),
        "cold_hits": sum(t >= cold.WARM for t in hits),
        "exact": int(target in pairs),
        "artist_ild": artist_ild(pairs, names),
        "distinct": len(set(shown)),
    }


def reduce():
    trial_data = trial.read(trial.PRIVATE)
    rows = trial_data.pop("rows")
    require(
        len(rows) == 1000 and trial_data["binding"] == trial.bindings(),
        "Selection drift",
    )
    panel = list(trial.originals())
    warm, extra = cold.catalogs()
    targets = resolve(warm.song_id, extra.song_id, [q for q, _, _ in panel])
    names = {
        i: s.strip().casefold() or "unknown" for i, s in enumerate(warm.fallback_artist)
    }
    tracks = dict(enumerate(zip(warm.song_id, warm.track_id, strict=True)))
    reasons = Counter()
    totals = {r: Counter() for r in ROUTES}
    unique = {r: set() for r in ROUTES}
    selected = []
    with cold.connection() as db:
        for ((a, _, _, d), key, shown), target, entry in zip(
            panel, targets, rows, strict=True
        ):
            require(
                entry["input"] == cohorts.digest([a, d, shown]) and entry["ms"] > 0,
                "Request drift",
            )
            pick = entry["choice"]
            reason = pick["reason"]
            reasons[reason] += 1
            displays = {r: shown for r in ROUTES}
            side = cold.replaceable(a, d, shown)
            require((side is None) == (reason == "no_repeat"), "Admission drift")
            if reason == "selected":
                require(side == pick["side"] and side is not None, "Invalid side")
                near, partner = cold.neighbors(a, d, shown, side)
                excluded = {warm.artist_id[i] for i in (a, partner, d)}
                items = []
                for route in cold.ARMS:
                    choice = pick[route]
                    item = choice["item"]
                    result = cold.substitute(a, d, shown, side, item)
                    require(
                        shown[:8] == result[:8]
                        and result[9 - side] == shown[9 - side]
                        and all(
                            0 < choice[t] <= 1.00001 for t in ("endpoint", "partner")
                        ),
                        "Changed bridge",
                    )
                    displays[route] = result
                    j = item - cold.WARM
                    tracks[item] = (extra.song_id[j], extra.track_id[j])
                    artist, name, title = cold.lookup(db, *tracks[item])
                    require(
                        artist
                        and artist not in excluded
                        and "" not in excluded
                        and name
                        and title,
                        "Invalid artist",
                    )
                    names[item] = name.casefold()
                    unique[route].add(item)
                    items.append(item)
                selected.append((key, (near, partner, shown[8 + side], *items)))
            else:
                require(
                    reason
                    in ("no_repeat", "unknown_artist", "missing_tags", "no_match"),
                    "Unexpected fallback",
                )
            baseline = metrics(shown, target, names)
            for route, slate in displays.items():
                m = metrics(slate, target, names)
                require(m["warm_hits"] == baseline["warm_hits"], "Lost position")
                totals[route].update(m)
                totals[route].update(
                    exact_gain=int(m["exact"] > baseline["exact"]),
                    exact_loss=int(m["exact"] < baseline["exact"]),
                )
    base = totals["original"]
    saved = trial.read(visibility.REPORT)["groups"]["all"]["boost"]
    require(
        base["visible"] == saved["positions"]
        and base["exact"] == saved["exact"]
        and np.isclose(
            base["artist_ild"] / 1000,
            trial.read(visibility.EXPOSURE)["boost"]["artist_ild5"],
        ),
        "Baseline drift",
    )
    results = {}
    for arm, tally in totals.items():
        results[arm] = {
            **tally,
            "unique_cold": len(unique[arm]),
            "artist_ild": tally["artist_ild"] / 1000,
            "distinct": tally["distinct"] / 1000,
        }
    cold_count = sum(t >= cold.WARM for pair in targets for t in pair)
    unavailable = sum(t < 0 for pair in targets for t in pair)
    require(
        cold_count + unavailable == 335 and len(panel) == 1000, "Availability drift"
    )
    return {
        **trial_data,
        "source": file_hash(__file__),
        "selections": file_hash(trial.PRIVATE),
        "playlists": len(panel),
        "cold_available": cold_count,
        "unavailable": unavailable,
        "reasons": dict(reasons),
        "routes": results,
        "different_choices": sum(row[-1] != row[-2] for _, row in selected),
        "acoustics": acoustics(selected, tracks),
        "both_selectors_ms": percentiles([r["ms"] for r in rows]),
        "selected_ms": percentiles(
            [r["ms"] for r in rows if r["choice"]["reason"] == "selected"]
        ),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    if args.record:
        require(not trial.OUT.exists(), "Preserve previous results")
        result = reduce()
        with trial.OUT.open("x") as out:
            print(json.dumps(result, indent=2, allow_nan=False), file=out)
    else:
        saved = trial.read(trial.OUT)
        require(saved == reduce(), "Discovery evidence drift")
    print(trial.OUT)
