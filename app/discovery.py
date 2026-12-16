"""Loopback-only, opt-in research example. Independent of the main app and study."""

import pickle
import sqlite3
import subprocess

import numpy as np
import streamlit as st

from deployment.quality import cold_discovery as cold
from deployment.quality.demo import Challenger
from deployment.sprint.host import application
from mlops.bundle import require

st.set_page_config(page_title="Playlist Bridge · A new song in bridge five")
st.title("A new song in bridge five")
st.caption(
    "Local CPU experiment · No listening history, feedback collection or cloud calls"
)
st.markdown(
    "Try a recording that no training playlist contained. Only a repeated song in the fifth "
    "bridge can change. The other four bridges stay as they were."
)


@st.cache_resource(max_entries=1, show_spinner="Checking the local challenger…")
def models():
    app = application()
    return app, Challenger(app, bundled=True)


@st.cache_resource(
    max_entries=1, show_spinner="Checking identities and building the local tag index…"
)
def catalog():
    return cold.Discovery()


def endpoint(label, key, default):
    term = st.text_input(
        label, key=key, placeholder="Artist or title, or leave blank for the example"
    )
    if not term.strip():
        return default
    options = app.search(term)
    if not options:
        st.info("No matching training song. Try another spelling or clear the search.")
        return None
    return st.selectbox(
        label + " matches",
        options,
        format_func=lambda i: app.labels[i],
        key=key + "_match",
    )


try:
    app, model = models()
except (
    OSError,
    ValueError,
    RuntimeError,
    ImportError,
    KeyError,
    EOFError,
    pickle.UnpicklingError,
    subprocess.CalledProcessError,
):
    st.error("The local challenger could not be verified. Use the main reference demo.")
    st.stop()

examples = (
    np.random.default_rng(42).choice(2500, 24, replace=False).reshape(12, 2).tolist()
)
sample = st.selectbox(
    "Example endpoints from the training catalog",
    range(len(examples)),
    format_func=lambda k: f"{k + 1}. " + " → ".join(app.labels[i] for i in examples[k]),
    index=2,
    key="example",
    help="Example 3 demonstrates discovery. Example 1 shows the fallback for a missing artist ID.",
)
a = endpoint("Opening song", "opening", examples[sample][0])
d = endpoint("Destination song", "destination", examples[sample][1])
if a is None or d is None:
    st.stop()
if a == d:
    st.warning("Choose two different endpoints.")
    st.stop()

try:
    rows = model.recommend(a, d, False)["bridges"]
    shown = [t for row in rows for t in row["path"][1:3]]
    side = cold.replaceable(a, d, shown)
except (RuntimeError, ValueError, KeyError, IndexError):
    st.error("Unable to build five verified bridges for these endpoints.")
    st.stop()

st.header("Original fifth bridge")
st.text(" → ".join(app.labels[i] for i in rows[4]["path"]))
st.caption(
    "Observed transitions in path order · " + " / ".join(map(str, rows[4]["counts"]))
)
with st.expander("Check the first four bridges"):
    for j, row in enumerate(rows[:4], 1):
        st.text(f"{j}. " + " → ".join(app.labels[i] for i in row["path"]))

if side is None:
    st.info("Both middle songs are unique in their columns. Keeping the fifth bridge.")
    st.stop()
st.text("Repeated in this position · " + app.labels[shown[8 + side]])
if not st.toggle(
    "Try a new artist in bridge five",
    key="discover",
    help="The first request loads the private metadata and can take about 15 seconds.",
):
    st.stop()
try:
    index = catalog()
    require(index.songs == app.service.c.songs, "Catalog order changed")
    result = index.choose(a, d, shown)
    if result["reason"] != "selected":
        reason = {
            "missing_tags": "A neighboring song lacks supported tags.",
            "unknown_artist": "A retained artist ID is missing.",
            "no_match": "No different artist matched both neighbors.",
        }[result["reason"]]
        st.info(reason + " Keeping the original fifth bridge.")
        st.stop()
    choice = result["balanced"]
    item = choice["item"]
    changed = cold.substitute(a, d, shown, result["side"], item)
    _, artist, title = index.describe(item)
except (
    OSError,
    ValueError,
    RuntimeError,
    ImportError,
    sqlite3.Error,
    KeyError,
    IndexError,
):
    st.warning(
        "The metadata catalog could not be verified. Keeping the original fifth bridge."
    )
    st.stop()

st.header("Discovery alternative")
st.text(
    " → ".join(
        f"{title} — {artist}" if i == item else app.labels[i]
        for i in (a, *changed[8:], d)
    )
)
st.text(f"No training history · {title} — {artist}")
counts = [
    str(n) if j == (2 if side == 0 else 0) else "unavailable"
    for j, n in enumerate(rows[4]["counts"])
]
st.caption("Training transitions in path order · " + " / ".join(counts))
st.caption(
    f"Tag cosine to the adjacent endpoint {choice['endpoint']:.3f} · "
    f"to the other middle song {choice['partner']:.3f}. "
    "The harmonic mean favors support on both sides. The new song has no training counts or neural vector."
)
st.caption(
    "The first four bridges are unchanged. On 1,000 development playlists this rule "
    "introduced a new song 832 times. It recovered none of the 335 hidden cold songs "
    "and showed no improvement in loudness continuity. Listening preference remains unknown."
)
