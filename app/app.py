"""Playlist Bridge: local research application, using the measured P1 policy."""

import os
import subprocess

import pandas as pd
import streamlit as st

from deployment.sprint.ui import cold, reaction, record, sprint
from retrieval.application import POLICIES, load_application

st.set_page_config(page_title="Playlist Bridge", page_icon="🎵", layout="wide")
st.title("Playlist Bridge")
if os.getenv("PB_STUDY"):
    from deployment.study.ui import show

    show(os.environ["PB_STUDY"])
    st.stop()

st.caption("Two endpoints. Two missing tracks. Multiple possible musical journeys.")


@st.cache_resource(max_entries=2)
def load(bundle_only):
    if bundle_only:
        from deployment.sprint.host import application

        return application()
    return load_application()


def reset_session():
    # This tab owns its widget values and slates. Shared models and logs stay intact.
    st.session_state.clear()


st.sidebar.button(
    "Clear my session history",
    key="clear_session",
    on_click=reset_session,
    help="Clear this tab’s song inputs, suggestions and options. Saved local timing and feedback events remain on this device.",
)
popular_only = st.sidebar.toggle(
    "Non-personalized · popularity only",
    key="popularity_only",
    help="Use training playlist counts. Exclude the two chosen endpoints and bypass learned scores and remote search.",
)


bundle_only = os.getenv("PB_BUNDLE_ONLY") == "yes"
try:
    with st.spinner("Verifying catalog and loading local models"):
        app = load(bundle_only)
except (
    OSError,
    ValueError,
    RuntimeError,
    KeyError,
    subprocess.CalledProcessError,
) as exc:
    if not bundle_only and isinstance(exc, ValueError):
        st.error(f"Local application could not load: {exc}")
    else:
        st.error(
            "Could not verify the local model and catalog. Check the release files and environment."
        )
    st.stop()

st.caption(
    "Local timing logs contain no search terms or song IDs. No personal listening history is used."
)
mode = (
    "Popularity"
    if popular_only
    else st.sidebar.selectbox(
        "Demo mode",
        ["Reference", "Sprint cascade", "Cold start"]
        + (
            []
            if bundle_only and os.getenv("PB_QUALITY_BUNDLE") != "yes"
            else ["Quality experiment"]
        ),
        key="demo_mode",
    )
)
if st.session_state.get("last_mode") != mode:
    for k in (
        "impression",
        "bridge_result",
        "sprint_result",
        "rescue_result",
        "cold_bridge_result",
        "quality_result",
    ):
        st.session_state.pop(k, None)
    st.session_state["last_mode"] = mode
if mode == "Cold start":
    cold(app)
    st.stop()
if mode == "Popularity":
    policy, budget, diversity, compare = "popularity", 100, 0.0, False
    st.info(
        "Ranking by training playlist counts only. Both endpoints are excluded. "
        "Transition counts are shown for context."
    )
elif mode == "Reference":
    with st.sidebar:
        st.header("Research controls")
        choices = (
            list(POLICIES)
            if app.service.snapshot is not None
            else [p for p in POLICIES if p != "mlp_aa_tags"]
        )
        policy = st.selectbox(
            "Recommendation model",
            choices,
            format_func=POLICIES.__getitem__,
            key="recommendation_policy",
        )
        budget = st.radio(
            "Candidates per slot", [100, 500], horizontal=True, key="candidate_budget"
        )
        diversity = st.select_slider(
            "Artist diversity penalty",
            options=[0.0, 0.25, 0.5],
            value=0.25,
            disabled=policy != "mlp_aa_tags",
            key="diversity_penalty",
        )
        if policy != "mlp_aa_tags":
            diversity = 0.0
        compare = st.checkbox(
            "Compare with opening-track baseline", value=False, key="compare_opener"
        )
        st.caption(app.snapshot_status)
        st.caption(f"Local device: {app.device} · {app.service.n:,} known tracks")
        with st.expander("Version and limitations"):
            st.code(app.catalog_sha256)
            if app.snapshot_sha256:
                st.code(app.snapshot_sha256)
            st.write(
                "Warm catalog only. Retrospective tags. Independent pair ranking, not validated listening quality. Local inference with optional device-only feedback."
            )


