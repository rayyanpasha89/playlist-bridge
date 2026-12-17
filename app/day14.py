"""Day 14. This client renders a single response, with no inference dependencies."""

from time import perf_counter

import requests
import streamlit as st

from deployment.day14.client import connect, post

st.set_page_config(page_title="Playlist Bridge | Explain a bridge", layout="centered")
st.title("Playlist Bridge")
st.caption("Day 14  /  Local API v1  /  Rayyan Pasha")


@st.cache_resource(scope="session")
def session():
    return connect()


def clear():
    for k in ("shown", "voted", "record", "choice"):
        st.session_state.pop(k, None)


mode = st.radio(
    "Starting point",
    ["Known songs", "Cold start"],
    horizontal=True,
    key="mode",
    on_change=clear,
)
cold = mode == "Cold start"
st.write(
    "New listener? Enter two sets of tags. No listening history is required."
    if cold
    else "Choose two songs you know. Enter each title followed by its artist."
)
with st.form("pair", border=False):
    a = st.text_input(
        "Opening tags" if cold else "Opening song",
        value="ambient, piano" if cold else "Fake Plastic Trees Radiohead",
        max_chars=160,
        key="left_" + str(cold),
    )
    d = st.text_input(
        "Destination tags" if cold else "Destination song",
        value="indie, rock" if cold else "The Scientist Coldplay",
        max_chars=160,
        key="right_" + str(cold),
    )
    submit = st.form_submit_button("Build five bridges", type="primary", key="build")
if submit:
    clear()
    if not a.strip() or not d.strip() or a.strip().casefold() == d.strip().casefold():
        st.warning("Fill in two different songs or descriptions.")
    else:
        try:
            with st.spinner("Finding songs and checking the reasons…"):
                start = perf_counter()
                result = post(
                    session(),
                    "bridges",
                    {
                        "mode": "cold" if cold else "warm",
                        "opening": a,
                        "destination": d,
                    },
                )
                ms = (perf_counter() - start) * 1000
                st.session_state["shown"] = (a, d, result, ms)
        except (requests.RequestException, ValueError, OverflowError):
            st.error(
                "The bridge service could not return a verified result. Check the local API and try again. Older suggestions have been cleared."
            )

if "shown" not in st.session_state:
    if not submit:
        st.info(
            "Keep the example or replace it. Each result includes two songs and a reason for each choice."
        )
    st.stop()
left, right, r, latency = st.session_state["shown"]
if r["route"] == "empty":
    st.info(r["message"])
    st.stop()
fallback = r["route"] == "popular"
if fallback:
    st.warning(r["message"])
else:
    st.caption(r["message"])
st.text(f"{left}   →   ?   →   ?   →   {right}")
st.caption(
    f"API round trip {latency:.1f} ms  ·  One local request  ·  Browser rendering excluded"
)
for j, row in enumerate(r["bridges"], 1):
    with st.container(border=True):
        st.subheader(f"Bridge {j}")
        for n, track in enumerate(row["songs"], 1):
            st.text(f"{n}. {track['song']}")
            st.write(track["reason"])
        if not fallback:
            counts = " / ".join(
                "unknown" if x is None else str(x) for x in row["transitions"]
            )
            st.caption(
                "Times each step appeared in training playlists, in order  ·  " + counts
            )
with st.expander("How fast was it?"):
    times = r["timing_ms"]
    for key, name in (
        ("lookup", "Input lookup"),
        ("retrieval", "Song search"),
        ("features", "Feature lookup"),
        ("ranking", "Ranking and pairing"),
        ("explanation", "Variety and reasons"),
        ("total", "Server computation"),
    ):
        st.text(f"{name}   {times[key]:.2f} ms")
    st.caption(
        "Zero can mean a stage was unused. These are single-request timings. The scores below describe relative ranking, not listener preferences."
    )
with st.expander("See the API response"):
    st.json({k: v for k, v in r.items() if k != "request_id"}, expanded=2)
if not fallback:
    if st.session_state.get("voted"):
        st.success("Choice saved on this Mac.")
    elif st.toggle(
        "Allow one anonymous choice to be saved on this Mac", value=False, key="record"
    ):
        st.caption(
            "This optional log stores time, recommendation method and row number only. Leave off for demonstrations."
        )
        num = st.selectbox(
            "Which bridge would you try?", [1, 2, 3, 4, 5], index=None, key="choice"
        )
        if st.button("Record my choice", disabled=num is None, key="save"):
            try:
                post(
                    session(), "click", {"position": num, "request_id": r["request_id"]}
                )
                st.session_state["voted"] = True
                st.rerun()
            except (ValueError, requests.RequestException):
                st.warning(
                    "This choice could not be confirmed. It may have expired or already been recorded."
                )
st.caption(
    "Five alternatives ready  ·  " + mode + "  ·  Response " + r["request_id"][:8]
)
