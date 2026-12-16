# Professor walkthrough · December 16 · eight minutes

**Open first** [Review on this Mac](http://127.0.0.1:8502) · [GitHub](https://github.com/rayyanpasha89/playlist-bridge) · [Neptune notebooks in Mumbai](https://ap-south-1.console.aws.amazon.com/neptune/home?region=ap-south-1#notebooks:) · [Recommendation app](http://127.0.0.1:8501) · [Four-page handout](../output/pdf/Playlist-Bridge-Interim-Review.pdf)

**Before sharing.** Check the AWS session privately. Show a single tab or window. Keep the terminal, inbox, account menu, service endpoints, private manifests and environment files off screen. Leave the existing index and graph in place. Keep the PDF available if the classroom network drops. The GitHub baseline includes the original cascade and AWS evidence through d686916. The quality follow-up and this walkthrough are local.

## 0:00 to 0:45 · Introduce the problem

> Give me the first and last songs of a four-song sequence. I suggest five ways to fill the two missing positions. I evaluate by hiding the actual middle songs of historical playlists. That gives me a reproducible target, even though another bridge might sound just as good.

On GitHub, start with the README and open [SCHEMA.md](https://github.com/rayyanpasha89/playlist-bridge/blob/main/SCHEMA.md). Explain the directory structure by following a request.

| Where to point | What it does |
|---|---|
| [data_pipeline](https://github.com/rayyanpasha89/playlist-bridge/tree/main/data_pipeline) | Read playlists, resolve identities, preserve gaps, export the training graph |
| [retrieval](https://github.com/rayyanpasha89/playlist-bridge/tree/main/retrieval) and [models](https://github.com/rayyanpasha89/playlist-bridge/tree/main/models) | Exact neural and sparse retrieval, Cornac controls and stacking |
| [deployment/day11](https://github.com/rayyanpasha89/playlist-bridge/tree/main/deployment/day11) and [notebooks](https://github.com/rayyanpasha89/playlist-bridge/tree/main/notebooks) | Mapping, streaming bulk ingestion and private Workbench verification |
| [deployment/sprint](https://github.com/rayyanpasha89/playlist-bridge/tree/main/deployment/sprint) and [reranking](https://github.com/rayyanpasha89/playlist-bridge/tree/main/reranking) | Scoped search, candidate comparisons and diversity policy |
| [evaluation](https://github.com/rayyanpasha89/playlist-bridge/tree/main/evaluation), [results](https://github.com/rayyanpasha89/playlist-bridge/tree/main/experiments/results/sprint6_v1), [tests](https://github.com/rayyanpasha89/playlist-bridge/tree/main/tests) | Metric definitions, aggregate evidence and regression checks |
| [app](https://github.com/rayyanpasha89/playlist-bridge/tree/main/app) and [mlops](https://github.com/rayyanpasha89/playlist-bridge/tree/main/mlops) | Streamlit demo, verified bundle and version checks |

## 0:45 to 1:45 · Data preparation

Choose **Data preparation** on the review page. Point to the strict split timestamps and the training-only feature fits.

> I sorted 101,343 playlists by time. Training has 70,940. Validation and test have 15,201 and 15,202. Only 622,152 of 1,393,651 raw training positions resolved to songs. If X is unknown in A, X, D, I never record A followed by D. After deduplication I retained 80,161 distinct four-song windows. I kept 85,051 warm songs separate from 913,402 metadata-only songs.

If asked, popularity counts distinct training playlists per track. Artist tags and metadata can reflect later information. No validation interactions entered SVD, graph weights, tag fitting or popularity.

## 1:45 to 3:00 · OpenSearch

Choose **OpenSearch**. Use the preset artist names and click **Run read-only search**. Wait for the timestamp. Expand **Actual index settings and mapping**. Show the real index name, 85,051 documents, BM25 parameters, title analyzer, vector dimension and FAISS HNSW settings. Scroll to both result lists.

> This is one physical warm index. Four query profiles vary artist, title, release, tags and boosts. This example uses artist and title. The first result of each artist search supplies my endpoints. The encoder then generates the first missing position's query and excludes both endpoints. Inner product preserves the score for 260 shorter vectors. ANN reproduced 99.90% of exact top-100 neighbours. That measures approximation, not ground-truth recovery.

Do not compare raw BM25 and vector score magnitudes. Client time includes transport. The classroom client missed the 20 ms target. If access fails, show [the published evidence](https://github.com/rayyanpasha89/playlist-bridge/blob/main/experiments/results/sprint6_v1/REPORT.md) and explicitly call it a saved run.

## 3:00 to 4:15 · Neptune

Choose **Neptune**. The counts and anonymized example are saved evidence. For a live graph, open the Mumbai **Neptune → Notebooks** page, select the assigned existing classroom notebook, then **Open JupyterLab**. Use only the assigned folder and a clean graph-notebook cell with Gremlin magic enabled. From the review page copy the complete **Bounded graph path** cell including the first line. Press **Shift+Enter** once. Select **Graph** if available. If the renderer returns only a table, the returned path still establishes connectivity. **Directed neighbours** returns IDs for a bounded path. The two label groupings are optional and can be slow on a shared service.

> I loaded nine CSVs with 175,722 vertices and 2,868,316 edges. The curator selects a track. The track points to an artist and tags. NEXT_TRACK and SKIP_TRACK preserve order. Every live query filters my assigned project scope. All 900 weighted neighbour lists matched the local graph.

Never run all notebook cells. Avoid staging, loader submission, unscoped queries and deletion. If the kernel does not recognize the magic or Workbench is unavailable, use the saved graph and PDF page 2. The live path cell is a prepared illustration. The earlier parity check used the verified Workbench client separately.

## 4:15 to 5:15 · Stage 1

Choose **Stage 1**. Read the Hits and Recall columns. The denominator is 450 validation playlists times two positions, including 64 unknown targets.

> Artist/title BM25 found 64 targets, HNSW 112, and directed graph retrieval 41. I fused by adding one over 60 plus the rank. Fusion found 107 of 900, or 11.89%. It displaced useful candidates and missed five more than HNSW alone. The local warm-v1 reference found 158. These are different retrieval policies.

## 5:15 to 6:30 · Stage 2

Choose **Stage 2**. The same 900 lists of 100 items produced 90,000 ordered entries, verified by hash.

> Only 107 targets reached the ranker. Raw fusion had 31 hits at ten. Decoding ordered pairs changed that to 29. The normalized blend recovered 41, for Precision@10 of 41 divided by 9,000. NDCG@10 rose from .020915 to .024646. The point estimate improved, but its uncertainty interval includes zero. The logistic model had 40 hits with a positive paired precision gain.

If asked, say **N-D-C-G**, normalized discounted cumulative gain. With one relevant song per slot, a hit at rank one scores 1, a hit at rank three scores 0.5 and a miss scores zero. Average across all positions. Stage 3 MMR raised within-slate artist diversity from .464 to .640 but exposure remained concentrated.

## 6:30 to 7:30 · Follow-up

Choose **New experiments**, then **Quality experiment** in the separate recommendation app. Pick two tracks, click **Find bridges** and expand evidence. Skip the app if the professor wants to focus on AWS.

> I also investigated improving retrieval itself. On two additional disjoint validation samples, the new model improved Recall@100 by 4.85 and 3.45 percentage points. Exact recovery remains weak, with two complete pairs per thousand in the top five on each sample. The later protected score of 9.95% belongs only to warm-v1.

## 7:30 to 8:00 · Ask for feedback

1. Should the final defense emphasize the matched ranking comparison or the separate improvement to retrieval?
2. Is the private Workbench proof plus search integration sufficient, or is a combined application host expected? If expected, which existing host and authorized connection should I use?
3. How much weight should I give exact historical recovery relative to a future blinded listening study?

## Recovery and evidence

The local review starts with `scripts/interim_review.sh offline`. Live mode requires the existing private scope configuration and confirmed graph prefix in the environment, then `scripts/interim_review.sh live`. Do not start duplicate processes on occupied ports. The live button checks the named warm index, sends two artist/title lookups and one vector lookup, and displays only selected fields. The graph tab never submits a query. No model training, loading into AWS, provisioning or publishing occurs. Use the [research report](../experiments/results/quality_v1/REPORT.md) for full uncertainty and denominators.

## If asked why the scores are low

On the first additional validation sample, both songs were in the catalog for 707 of 1,000 playlists. The wider union contained both in the correct slots for 132. Only 72 kept both at K100. Just two had the exact historical pair in the displayed five. The position hit rate at ten was 105/2,000 or 5.25%. Precision@10 uses 20,000 available places, giving 0.525%. Describe these as weak absolute results despite the comparative gain. [Full audit](../experiments/results/quality_v1/REPORT.md)

If the professor asks whether searching more songs would fix it, use the [internal training check](../experiments/results/quality_v1/REPORT.md). “With the same scorer, expanding the search made 14 extra pairs possible. None of those pairs survived the cut to 100. We need to keep the right songs through ranking. I would separately test whether listeners like the alternatives.” Keep this result separate from the validation and protected scores.
