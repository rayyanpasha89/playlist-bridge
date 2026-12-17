"""Render only allowlisted aggregate counts and estimates from published formats."""

import csv
import json
from pathlib import Path

from mlops.bundle import require

ROOT = Path("experiments/results")


def read(name):
    return json.loads((ROOT / name).with_suffix(".json").read_text())


def count(label, value):
    return [label, value, f"{value:,}"]


def rate(label, value):
    return [label, value, f"{value:.2%}"]


def card(group, stage, title, scope, bars, note):
    return {
        "group": group,
        "stage": stage,
        "title": title,
        "scope": scope,
        "bars": bars,
        "note": note,
    }


def cards():
    data = read("day11_stage1_v1/report")["data"]
    history = data["history"]
    replay = read("sprint6_v1/classroom_display")
    r = replay["all"]
    candidates = r["retrieval"]
    with (ROOT / "sprint6_v1/ranking.csv").open(newline="") as f:
        blend = next(row for row in csv.DictReader(f) if row["policy"] == "blend")
    with (ROOT / "protected_evaluation_v1_mps/metrics.csv").open(newline="") as f:
        panel = {
            row["method"]: row for row in csv.DictReader(f) if row["budget"] == "100"
        }
    compare = read("quality_v1/curator_sensitivity")["groups"]["all"]
    recall = compare["playlist"]["recall"]
    support = read("quality_v1/endpoint_support")["pooled"]
    lyrics = read("quality_v1/music")
    neural = read("quality_v1/listwise")
    transfer = read("quality_v1/transfer")
    distinct = read("quality_v1/distinct")
    require(
        r["playlists"] == 450
        and candidates["kept100"] == 107
        and replay["pools_sha256"] == transfer["pool"]
        and float(blend["ndcg10"]) == transfer["all"]["blend"]["ndcg10"]
        and int(blend["hits10"]) == r["blend"]["hits10"]
        and support["all"]["requests"] == compare["playlists"] == 2000
        and support["all"]["boost"]["recall"] == recall["boost"]
        and neural["control"] == lyrics["control_ledger"]
        and lyrics["queries"] == neural["playlists"] == 1322
        and distinct["requests"] == int(panel["release"]["queries"]) == 1000
        and data["catalog"]["warm"] == 85051
        and history["gap_mismatches"] == 0
        and not any(
            [
                lyrics["advance_to_proposal"],
                neural["advance_to_proposal"],
                transfer["further_testing"],
                distinct["propose_test"],
            ]
        ),
        "Changed study scope",
    )
    train, valid, test = (
        history["chronology"][split][0] for split in ("train", "validation", "test")
    )
    result = [
        card(
            "Pipeline",
            "Data preparation · EXP-72",
            "What went into the catalog?",
            f"Art of the Mix supplied {train + valid + test:,} playlists. We split them by time and used the oldest {train:,} for training. The Million Song Dataset identifies recordings. Last.fm adds descriptive tags.",
            [
                count("Training playlists", train),
                count("Validation playlists", valid),
                count("Test playlists", test),
            ],
            f"Only {history['matched']:,} of {history['positions']:,} training positions had song IDs. Unknowns break the sequence. That left {history['unique_windows']:,} distinct four-song windows. Tags and metadata were collected retrospectively.",
        ),
        card(
            "Pipeline",
            "Stage 1 · EXP-79 & 80",
            "Which searches found the missing songs?",
            "We hid the two middle songs in 450 playlists and kept 100 candidates per gap. The bars count correct positions out of 900 in the recorded classroom comparison.",
            [
                count("Vector search", candidates["ann100"]),
                count("Three-way fusion", candidates["kept100"]),
            ],
            f"Adding word search and graph neighbors lost {candidates['lost_ann']} hits and gained {candidates['gained_ann']}. Fusion kept both songs on {candidates['kept100_joint']} playlists. Studio’s Balanced mode uses a different local search.",
        ),
        card(
            "Pipeline",
            "Stage 2 · EXP-81 & 116",
            "Did ranking move good candidates higher?",
            "Top-ten hits across the same 900 positions. The 90,000 candidate entries stayed fixed. The blend combines five signals. The transfer trial applied a tree model where it had evidence.",
            [
                count("Raw fusion", candidates["raw10"]),
                count("Blend", r["blend"]["hits10"]),
                count("Tree transfer", transfer["all"]["transfer"]["hits10"]),
            ],
            f"The blend reached {float(blend['ndcg10']):.5f} NDCG@10. This score gives more credit to earlier hits. The gain was uncertain, with a 95% interval from {float(blend['raw_ndcg_delta_lo']):+.5f} to {float(blend['raw_ndcg_delta_hi']):+.5f}.",
        ),
        card(
            "Pipeline",
            "Stage 3 · EXP-111",
            "How often did a match reach the screen?",
            "Playlists with at least one correct song in the right position among five rows, out of the original 450. Repeated songs count once per position.",
            [
                count("Basic pairing", r["stage1"]["by_5"]),
                count("Blend", r["blend"]["by_5"]),
                count("Blend + variety", r["mmr"]["by_5"]),
            ],
            f"Artist diversity rose from {r['blend']['artist_ild']:.3f} to {r['mmr']['artist_ild']:.3f} after reranking. Only {r['mmr']['shortlist']} complete historical pairs reached the shortlist. None reached the screen.",
        ),
        card(
            "Models",
            "Development · EXP-84, 85 & 103",
            "What changed with Deep search?",
            "Recall@100 across a separate 2,000 playlists and 4,000 hidden positions. Both methods kept 100 candidates per gap.",
            [
                rate("Frozen reference", recall["reference"]),
                rate("Deep search", recall["boost"]),
            ],
            f"Gain of {100 * recall['delta']:.2f} percentage points. The 95% interval was {100 * recall['ci95'][0]:.2f} to {100 * recall['ci95'][1]:.2f} points after grouping by creator. Only four complete pairs made the first five. Listener preferences remain unknown.",
        ),
        card(
            "Models",
            "Word counts · EXP-114 & 115",
            "Did lyrics help?",
            "Correct positions at 100 out of 2,644 in an earlier training check. We added lyric features, playlist walks or both to a tree model. All four used the same candidate songs.",
            [
                count(label, lyrics[k]["known_hits"])
                for label, k in (
                    ("Control", "control"),
                    ("With lyrics", "lyrics"),
                    ("With walks", "walks"),
                    ("With both", "combined"),
                )
            ],
            f"Academic word counts matched {lyrics['training']['lyrics']['joined']:,} of {lyrics['training']['lyrics']['catalog']:,} earlier songs. With both features, top-ten hits fell from {lyrics['control']['hits10']} to {lyrics['combined']['hits10']}. Studio uses no lyrics.",
        ),
        card(
            "Models",
            "Full-list prediction · EXP-117",
            "Did a neural ranker do better?",
            "NDCG@10 on the same 1,322 training checks with a stronger baseline. Three neural runs learned to rank a song against all the alternatives for its gap.",
            [
                [label, neural[k]["ndcg10"], f"{neural[k]['ndcg10']:.5f}"]
                for label, k in (
                    ("Context tree", "restricted"),
                    ("Neural ensemble", "ensemble"),
                )
            ],
            "The ensemble recovered seven extra positions at 100. Its early ranking score was slightly lower and the interval for the difference included zero. We kept the existing models.",
        ),
        card(
            "Outcomes",
            "Shared history · EXP-118",
            "Why show playlist overlap?",
            f"Deep search Recall@100 on the same 2,000 development playlists. Only {support['shared']['requests']} had endpoints that appeared together anywhere in training.",
            [
                rate("Appeared together", support["shared"]["boost"]["recall"]),
                rate("Never together", support["unseen_pair"]["boost"]["recall"]),
            ],
            "Those songs were also more popular and more often by the same artist. Overlap describes the data. It cannot predict whether you will enjoy this mix.",
        ),
        card(
            "Outcomes",
            "No repeats · EXP-119",
            "What if each of the ten picks is different?",
            "Playlists with at least one correctly placed song in five rows. This comparison uses only the first 1,000 Deep search cases.",
            [
                count("Deep search", distinct["archive"]["any"]),
                count("No repeats", distinct["distinct"]["any"]),
            ],
            f"Keeping the first pair and avoiding repeats gained {distinct['changes_per_playlist']['any']['wins']} playlists and lost {distinct['changes_per_playlist']['any']['losses']}. Exact pairs dropped from two to one. Choose this option for variety.",
        ),
        card(
            "Outcomes",
            "Frozen release · EXP-70",
            "What held up on later playlists?",
            "Recall@100 on 2,000 hidden positions from a separate, later period. Only the frozen reference and its controls have this evaluation.",
            [
                rate(label, float(panel[k]["recall"]))
                for label, k in (
                    ("Opening only", "opener"),
                    ("Creators + tags", "aa_tags"),
                    ("Frozen reference", "release"),
                )
            ],
            "All 513 songs outside the warm catalog counted as misses. No complete pair was recovered in five rows across 1,000 playlists. These results do not measure Studio or listener enjoyment.",
        ),
    ]
    return result
