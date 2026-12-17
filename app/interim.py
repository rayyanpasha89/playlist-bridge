"""Professor walkthrough with isolated, on-demand read access and aggregate fallback."""

import json
import os
import subprocess
from zipfile import BadZipFile

import pandas as pd
import requests
import streamlit as st

from deployment.day11.audit import frozen_service
from deployment.day11.search import Search
from deployment.sprint.interim import RESULTS, graph_demo, probe
from deployment.sprint.review_proof import classroom_open, graph_schema, search_proof

st.set_page_config(
    page_title="Playlist Bridge | Professor walkthrough", layout="centered"
)
st.title("Playlist Bridge")
st.caption("Rayyan Pasha  /  Sprint 6  /  Professor walkthrough")
repo = "https://github.com/rayyanpasha89/playlist-bridge"
st.sidebar.header("Walkthrough")
view = st.sidebar.radio(
    "Review section",
    [
        "Data preparation",
        "OpenSearch",
        "Neptune",
        "Stage 1",
        "Stage 2",
        "New experiments",
    ],
    key="section",
    bind="query-params",
)
st.sidebar.link_button("GitHub repository", repo)
st.sidebar.link_button(
    "Published results", repo + "/tree/main/experiments/results/sprint6_v1"
)
st.sidebar.link_button("Recommendation demo", "http://127.0.0.1:8501")
st.sidebar.caption(
    "Only the OpenSearch button sends requests to AWS. Graph queries run separately in the private Workbench."
)
live = os.getenv("PB_REVIEW_LIVE") == "yes" and classroom_open()
st.sidebar.caption(
    "Classroom reads available on request"
    if live
    else "Saved classroom results · no AWS requests"
)


@st.cache_resource(max_entries=1, show_spinner="Verifying the frozen encoder…")
def encoder():
    return frozen_service("mps")


def table(rows, alt):
    st.dataframe(pd.DataFrame(rows), hide_index=True, alt=alt, width="stretch")


def search_view():
    st.subheader("Amazon OpenSearch")
    st.write(
        "One warm index serves both artist/title BM25 and 128-dimensional HNSW. The first hit for each artist supplies the endpoints for the first missing song."
    )
    st.caption("Saved ingestion check · 85,051 documents · 85,051 vectors · 2.19.0")
    if not live:
        st.info("Saved classroom run. No live query was sent.")
        try:
            fields, timing = search_proof()
        except (OSError, KeyError, TypeError, ValueError):
            st.warning(
                "Mapping could not be verified. Use the published service report."
            )
            return
        st.write(
            "Artist and title use **BM25** with k1 = 1.2 and b = 0.75. "
            "The vector field uses **FAISS HNSW** with inner product. "
            "Both fields belong to the same song document."
        )
        st.caption(
            f"Saved warm client p95 · BM25 {timing['A']:.2f} ms · "
            f"vector {timing['vector']:.2f} ms · ten follow-ups each. "
            "Both missed the 20 ms target."
        )
        st.markdown("**Index mapping verified against the saved ingestion digest**")
        st.json(fields, expanded=True)
        st.link_button(
            "Show the mapping code",
            repo + "/blob/main/deployment/day11/search.py#L44-L75",
        )
        return
    with st.form("probe"):
        left = st.text_input(
            "Opening artist or title", "Radiohead", max_chars=100, key="opening"
        )
        right = st.text_input(
            "Destination artist or title", "Coldplay", max_chars=100, key="destination"
        )
        submit = st.form_submit_button(
            "Run read-only search", key="read_search", type="primary"
        )
    if submit:
        st.session_state.pop("readback", None)
        try:
            with st.spinner("Checking the index and running both searches…"):
                st.session_state["readback"] = probe(
                    Search("warm", cloud=True), encoder(), left, right
                )
        except (
            ValueError,
            OSError,
            KeyError,
            RuntimeError,
            TypeError,
            requests.RequestException,
            subprocess.CalledProcessError,
        ):
            st.warning(
                "Live check unavailable. Check the classroom session and choose two different artists. The saved results remain available under Stage 1."
            )
    r = st.session_state.get("readback")
    if not r:
        return
    st.success(
        f"Verified at {r['time']} · {r['count']:,} documents · OpenSearch {r['version']}"
    )
    st.caption("Verified the assigned warm index. The private index name is hidden.")
    with st.expander("Actual index settings and mapping"):
        st.json(r["mapping"], expanded=True)
        st.json(r["query"])
    st.text("Opening and destination · " + " → ".join(r["endpoints"]))
    for key, title in (
        ("lexical", "BM25 matches for the opening"),
        ("neural", "HNSW suggestions for the first gap"),
    ):
        st.markdown(f"**{title}**")
        times = r[key + "_ms"]
        st.caption(
            f"Client {times['client']} ms · server {times['server']} ms · one request"
        )
        table(r[key], title + " ranked by the live index")
    st.caption(
        "Scores use different scales. Sample response times exclude local model loading. Use the evaluation tables for quality."
    )


