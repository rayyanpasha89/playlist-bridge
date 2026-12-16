"""EXP-109. Bound recording-only repairs on the archived cross-artist lists."""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

from data_pipeline.aotm import file_hash
from deployment.day11.audit import CATALOG
from deployment.quality import artist_audit, cohorts, curator_audit, visibility
from mlops.bundle import require

OUT = artist_audit.OUT
REPORT = OUT / "artist_ceiling.json"
PROTOCOL = Path("docs/artist_ceiling_protocol.md")
ROUTES = ("reference", "boost")


def observe(q, ids, artists, display):
    """Rows only correspond to bridges in the second ledger."""
    require(
        len(q) == 4
        and len(set(q)) == 4
        and all(type(i) is int and 0 <= i < len(artists) for i in (*q, *ids))
        and curator_audit.both_different(q, artists),
        "Strict cross-artist identities required",
    )
    a, b, c, d = q
    require(not {a, d}.intersection(ids), "Endpoint in results")
    if display:
        visibility.visible(q, ids)
        columns = ids[::2], ids[1::2]
    else:
        columns = ids[:10], ids[10:]
        require(
            len(ids) == 20 and all(len(set(col)) == 10 for col in columns),
            "Distinct top tens required",
        )
    targets = artists[b], artists[c]
    choices = tuple({artists[i] for i in col if artists[i]} for col in columns)
    exact = sum(t in col for t, col in zip((b, c), columns, strict=True))
    correct = sum(t in col for t, col in zip(targets, choices, strict=True))
    stats = {
        "exact_song": exact,
        "artist_only": correct - exact,
        "missing_artist": 2 - correct,
        "any_artist": int(correct > 0),
        "both_columns": int(correct == 2),
    }
    if display:
        ordered = any(
            (artists[i], artists[j]) == targets for i, j in zip(*columns, strict=True)
        )
        stats["ordered_artists"] = int(ordered)
        stats["recombination_only"] = int(correct == 2 and not ordered)
    return stats, targets, choices


def aggregate(observations):
    """Compute the complete off-diagonal mean using per-column frequencies."""
    n = len(observations)
    require(n > 1, "Other playlists required")
    totals = Counter()
    counts = (Counter(), Counter())
    for stats, _, choices in observations:
        totals.update(stats)
        for freq, col in zip(counts, choices, strict=True):
            freq.update(col)
    all_hits = sum(
        freq[t]
        for _, targets, _ in observations
        for freq, t in zip(counts, targets, strict=True)
    )
    diagonal = totals["exact_song"] + totals["artist_only"]
    return {**totals, "other_lists_expected_positions": (all_hits - diagonal) / (n - 1)}


def summarize(panel, path, proof, display):
    rows = {m: [] for m in ROUTES}
    keys = []
    prior = visibility.REPORT if display else artist_audit.REPORT
    controls = json.loads(prior.read_text())["groups"]["both_different"]
    with path.open() as stream:
        header = json.loads(next(stream))
        require(
            all(header[k] == proof[k] for k in ("model", "source", "panel")),
            "Header drift",
        )
        with CATALOG.open(newline="") as f:
            artists = [r["artist_id"] for r in csv.DictReader(f)]
        for (q, key, cross), line in zip(panel, stream, strict=True):
            entry = json.loads(line)
            require(entry["key"] == cohorts.digest(q), "Query drift")
            if not cross:
                continue
            keys.append(key)
            if display:
                visibility.observe(q, entry)
            for name in ROUTES:
                row = entry[name] if display else entry[name]["mmr"]
                curator_audit.verify_metrics(q, row)
                stats = observe(
                    q, row["display" if display else "ids"], artists, display
                )
                hits = controls[name]["exact"] if display else controls[name]["exact5"]
                require(row["exact5"] == hits == 0, "Prior exact result drift")
                if not display:
                    require(
                        stats[0]["exact_song"] == 2 * row["slot_hit10"], "Song drift"
                    )
                rows[name].append(stats)
    result = {name: aggregate(values) for name, values in rows.items()}
    for name in ROUTES:
        require(
            result[name]["exact_song"]
            == controls[name]["positions" if display else "hits10"],
            "Position drift",
        )
    delta = [
        b[0]["any_artist"] - a[0]["any_artist"]
        for a, b in zip(rows["reference"], rows["boost"], strict=True)
    ]
    return {
        **result,
        "playlists": len(keys),
        "clusters": len(set(keys)),
        "any_artist_delta": visibility.contrast(keys, delta),
    }


def audit():
    first = json.loads((OUT / "evidence.json").read_text())
    second = json.loads(visibility.EXPOSURE.read_text())
    authors = json.loads(curator_audit.REPORT.read_text())
    run = first["run"]
    ledgers = [artist_audit.SCORES, curator_audit.SECOND]
    require(
        [file_hash(p) for p in ledgers]
        == authors["ledger_hashes"]
        == [run["residual_hash"], second["ledger"]]
        and run["model"] == second["model"]
        and file_hash(cohorts.__file__) == first["fit"]["binding"]["cohorts.py"]
        and file_hash(curator_audit.__file__) == authors["source"]
        and file_hash(visibility.__file__)
        == json.loads(visibility.REPORT.read_text())["source"],
        "Archive drift",
    )
    cases = list(curator_audit.recover(run["panel"], second["panel"]))
    results = {}
    for i, (label, proof) in enumerate((("first", run), ("second", second))):
        group = summarize(cases[i * 1000 : (i + 1) * 1000], ledgers[i], proof, bool(i))
        old = authors["groups"][label + "_different"]
        require(
            all(group[k] == old[k] for k in ("playlists", "clusters")), "Subgroup drift"
        )
        results[label] = group
    return {
        "protocol": file_hash(PROTOCOL),
        "source": file_hash(__file__),
        "ledger_hashes": authors["ledger_hashes"],
        "catalog": file_hash(CATALOG),
        "draws": 2000,
        "seed": 42,
        "groups": results,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--record", action="store_true")
    args = parser.parse_args()
    if args.record:
        require(not REPORT.exists(), "Preserve previous results")
        result = audit()
        with REPORT.open("x") as out:
            print(json.dumps(result, indent=2, allow_nan=False), file=out)
    else:
        saved = json.loads(REPORT.read_text())
        require(saved == audit(), "Changed artist bounds")
    print(REPORT)
