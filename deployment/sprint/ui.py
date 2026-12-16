"""Streamlit controls over the independent sprint challenger."""

import os
import sqlite3
from time import perf_counter

import pandas as pd
import requests
import streamlit as st

from deployment.sprint.telemetry import event


@st.cache_resource(max_entries=1)
def demo_resource(_app, catalog, live, graph):
    from deployment.sprint.serve import Demo

    return Demo(_app.service, live, graph)


@st.cache_resource(max_entries=1)
def cold_resource(_app, catalog):
    from deployment.sprint.serve import ColdRouter

    return ColdRouter(_app.service)


@st.cache_data(max_entries=1)
def example():
    from deployment.day11.catalog import expanded

    for row in expanded():
        if row.get("title") and row.get("artist_name"):
            return row["artist_name"] + " " + row["title"]
    raise ValueError("No cold metadata")


def record(policy, ms, count, warm=True):
    try:
        st.session_state["impression"] = (
            event("impression", model=policy, warm=warm, ms=ms, slate=count),
            policy,
            warm,
        )
    except OSError:
        st.session_state.pop("impression", None)
        st.warning("Timing log unavailable. Recommendations still work.")


def reaction():
    if "impression" not in st.session_state:
        return
    key, policy, warm = st.session_state["impression"]
    st.caption(
        "Optional feedback stays on this device. Selecting a thumb records one reaction for this slate."
    )
    rating = st.feedback(
        "thumbs", key="rating_" + key, disabled=st.session_state.get("rated") == key
    )
    if rating is not None and st.session_state.get("rated") != key:
        try:
            event("feedback", key, model=policy, warm=warm, reaction=rating)
            st.session_state["rated"] = key
            st.rerun()
        except OSError:
            st.warning("Feedback could not be saved.")


def cold(app):
    st.subheader("No listening history")
    if st.toggle("Build an ordered bridge", key="cold_bridge"):
        from deployment.sprint.cold_ui import show

        st.session_state.pop("rescue_result", None)
        st.session_state.pop("impression", None)
        show(app)
        return
    st.session_state.pop("cold_bridge_result", None)
    st.write(
        "Find related warm tracks from the metadata of a song absent from training, or use an anonymous popularity fallback."
    )
    if os.getenv("PB_BUNDLE_ONLY") == "yes":
        description = ""
        st.caption(
            "Enter an artist and title. This CPU demo only stores the warm catalog."
        )
    else:
        try:
            description = example()
        except (OSError, RuntimeError, ValueError, sqlite3.Error):
            description = ""
            st.warning(
                "Metadata example unavailable. The popularity fallback is available."
            )
    text = st.text_input(
        "Artist and title for a new track", value=description, key="cold_text"
    )
    empty = st.toggle("Use popularity only", key="no_history")
    if st.button("Find tracks", key="rescue"):
        start = perf_counter()
        try:
            rows = cold_resource(app, app.catalog_sha256).route("" if empty else text)
        except (OSError, ValueError, RuntimeError):
            from deployment.sprint.serve import rescue

            rows = rescue(app.service.c.popularity)
            st.warning("Text matching is unavailable. Showing training popularity.")
        ms = 1000 * (perf_counter() - start)
        st.session_state["rescue_result"] = (text, empty, rows, ms)
        record(
            "metadata" if rows[0][1] == "metadata" else "popularity",
            ms,
            len(rows),
            False,
        )
    saved = st.session_state.get("rescue_result")
    if saved and saved[:2] == (text, empty):
        st.caption(f"Cold route · {saved[3]:.1f} ms · no collaborative vector assigned")
        for i, reason, _ in saved[2]:
            st.write(app.labels[i], "·", reason)
        reaction()


