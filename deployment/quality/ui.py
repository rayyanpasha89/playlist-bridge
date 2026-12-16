"""Optional validation challenger in the local demonstration."""

import os
import pickle
import subprocess

import streamlit as st

from deployment.sprint.ui import reaction, record


@st.cache_resource(
    max_entries=1,
    show_spinner="Checking model and building the training playlist index…",
)
def challenger(_app, catalog, device, bundled):
    from deployment.quality.demo import Challenger

    return Challenger(_app, bundled=bundled)


def quality(app, a, d):
    st.subheader("Experimental bridge ranker")
    st.caption(
        "Local MLP and gradient boosting · 100 candidates per slot · artist MMR 0.25"
    )
    reserve = st.toggle(
        "Use the fifth bridge for discovery when possible",
        key="quality_tail",
        help="If all five bridges use popular songs, look through the first 100 pairs for a track outside the 10,000 most popular training tracks.",
    )
    signature = (a, d, reserve)
    if st.button(
        "Find bridges",
        key="quality_generate",
        type="primary",
        disabled=a is None or d is None or a == d,
    ):
        try:
            result = challenger(
                app,
                app.catalog_sha256,
                app.device,
                os.getenv("PB_BUNDLE_ONLY") == "yes",
            ).recommend(a, d, reserve)
        except (
            OSError,
            ValueError,
            RuntimeError,
            ImportError,
            EOFError,
            pickle.UnpicklingError,
            subprocess.CalledProcessError,
        ):
            st.session_state.pop("quality_result", None)
            st.warning(
                "The experimental model could not be verified or used. Select Reference to continue."
            )
            return
        record("exp85" if reserve else "exp84", result["ms"], len(result["bridges"]))
        st.session_state["quality_result"] = (signature, result)
    saved = st.session_state.get("quality_result")
    if not saved or saved[0] != signature:
        return
    result = saved[1]
    left, right = result["sizes"]
    st.caption(
        f"Started with {left:,} and {right:,} unique candidates · {result['ms']:.1f} ms local compute after loading"
    )
    pos = result["position"]
    if pos is not None:
        if pos > 0:
            st.info(
                f"Bridge five moved up from position {pos}. The first four stayed in order."
            )
        elif pos == 0:
            st.info("The first five already include a less popular track.")
        else:
            st.info(
                "No eligible track appeared in the first 100 pairs. The original order is unchanged."
            )
    for i, row in enumerate(result["bridges"], 1):
        with st.container(border=True):
            st.write(f"**{i}**", " → ".join(app.labels[t] for t in row["path"]))
            st.caption(
                "Observed training transitions in path order · "
                + " / ".join(map(str, row["counts"]))
            )
            with st.expander(f"Evidence for bridge {i}"):
                for j, fact in enumerate(row["facts"]):
                    side = "opening" if j == 0 else "destination"
                    extra = " · outside the top 10,000" if fact["tail"] else ""
                    st.text(
                        f"{app.labels[row['path'][j + 1]]} · slot rank {fact['rank']}{extra}"
                    )
                    st.write(
                        f"Appeared with the {side} track in {fact['common']} training playlists."
                    )
                    st.caption("Retrieved by " + ", ".join(fact["channels"]))
    st.caption(
        "Counts describe historical playlists. Zero means unobserved. Retrieval sources do not measure causal influence or confidence."
    )
    reaction()
