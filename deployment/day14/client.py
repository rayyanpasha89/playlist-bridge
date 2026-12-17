"""Thin synchronous JSON client. Inference stays in a separate process."""

import requests

from .contract import VERSION, address, check


def connect():
    client = requests.Session()
    client.trust_env = False
    return client


def post(session, path, payload):
    if path not in ("bridges", "click"):
        raise ValueError("Invalid operation")
    body = check(
        "request" if path == "bridges" else "click", {"version": VERSION, **payload}
    )
    r = session.post(
        address() + "/v1/" + path, json=body, timeout=(0.4, 1.5), allow_redirects=False
    )
    if (
        r.status_code != 200
        or r.headers.get("Content-Type", "").split(";")[0] != "application/json"
    ):
        raise ValueError("Service unavailable")
    result = r.json()
    if path == "click":
        if result != {"version": VERSION, "recorded": True}:
            raise ValueError("Invalid receipt")
        return result
    reply = check("response", result)
    if reply["route"] not in (
        "popular",
        "empty",
        "tags" if body["mode"] == "cold" else "blend",
    ):
        raise ValueError("Wrong mode")
    return reply
