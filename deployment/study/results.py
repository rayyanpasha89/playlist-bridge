"""Local anonymous study. Separate researcher-only extraction from the blinded UI."""

import csv
import json
import secrets
import sqlite3
from collections import Counter, defaultdict
from contextlib import closing
from datetime import UTC, datetime

import numpy as np

from deployment.study.deck import DECK, GROUPS, ROOT
from deployment.study.design import verified
from mlops.bundle import require

QUESTIONS = {
    "coherence": "The four songs fit together",
    "smooth": "The transitions feel smooth",
    "novelty": "These choices surprise me",
    "discovery": "I found music I want to explore",
    "save": "I would save this bridge",
}
PREF = ("A", "B", "Tie", "Neither")
DB = ROOT / "answers.sqlite"


def enroll(path, stamp):
    token = secrets.token_hex(16)
    require(not path.is_symlink(), "Unexpected response file")
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("begin immediate")
        db.execute(
            "create table if not exists consent(pid text primary key, pack integer unique, deck text)"
        )
        db.execute(
            "create table if not exists answer(pid text, pos integer, payload text, primary key(pid,pos))"
        )
        n, m = db.execute(
            "select count(*),count(case when deck!=? then 1 end) from consent", (stamp,)
        ).fetchone()
        require(not m and n < 20, "Closed study")
        db.execute("insert into consent values (?,?,?)", (token, n, stamp))
        return token, n, stamp


def validate(answer):
    if answer is None:
        return
    require(
        set(answer) == {"A", "B", "preference", "listened"}
        and answer["preference"] in PREF
        and type(answer["listened"]) is bool,
        "Incomplete comparison",
    )
    for side in ("A", "B"):
        require(
            answer[side].keys() == QUESTIONS.keys()
            and all(type(x) is int and 1 <= x <= 5 for x in answer[side].values()),
            "Incomplete rating",
        )


def save(path, person, pos, answer):
    validate(answer)
    require(path.is_file() and not path.is_symlink(), "Missing response file")
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("begin immediate")
        require(
            db.execute("select * from consent where pid=?", person[:1]).fetchone()
            == person,
            "Session drift",
        )
        count = db.execute(
            "select count(*) from answer where pid=?", person[:1]
        ).fetchone()[0]
        require(count == pos and 0 <= pos < 10, "Already submitted or out of order")
        db.execute(
            "insert into answer values (?,?,?)", (person[0], pos, json.dumps(answer))
        )


def extract(path, deck, stamp):
    require(not path.is_symlink(), "Unexpected response file")
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)) as db:
        db.execute("begin")
        consents = dict(
            db.execute("select pid,pack from consent where deck=?", (stamp,))
        )
        require(
            len(consents) == db.execute("select count(*) from consent").fetchone()[0],
            "Study changed",
        )
        require(
            sorted(consents.values()) == list(range(len(consents)))
            and len(consents) <= 20,
            "Invalid pack assignment",
        )
        rows = []
        next_position = Counter()
        skipped = 0
        for pid, pos, payload in db.execute("select * from answer order by pid,pos"):
            require(
                pid in consents and next_position[pid] == pos and pos < 10,
                "Invalid response sequence",
            )
            next_position[pid] += 1
            answer = json.loads(payload)
            validate(answer)
            if answer is None:
                skipped += 1
                continue
            task = deck["packs"][consents[pid]][pos]
            left, right = task["arms"]
            row = {
                "person": pid,
                "position": pos + 1,
                "comparator": right if left == "boost" else left,
                "boost_side": "A" if left == "boost" else "B",
                "basis": "listened" if answer["listened"] else "metadata",
                "preference": {"A": left, "B": right}.get(
                    answer["preference"], answer["preference"]
                ),
            }
            for side, arm in zip(("A", "B"), (left, right), strict=True):
                for metric, value in answer[side].items():
                    row[("boost" if arm == "boost" else "other") + "_" + metric] = value
            rows.append(row)
    return rows, {
        "consented": len(consents),
        "judgments": len(rows),
        "skipped": skipped,
        "unanswered": len(consents) * 10 - len(rows) - skipped,
    }


def analyze(rows):
    output = {}
    for group in GROUPS:
        for basis in ("listened", "metadata"):
            data = [r for r in rows if r["comparator"] == group and r["basis"] == basis]
            if not data:
                continue
            people = defaultdict(list)
            for r in data:
                people[r["person"]].append(
                    [
                        int(r["preference"] == "boost") - int(r["preference"] == group),
                        *(r["boost_" + k] - r["other_" + k] for k in QUESTIONS),
                    ]
                )
            means = np.array([np.mean(items, axis=0) for items in people.values()])
            n = len(means)
            indices = np.random.default_rng(42).integers(n, size=(5000, n))
            low, high = np.percentile(means[indices].mean(axis=1), [2.5, 97.5], axis=0)
            output[group + "_" + basis] = {
                "participants": n,
                "comparisons": len(data),
                "preference": dict(Counter(r["preference"] for r in data)),
                "boost_left": sum(r["boost_side"] == "A" for r in data),
                "preference_by_boost_side": {
                    side: dict(
                        Counter(
                            r["preference"] for r in data if r["boost_side"] == side
                        )
                    )
                    for side in ("A", "B")
                },
                "paired_differences": {
                    k: {
                        "mean": float(means[:, j].mean()),
                        "ci95": [float(low[j]), float(high[j])] if n >= 10 else None,
                    }
                    for j, k in enumerate(["net_preference", *QUESTIONS])
                },
            }
    return output


def export():
    if not DB.exists():
        print("No study database. No results to export.")
        return
    rows, summary = extract(DB.absolute(), *verified(DECK))
    target = ROOT / datetime.now(UTC).strftime("export-%Y%m%dT%H%M%S%f")
    target.mkdir(mode=0o700)
    with (target / "summary.json").open("x") as f:
        json.dump(
            {**summary, "comparisons": analyze(rows)}, f, indent=2, allow_nan=False
        )
    if rows:
        with (target / "judgments.csv").open("x", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    print(summary)


if __name__ == "__main__":
    export()