def choose(label, key):
    q = st.text_input(label, key=key + "_query", placeholder="Search song or artist")
    matches = app.search(q)
    if not matches:
        if len(q.strip()) >= 2:
            st.caption("No matching training-catalog tracks.")
        return None
    return st.selectbox(
        "Select track",
        matches,
        format_func=lambda i: f"{app.labels[i]} · #{i + 1}",
        key=key + "_select",
    )


left, right = st.columns(2)
with left:
    a = choose("Opening track", "a")
with right:
    d = choose("Destination track", "d")
if mode == "Quality experiment":
    from deployment.quality.ui import quality

    quality(app, a, d)
    st.stop()
if mode == "Sprint cascade":
    sprint(app, a, d)
    st.stop()
signature = (a, d, policy, budget, diversity, compare)
if st.button(
    "Generate bridges",
    type="primary",
    disabled=a is None or d is None or a == d,
    key="generate_bridges",
):
    try:
        result = app.recommend(a, d, policy, budget, diversity)
        baseline = app.recommend(a, d, "opener", budget, 0.0) if compare else None
        record(policy, result["timing"]["total_ms"], len(result["bridges"]))
        st.session_state["bridge_result"] = (signature, result, baseline)
    except (ValueError, RuntimeError) as exc:
        st.session_state.pop("bridge_result", None)
        st.error(str(exc))
if a is not None and d is not None and a == d:
    st.warning("Choose two distinct tracks.")
saved = st.session_state.get("bridge_result")
if saved and saved[0] == signature:
    _, result, baseline = saved
    st.divider()
    cols = st.columns(4)
    cols[0].metric("Local request", f"{result['timing']['total_ms']:.1f} ms")
    cols[1].metric("Candidate pools", " / ".join(map(str, result["candidate_counts"])))
    cols[2].metric("Artist-set diversity", f"{result['artist_ild5']:.3f}")
    cols[3].metric("Distinct middle tracks", result["distinct_middle_tracks"])
    st.caption(
        "Request timing includes retrieval, ranking and explanation construction; excludes initial load, browser and network. Diversity is not accuracy."
    )
    if not result["bridges"]:
        st.warning("Insufficient candidate evidence for a valid bridge.")
    for i, bridge in enumerate(result["bridges"], 1):
        with st.container(border=True):
            st.subheader(f"Bridge {i}")
            cols = st.columns(4)
            for j, (col, track) in enumerate(zip(cols, bridge["tracks"])):
                col.caption(("Opening", "Suggested 1", "Suggested 2", "Destination")[j])
                col.write(app.labels[track])
            st.caption(
                "Observed directed training transitions: "
                + " / ".join(map(str, bridge["observed_transition_counts"]))
                + " · Zero means unobserved, not incompatible."
            )
            with st.expander("Why these candidates?"):
                rows = []
                for ev in bridge["evidence"]:
                    for ch, rank in ev["channel_ranks"].items():
                        rows.append(
                            {
                                "Track": app.labels[ev["track"]],
                                "Candidate rank": ev["candidate_rank"],
                                "Evidence channel": ch,
                                "Channel rank": rank,
                                "RRF contribution": ev["rrf_contributions"].get(ch),
                            }
                        )
                st.dataframe(
                    pd.DataFrame(rows),
                    hide_index=True,
                    alt="Retrieval ranks and reciprocal rank contributions for both suggested songs.",
                )
                st.caption(
                    "Channel ranks and reciprocal-rank contributions are actual retrieval evidence, not causal or calibrated confidence."
                )
    with st.expander("Latency breakdown"):
        st.bar_chart(
            pd.DataFrame(
                {
                    "milliseconds": {
                        k: v for k, v in result["timing"].items() if k != "total_ms"
                    }
                }
            ),
            alt="Time spent on retrieval, ranking and explanations.",
        )
    reaction()
    if baseline is not None:
        st.subheader("Opening-only comparison")
        st.caption(
            "Different recommendations are not proof of better listening quality."
        )
        for i, r in enumerate(baseline["bridges"], 1):
            st.write(f"{i}. " + " → ".join(app.labels[x] for x in r["tracks"]))
elif saved:
    st.session_state.pop("bridge_result", None)
    st.caption("Settings changed. Generate bridges again to update results.")
st.divider()
st.caption(
    "Research prototype by Rayyan Pasha · evidence and limitations in the repository."
)