def sprint(app, a, d):
    st.subheader("Experimental three-stage cascade")
    if app.service.snapshot is None:
        # Both the exact scorer and the remote vector query need verified weights.
        st.session_state.pop("sprint_result", None)
        st.session_state.pop("impression", None)
        st.warning(
            "The neural model is unavailable. Select Reference to generate bridges "
            "with collaborative and tag retrieval."
        )
        return
    live = os.getenv("PB_DEMO_LIVE") == "yes"
    root = os.getenv("PB_DEMO_GRAPH_ROOT") if live else None
    st.caption(
        ("Read-only classroom search" if live else "Local exact neural retrieval")
        + " · "
        + ("Neptune" if root else "local training graph")
        + " · 100 candidates per position"
    )
    policy = st.selectbox(
        "Reranking strategy",
        ["mmr", "blend", "switch", "capped", "debias_mmr", "logistic_mmr"],
        key="sprint_policy",
    )
    signature = (a, d, live, root, policy)
    if st.button(
        "Rank bridges", disabled=a is None or d is None or a == d, key="sprint_generate"
    ):
        st.session_state.pop("sprint_result", None)
        start = perf_counter()
        try:
            result = demo_resource(app, app.catalog_sha256, live, root).request(
                a, d, policy, reuse=os.getenv("PB_DEMO_CACHE") == "yes"
            )
        except (
            OSError,
            ValueError,
            KeyError,
            RuntimeError,
            requests.RequestException,
            TypeError,
            IndexError,
        ):
            st.warning(
                "Experimental route unavailable. Showing the local popularity baseline."
            )
            result = None
            try:
                event("failure", model=policy, ms=1000 * (perf_counter() - start))
            except OSError:
                pass
        if result is None:
            fallback = app.recommend(a, d, "popularity", 100, 0.0)
            for row in fallback["bridges"]:
                st.write(" → ".join(app.labels[x] for x in row["tracks"]))
            record(
                "popularity", 1000 * (perf_counter() - start), len(fallback["bridges"])
            )
            return
        st.session_state["sprint_result"] = (signature, result)
        record(policy, result["total_ms"], len(result["slate"]))
    saved = st.session_state.get("sprint_result")
    if not saved or saved[0] != signature:
        return
    result = saved[1]
    if result.get("cache_hit"):
        st.caption(
            "Reused the same endpoint search for up to 30 seconds. Graph and ranking ran again."
        )
    st.write(
        f"Retrieval {result['retrieval_ms']:.1f} ms · Scoring {result['scoring_ms']:.1f} ms · Policy and explanations {result['display_ms']:.1f} ms"
    )
    if policy == "switch":
        st.caption(
            f"Positions using metadata and rank fallback · {result['switch_fallbacks']} of 2"
        )
    if result["backfills"]:
        st.caption(
            f"Relaxed the cap for {result['backfills']} alternatives to keep five bridges."
        )
    for j, row in enumerate(result["slate"], 1):
        with st.container(border=True):
            st.write(f"**{j}**", " → ".join(app.labels[i] for i in row["path"]))
            st.caption(
                "NEXT_TRACK counts from the local training snapshot · "
                + " / ".join(map(str, row["counts"]))
                + ". A zero means no observed transition."
            )
            with st.expander("Ranking evidence"):
                for slot, ev in enumerate(row["evidence"], 1):
                    st.write(
                        f"Position {slot} · fused rank {ev['rank']} · score {ev['score']:.4f}"
                    )
                    st.caption(
                        " · ".join(f"{k} rank {v}" for k, v in ev["routes"].items())
                    )
                    if ev["parts"] is not None:
                        channels = ["MLP", "Curators", "Tags", "Cornac", "RRF"]
                        st.bar_chart(
                            pd.DataFrame(
                                [ev["parts"]], columns=channels, index=["Blend"]
                            ),
                            stack=True,
                            horizontal=True,
                            height=150,
                            alt="The five weighted contributions sum to the pre-diversity ranking score.",
                        )
                        st.caption(
                            " · ".join(
                                f"{k} {x:.4f}" for k, x in zip(channels, ev["parts"])
                            )
                        )
    reaction()
