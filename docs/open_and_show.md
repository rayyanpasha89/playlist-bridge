# Playlist Bridge · Open, point, say

**Rayyan Pasha · Professor review · 3 minutes**

For the latest [Day 14 walkthrough](professor_walkthrough.md#start-here-for-day-14), start on [8505](http://127.0.0.1:8505/). This shorter version ends on the original model. Keep this page on your own screen. Share only the window you are explaining.

## 1 · [GitHub repository](https://github.com/rayyanpasha89/playlist-bridge)

Point to `data_pipeline`, `retrieval`, `reranking` and `app`.

“I give the app a first song and a last song. It suggests two songs to play in between. Let me show how it picks them.”

## 2 · [How I prepared the playlists](https://github.com/rayyanpasha89/playlist-bridge/blob/main/data_pipeline/aotm.py#L93-L114)

Point to `if split != "train"` and then `for segment in segments`.

“I sorted 101,343 playlists by date. The system learned from the earliest 70,940. If I couldn’t identify a song, I kept the gap. Otherwise I’d teach the model that two songs were neighbours when they weren’t.”

## 3 · [OpenSearch code](https://github.com/rayyanpasha89/playlist-bridge/blob/main/deployment/day11/search.py#L44-L75) → [saved index settings](http://127.0.0.1:8502/?section=OpenSearch)

Point to `pb_bm25`, `knn_vector` and `hnsw`. Show the [warm row on GitHub](https://github.com/rayyanpasha89/playlist-bridge/blob/main/experiments/results/sprint6_v1/REPORT.md#exp-77--live-opensearch).

“I indexed 85,051 songs. BM25 matches words like artist names and titles. Vector search uses what the model learned about which songs fit together. Both searches use the same index.”

**Live option during lab hours.** Privately start the approved classroom helper using the [setup instructions](professor_walkthrough.md#before-sharing--allow-five-minutes). Open [live search](http://127.0.0.1:8504/?section=OpenSearch) → **Run read-only search** once → **Actual index settings and mapping**. Show the time, count and two lists of songs. If unavailable, keep the saved view.

## 4 · [Graph code](https://github.com/rayyanpasha89/playlist-bridge/blob/main/data_pipeline/graph_export.py#L67-L82) → [AWS Neptune in Mumbai](https://ap-south-1.console.aws.amazon.com/neptune/home?region=ap-south-1#notebooks:)

Point to `NEXT_TRACK`. Pause sharing for sign-in and notebook navigation. Use the approved weekday window, 9 AM to 7 PM IST through December 18, 2026.

1. **Notebooks** → assigned Sprint 6 Workbench → if **Ready**, **Actions → Open JupyterLab**. Go straight to your assigned capstone folder. Use the existing Graph output or choose **+ → Console → Python 3**.
2. Turn on **Show private Workbench queries** in [the private helper](http://127.0.0.1:8504/?section=Neptune). Copy **Bounded graph path**, including `%%gremlin`, then switch it off. Paste into the console. Press **Shift + Enter** once. Choose **Graph** if offered.
3. Show the result only. Point to one arrow and read its label. Never use **Run All** or a loader cell.

“This dot is a song. NEXT_TRACK points to a song that came next in a playlist. PERFORMED_BY links it to an artist. HAS_TAG gives us a description.”

**If AWS is unavailable**, choose [Neptune in the saved review](http://127.0.0.1:8502/?section=Neptune). Say “This diagram shows the types of links. We previously verified 175,722 points and 2,868,316 links in our graph.” [AWS verification record](https://github.com/rayyanpasha89/playlist-bridge/blob/main/experiments/results/sprint6_v1/REPORT.md#exp-78--private-graph)

## 5 · [Stage 1 results](https://github.com/rayyanpasha89/playlist-bridge/blob/main/experiments/results/sprint6_v1/REPORT.md#exp-79-and-exp-80--retrieval-and-controls)

Point to **Hits @100** for `ann` and `A+ann+graph`. [Larger table](http://127.0.0.1:8502/?section=Stage%201)

“I hid two songs in each of 450 validation playlists. Out of 900 missing songs, the combined search found 107 in the first 100 guesses for the right spot. That’s 11.89% recall. Vector search alone found 112. Combining the lists pushed some good guesses out.”

## 6 · [Stage 2 code](https://github.com/rayyanpasha89/playlist-bridge/blob/main/reranking/sprint.py#L80-L94) → [ranking results](https://github.com/rayyanpasha89/playlist-bridge/blob/main/experiments/results/sprint6_v1/REPORT.md#exp-81-and-exp-82--ranking-and-display-policy)

Point to `blend` in the code. Compare **Raw RRF** in the paragraph above the table with the **blend** row. The **stage1** row already includes an extra pairing step.

“I kept the same songs and changed their order. That moved the number of correct top-ten guesses from 31 to 41. NDCG gives more credit for getting the answer near the top. It went from 0.0209 to 0.0246. We need more evidence to know whether that gain will hold.”

## 7 · [Recommendation app](http://127.0.0.1:8501)

**Reference** → search **Radiohead** and **Coldplay** → first song in each list → **Generate bridges** → **Why these candidates?** Point to the two middle tracks in **Bridge 1**.

“This is the local reference model. Each row is one way to connect the songs. The hard part is getting both middle songs right, in order. I’d also like to test which alternatives people actually prefer.”