if view == "Data preparation":
    st.subheader("What fits between two songs?")
    st.write(
        "Opening → missing song B → missing song C → destination. I return five ordered alternatives. Each playlist supplies one observed answer."
    )
    st.metric("Timestamped playlists", "101,343")
    table(
        [
            {"Split": k, "Playlists": f"{v:,}", "First": x, "Last": y}
            for k, v, x, y in [
                ("Training", 70940, "1998-01-20 00:00", "2004-12-13 13:51"),
                ("Validation", 15201, "2004-12-13 14:34", "2006-08-09 00:25"),
                ("Test", 15202, "2006-08-09 01:30", "2011-06-17 14:38"),
            ]
        ],
        "Strict chronological separation between the three playlist sets",
    )
    st.write(
        "Of 1,393,651 training positions, 622,152 had song IDs. Unknown positions break the sequence. Removing 1,169 repeat windows left 80,161 distinct four-song windows."
    )
    st.write(
        "85,051 warm songs · 84,758 strict metadata joins · 67,606 positive tag rows. The separate 913,402 metadata-only songs stay outside training."
    )
    st.write(
        "Training only supplies popularity, curator and playlist counts, directed graph edges, SVD inputs and the tag vocabulary. External metadata is retrospective."
    )
    st.link_button(
        "Open the published audit", repo + "/blob/main/docs/day11_data_report.md"
    )
elif view == "OpenSearch":
    search_view()
elif view == "Neptune":
    st.subheader("Amazon Neptune")
    g = json.loads((RESULTS / "evidence.json").read_text())["neptune"]
    v = g["warm"]["verify"]
    st.caption(
        "Saved Workbench verification · "
        + v["loader"]["status"]
        + " · training graph only"
    )
    cols = st.columns(2)
    for col, key in zip(cols, ("vertices", "edges"), strict=True):
        col.metric(key.title(), f"{sum(v[key].values()):,}")
        col.dataframe(
            pd.DataFrame([{"Label": k, "Count": f"{n:,}"} for k, n in v[key].items()]),
            hide_index=True,
            alt=f"Verified scoped {key} by label",
        )
    st.write(
        "Three paths verified · 900/900 ordered, weighted neighbour lists matched the local snapshot. A transition describes playlist order, not a listening event."
    )
    if not live:
        st.graphviz_chart(
            graph_schema(v["edges"]),
            width="stretch",
            alt="A curator selects a track. Tracks link to artists, tags and later tracks. Edge labels give counts across the saved training graph.",
        )
        st.caption(
            "Schema with saved edge totals. The loops link two tracks of the same type. A live path requires the classroom Workbench."
        )
    st.link_button(
        "Open Neptune notebooks in Mumbai",
        "https://ap-south-1.console.aws.amazon.com/neptune/home?region=ap-south-1#notebooks:",
    )
    if live:
        try:
            cells, weights = graph_demo()
        except (ValueError, RuntimeError, KeyError, OSError, BadZipFile):
            st.warning(
                "Graph scope could not be confirmed. Use the saved verification only."
            )
        else:
            st.markdown("**Saved example · three outgoing training transitions**")
            edges = [
                f'Anchor -> Song{i} [label="NEXT_TRACK   × {w}"];'
                for i, w in enumerate(weights, 1)
            ]
            st.graphviz_chart(
                'digraph { rankdir=LR; bgcolor="transparent"; node [shape=box, style="filled,rounded", fillcolor="#DBF0EB", fontcolor="#123C42", color="#388077"]; edge [color="#408F84", fontcolor="#538B86"]; '
                + " ".join(edges)
                + "}",
                width="stretch",
                alt="A training track leads to three anonymized tracks with observed transition counts "
                + ", ".join(map(str, weights)),
            )
            st.caption(
                "Local fixture matched in Neptune. Weights count observed next-song transitions. The live path may return a different subset."
            )
            if st.toggle(
                "Show private Workbench queries only while sharing is paused",
                key="private_queries",
            ):
                st.caption(
                    "Copy the bounded path into the assigned graph console. Press Shift+Enter and choose Graph. Full label counts can be slow."
                )
                for title, cell in cells.items():
                    st.write(title)
                    st.code(cell, language="groovy", wrap_lines=True)
