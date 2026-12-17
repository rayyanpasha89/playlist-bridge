"""Loopback JSON contract shared by the HTTP service and presentation client."""

import json
import math
import os
from urllib.parse import urlsplit

from jsonschema import Draft202012Validator

VERSION = "playlist-bridge/1"
TEXT = {
    "type": "string",
    "minLength": 1,
    "maxLength": 256,
    "pattern": r"^[^\x00-\x1f]+$",
}
POS = {"type": "number", "minimum": 0}
KEY = {"type": "string", "pattern": "^[0-9a-f]{32}$"}
COUNT = {"type": ["integer", "null"], "minimum": 0}
STAGES = ("lookup", "retrieval", "features", "ranking", "explanation", "total")


def obj(**fields):
    return {
        "type": "object",
        "properties": fields,
        "required": list(fields),
        "additionalProperties": False,
    }


def array(schema, n, m=None):
    return {
        "type": "array",
        "items": schema,
        "minItems": n,
        "maxItems": n if m is None else m,
    }


INPUT = obj(
    version={"const": VERSION},
    mode={"enum": ["warm", "cold"]},
    opening=TEXT,
    destination=TEXT,
)
ITEM = obj(song=TEXT, score=POS, reason=TEXT)
PAIR = obj(songs=array(ITEM, 2), transitions=array(COUNT, 3))
OUTPUT = obj(
    version={"const": VERSION},
    request_id=KEY,
    route={"enum": ["blend", "tags", "popular", "empty"]},
    message=TEXT,
    bridges=array(PAIR, 0, 5),
    timing_ms=obj(**dict.fromkeys(STAGES, POS)),
)
CLICK = obj(
    version={"const": VERSION},
    request_id=KEY,
    position={"type": "integer", "minimum": 1, "maximum": 5},
)
SPECS = {
    k: Draft202012Validator(s)
    for k, s in {"request": INPUT, "response": OUTPUT, "click": CLICK}.items()
}


def check(kind, value):
    if not SPECS[kind].is_valid(value):
        raise ValueError("Invalid bridge message")
    if kind == "request":
        a, d = (value[k].strip().casefold() for k in ("opening", "destination"))
        if not a or not d or a == d:
            raise ValueError("Choose two different inputs")
    if kind == "response":
        if len(value["bridges"]) != (0 if value["route"] == "empty" else 5):
            raise ValueError("Incomplete recommendations")
        numbers = list(value["timing_ms"].values())
        for pair in value["bridges"]:
            numbers.extend(song["score"] for song in pair["songs"])
            if any(x is not None and type(x) is not int for x in pair["transitions"]):
                raise ValueError("Invalid count")
        if not all(math.isfinite(x) for x in numbers):
            raise ValueError("Invalid timing or score")
    return value


def encode(data):
    return json.dumps(
        data, allow_nan=False, ensure_ascii=False, separators=(",", ":")
    ).encode()


def address():
    raw = os.environ.get("PB_DAY14_API", "").rstrip("/")
    p = urlsplit(raw)
    if (
        p.scheme != "http"
        or p.hostname != "127.0.0.1"
        or not p.port
        or raw != f"http://127.0.0.1:{p.port}"
    ):
        raise ValueError("Set the local API address")
    return raw
