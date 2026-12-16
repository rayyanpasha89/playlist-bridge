"""Optional fallback demonstration. Typed descriptions never become catalog identities."""

import os
import sqlite3
from time import perf_counter

import streamlit as st

from data_pipeline.aotm import file_hash
from deployment.day11.audit import CATALOG
from deployment.day11.catalog import expanded
from deployment.sprint.cold_bridge import (
    ColdBridges,
    Endpoint,
    clean,
    from_document,
    metadata,
)
from mlops.bundle import require


@st.cache_resource(
    max_entries=1, show_spinner="Preparing the local text and tag index…"
)
def index(_app, digest):
    require(file_hash(CATALOG) == digest, "Catalog has changed")
    return ColdBridges(_app.service, dict(metadata()))


@st.cache_data(max_entries=1)
def examples():
    rows = []
    for r in expanded():
        if r.get("artist_name") and r.get("title") and r["tags"]:
            rows.append((r["song_id"], from_document(r)))
        if len(rows) == 2:
            return rows
    raise ValueError("No complete cold examples")


def inputs(app):
    mode = st.radio(
        "Which songs are new?",
        ["Opening", "Destination", "Both"],
        horizontal=True,
        key="cold_side",
    )
    regions = ["Opening", "Destination"]
    sample = []
    if os.getenv("PB_BUNDLE_ONLY") != "yes" and st.checkbox(
        "Use examples from the metadata-only catalog", key="cold_examples"
    ):
        try:
            sample = examples()
            require(
                len({s for s, _ in sample}) == 2
                and not set(app.service.c.songs).intersection(s for s, _ in sample),
                "Cold example overlap",
            )
        except (OSError, RuntimeError, ValueError, sqlite3.Error):
            sample = []
            st.warning("Examples unavailable. Enter the songs below.")
    endpoints = []
    with_left, with_right = st.columns(2)
    for j, (col, label) in enumerate(
        zip((with_left, with_right), regions, strict=True)
    ):
        with col:
            st.markdown(f"**{label}**")
            if mode not in ("Both", label):
                q = st.text_input(
                    f"Find a known {label.lower()} song",
                    key=f"warm_lookup_{j}",
                    placeholder="Artist or title",
                )
                matches = app.search(q)
                if matches:
                    pick = st.selectbox(
                        f"Choose the {label.lower()} song",
                        matches,
                        format_func=lambda i: app.labels[i],
                        key=f"warm_selection_{j}",
                    )
                    endpoints.append(Endpoint(warm=int(pick)))
                elif len(q.strip()) >= 2:
                    st.caption("No matches. Try a shorter search.")
            elif sample:
                item = sample[j][1]
                st.text(item.text)
                st.caption(
                    f"{len(item.tags)} descriptive tags before filtering. No training history."
                )
                endpoints.append(item)
            else:
                text = st.text_input(
                    f"New {label.lower()} song",
                    key=f"cold_name_{j}",
                    max_chars=250,
                    placeholder="Artist and title",
                )
                tags = st.text_input(
                    f"Optional {label.lower()} tags",
                    key=f"cold_tags_{j}",
                    max_chars=300,
                    placeholder="Separate tags with commas",
                )
                if text.strip():
                    endpoints.append(
                        Endpoint(
                            text=text.strip(),
                            tags=tuple(k.strip() for k in tags.split(",") if k.strip()),
                        )
                    )
    if len(endpoints) == 2:
        labels = [
            app.labels[p.warm] if p.warm is not None else p.text for p in endpoints
        ]
        if clean(labels[0]) == clean(labels[1]):
            st.warning("Choose different songs for the opening and destination.")
            return None
        return tuple(endpoints), labels
    return None


def show(app):
    st.write(
        "Connect new songs using artist and title text, tags and any known endpoint. Both middle tracks come from the training catalog."
    )
    st.caption(
        "Experimental fallback. Typed songs are descriptions only. Local computation assigns no collaborative vector to a new song."
    )
    selected = inputs(app)
    key = "cold_bridge_result"
    if not selected or (
        key in st.session_state and st.session_state[key][0] != selected
    ):
        st.session_state.pop(key, None)
    if (
        st.button(
            "Build five bridges",
            type="primary",
            disabled=not selected,
            key="cold_build",
        )
        and selected
    ):
        st.session_state.pop(key, None)
        endpoints, labels = selected
        try:
            engine = index(app, app.catalog_sha256)
            start = perf_counter()
            slate = engine.recommend(*endpoints)
            elapsed = (perf_counter() - start) * 1000
            st.session_state[key] = (selected, slate, elapsed)
        except (ValueError, RuntimeError, OSError, KeyError, IndexError):
            st.warning(
                "Check that the endpoints differ. If the index is unavailable, turn off bridge mode and use the popularity fallback."
            )
            return
    if key not in st.session_state:
        return
    (_, labels), slate, elapsed = st.session_state[key]
    st.caption(
        f"Local request {elapsed:.1f} ms after setup · 100 candidates per position · artist MMR 0.25"
    )
    if all(list(ev) == ["Popularity"] for row in slate for ev in row["evidence"]):
        st.info(
            "No matching evidence for the displayed songs. Showing the training popularity fallback."
        )
    st.caption(
        "Transition counts follow the path. A dash marks unavailable history. Zero means the training playlists contained no such transition."
    )
    for i, row in enumerate(slate, 1):
        with st.container(border=True):
            left, right = (app.labels[x] for x in row["middle"])
            st.text(f"{i}. {labels[0]} → {left} → {right} → {labels[1]}")
            st.caption(
                "Training transitions · "
                + " / ".join("—" if v is None else str(v) for v in row["counts"])
            )
            with st.expander(f"Why bridge {i}?"):
                for j, facts in enumerate(row["evidence"], 1):
                    st.write(
                        f"Position {j} · "
                        + " · ".join(f"{k} rank {v}" for k, v in facts.items())
                    )
                st.caption(
                    "Reciprocal rank fusion combines matching lists. Popularity fills any shortfall before pair ranking and diversity selection."
                )
