"""Check server outputs before exposing local metadata to the editor."""

import math

from jsonschema import Draft202012Validator

from deployment.day14.contract import COUNT, POS, TEXT, array, obj
from deployment.studio.model import MODES
from mlops.bundle import require

ID = {"type": "integer", "minimum": 0}
RANK = {"type": "integer", "minimum": 1}
SONG = obj(
    id=ID,
    title=TEXT,
    artist=TEXT,
    year={"type": ["integer", "null"]},
    album={"type": "string", "maxLength": 256},
)
RANKS = {"type": "object", "minProperties": 1, "additionalProperties": RANK}
WHY = {"type": "string", "minLength": 1, "maxLength": 768}
FACTS = {
    "blend": obj(reason=WHY, parts=array(POS, 5), score=POS, ranks=RANKS),
    "tags": obj(reason=WHY, ranks=RANKS),
    "popular": obj(reason=WHY, playlists=RANK),
    "boost": obj(
        reason=WHY, rank=RANK, sources=array(TEXT, 1, 8), tail={"type": "boolean"}
    ),
}
PAIR = {
    mode: Draft202012Validator(
        obj(songs=array(SONG, 2), facts=array(fact, 2), counts=array(COUNT, 3))
    )
    for mode, fact in FACTS.items()
}
SEARCH = Draft202012Validator(array(SONG, 0, 8))
WARM = set(MODES) - {"tags", "popular"}
DEEP = WARM - {"blend"}
STAGES = {
    "blend": {"retrieval_ms", "feature_ms", "ranking_ms", "display_ms"},
    "tags": {"tag_search_and_pairing", "explanation"},
    "boost": {"search_and_features", "ranking", "pairing", "explanation"},
}
OUTPUT_FIELDS = {
    "blend": {"shared_playlists", "stages"},
    "boost": {"shared_playlists", "stages", "reserve", "sizes"},
    "tags": {"matched", "stages"},
    "popular": {"fallback"},
    "empty": set(),
}


def validate(result, mode, ends, songs):
    route = result["route"]
    rows = result["pairs"]
    fallback = result.get("fallback", False)
    profile = "boost" if route in DEEP else route
    fields = {"route", "pairs"} | OUTPUT_FIELDS.get(profile, set())
    if not fallback:
        fields.update(("cached", "compute_ms"))
        require(
            math.isfinite(result["compute_ms"]) and result["compute_ms"] >= 0,
            "Invalid computation time",
        )
    require(
        set(result) == fields
        and type(fallback) is bool
        and type(result.get("cached", False)) is bool
        and (not result.get("cached") or route in WARM),
        "Unexpected output",
    )
    if route in DEEP:
        pos = result["reserve"]
        require(
            (type(pos) is int and (pos in (-1, 0) or 6 <= pos <= 100))
            if route == "discover"
            else pos is None,
            "Invalid discovery choice",
        )
        require(
            len(result["sizes"]) == 2
            and all(type(n) is int and 100 <= n <= len(songs) for n in result["sizes"]),
            "Invalid pool sizes",
        )
    if route == "empty":
        require(
            mode == "tags" and not fallback and rows == [], "Unexpected empty slate"
        )
        return
    require(
        (route == "popular" if fallback else route == mode)
        and len(rows) == 5
        and mode in MODES,
        "Wrong route or slate length",
    )
    if route in WARM:
        require(
            type(result["shared_playlists"]) is int and result["shared_playlists"] >= 0,
            "Shared count",
        )
    if route == "tags":
        require(
            len(result["matched"]) == 2
            and all(
                known and set(known).issubset(requested)
                for known, requested in zip(result["matched"], ends, strict=True)
            ),
            "Unrequested tag",
        )
    if route != "popular":
        require(
            set(result["stages"]) == STAGES[profile]
            and all(math.isfinite(n) and n >= 0 for n in result["stages"].values()),
            "Timing",
        )
    pairs = set()
    schema = PAIR.get(route, PAIR["boost"])
    for row in rows:
        require(schema.is_valid(row), "Incomplete song evidence")
        ids = tuple(s["id"] for s in row["songs"])
        require(
            all(type(s["id"]) is int and s == songs[s["id"]] for s in row["songs"])
            and ids[0] != ids[1]
            and ids not in pairs,
            "Invalid song identity",
        )
        require(
            mode not in WARM or not set(ids).intersection(ends), "Repeated endpoint"
        )
        pairs.add(ids)
        left, middle, right = row["counts"]
        require(
            middle is not None
            and all(x is None or type(x) is int for x in (left, middle, right))
            and all((x is None) == (mode not in WARM) for x in (left, right)),
            "Unknown link",
        )
        if route == "blend":
            for fact in row["facts"]:
                require(
                    math.isclose(sum(fact["parts"]), fact["score"], abs_tol=1e-5),
                    "Contribution mismatch",
                )
    if route == "distinct":
        require(len({i for pair in pairs for i in pair}) == 10, "Repeated pick")