elif view == "Stage 1":
    st.subheader("Stage 1 · retrieve 100 candidates per gap")
    st.write(
        "450 validation playlists × 2 hidden songs = 900 positions. All 64 unknowns count as misses. Recall@100 is the fraction of positions recovered at rank 100 or better."
    )
    df = pd.read_csv(RESULTS / "retrieval.csv").set_index("route")
    names = {
        "cornac_mostpop": "MostPop",
        "A": "BM25 · artist and title",
        "B": "BM25 · add album",
        "C": "BM25 · add tags",
        "D": "BM25 · boosted fields",
        "ann": "HNSW",
        "graph": "Directed graph",
        "A+ann+graph": "Three-way RRF",
        "frozen_k100": "Warm-v1 · local reference",
    }
    table(
        [
            {
                "Retriever": label,
                "Hits": int(df.loc[k, "hits100"]),
                "Recall@100": f"{df.loc[k, 'recall100']:.2%}",
                "Raw NDCG@10": f"{df.loc[k, 'ndcg10']:.5f}",
            }
            for k, label in names.items()
        ],
        "Retrieval scores on the original 900 positions before pair decoding",
    )
    st.write(
        "The graph underfilled 723 positions. Fusion found 107 targets, five fewer than ANN alone. Its 107 hits set the ceiling for Stage 2."
    )
    st.caption(
        "Graph scores use the local replay verified against 900 Neptune lookups. The 99.90% ANN overlap at 100 measures agreement with exact vector search."
    )
elif view == "Stage 2":
    st.subheader("Stage 2 · reorder the same 90,000 entries")
    st.write(
        "One relevant song per position. Precision@10 divides hits by 9,000. NDCG@10 gives more credit to early hits. Candidate recall stays at 107/900."
    )
    df = pd.read_csv(RESULTS / "ranking.csv").set_index("policy")
    raw = pd.read_csv(RESULTS / "retrieval.csv").set_index("route").loc["A+ann+graph"]
    table(
        [
            {
                "Policy": label,
                "Hits@10": int(r["hits10"]),
                "P@10": f"{r['precision10']:.6f}",
                "NDCG@10": f"{r['ndcg10']:.6f}",
            }
            for label, r in [
                ("Raw fusion", raw),
                ("After pair decoding", df.loc["stage1"]),
                ("Cornac BPR", df.loc["cornac_bpr"]),
                ("Neural", df.loc["neural"]),
                ("Normalized blend", df.loc["blend"]),
                ("Logistic stack", df.loc["logistic"]),
                ("Blend + artist MMR", df.loc["mmr"]),
            ]
        ],
        "Same-pool ranking results including the raw retrieval control",
    )
    st.write(
        "The blend found ten more targets than raw fusion. The logistic P@10 gain was .001, with a 95% paired interval of .000111 to .002. Both NDCG gain intervals include zero."
    )
    st.caption(
        "Stage 3 · MMR raised artist diversity from .464 to .640 while Gini stayed .9872. No exact historical pair appeared among the first five on this panel."
    )
    audit = json.loads((RESULTS / "classroom_display.json").read_text())["all"]
    base, final = audit["stage1"], audit["mmr"]
    st.markdown("**How much reached the five displayed alternatives?**")
    st.write(
        f"The pair decoder showed at least one correct song in {base['by_5']} of 450 playlists. "
        f"After the blend and MMR it was {final['by_5']} of 450. "
        "Ten playlists gained a match and nine lost one. The interval includes zero."
    )
    st.caption(
        "Offline replay of the archived classroom inputs. The top ten count distinct songs per column from a longer ordering."
    )
    with st.expander("Trace one example from retrieval to display"):
        from deployment.sprint.show_trace import example

        try:
            st.code(example(1, "mmr"), language=None, wrap_lines=True)
        except (OSError, ValueError, TypeError, LookupError, RuntimeError):
            st.info(
                "The anonymized replay requires the private Mac. The table above uses saved aggregate results."
            )
else:
    st.subheader("A separate retrieval experiment")
    st.write(
        "A wider union adds playlist and artist evidence. A gradient booster learned from 5,285 later training playlists. It returns 100 candidates per gap."
    )
    st.caption(
        "Two disjoint samples of 1,000 validation playlists. These comparisons change retrieval. They do not replace the Day 13 experiment."
    )
    table(
        [
            {
                "Sample": n,
                "Method": label,
                "Recall@100": f"{r['recall']:.2%}",
                "P@10": f"{r['precision10']:.5f}",
                "NDCG@10": f"{r['ndcg10']:.5f}",
            }
            for n, items in enumerate(
                [
                    json.loads(
                        (RESULTS.parent / "quality_v1/evidence.json").read_text()
                    )["panels"]["residual"]["routes"],
                    json.loads(
                        (RESULTS.parent / "quality_v1/exposure.json").read_text()
                    ),
                ],
                1,
            )
            for label, k in [("Warm-v1", "reference"), ("Challenger", "boost")]
            for r in [items[k + "_mmr" if n == 1 else k]]
        ],
        "Boosted retrieval and warm-v1 compared on two additional validation samples",
    )
    st.write(
        "The challenger recovered two complete historical pairs in the first five per 1,000 playlists on each sample. A valid alternative may differ from the recorded order."
    )
    st.caption(
        "Warm-v1 remains frozen. Its earlier protected Recall@100 was 9.95%. The challenger has no protected score."
    )
