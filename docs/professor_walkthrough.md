# Playlist Bridge | Five-minute professor walkthrough

Rayyan Pasha · Sprint 6 · December 17–18, 2026

## Start here for Day 14

Keep the **private presenter PDF** on your own screen. On the presentation Mac it is `output/pdf/Playlist-Bridge-Click-and-Say-QA.local.pdf`. Share the app and the [projector copy](../output/pdf/Playlist-Bridge-Day14-Timing.pdf). Start speaking on page 3. Use pages 3–4 for the two live examples, 5–8 for GitHub and AWS, 10–13 for results and 15 for the close. Pause sharing before using page 9. Page 16 is the one-minute version.

**If interrupted**, click the blue answer on that page or **Question finder** at the bottom. Page 17 links to 114 questions. Read the first sentence, add the evidence if useful and choose **Back to demo**. These are prompts for rehearsal. No professor feedback or listener responses are implied.

| If the professor asks | Pages | Start here |
|---|---|---|
| Which model? Why the MLP? | 18, 22–23 | “A small neural network looks at both outside songs. I also check what songs came next in earlier playlists. In my separate reference experiment the smaller network worked well alongside creator choices and tags.” |
| How did you avoid leakage? | 19–21 | “I split whole playlists by date. I never join the two sides of an unknown song into a made-up transition.” |
| Why BM25, vectors and a graph? | 24–27 | “Words help find a named song. Learned vectors find similar patterns. Arrows show which songs followed one another.” |
| Did ranking help? | 28–30, 36 | “With the same candidates I went from 31 to 41 top-ten hits. The interval for the NDCG change still includes zero.” |
| Why are the scores low? What improved? | 31–32, 34 | “Only 24 of 450 classroom cases had both answers in the final candidate lists. My wider search helped on two other samples, but exact pairs remained rare.” |
| Is the demo deployed? Do people like it? | 33, 35 | “This app runs on my Mac. I tested the two AWS services separately. The listening study is ready for approval and has no participant results.” |

On the presentation Mac, [Start-Walkthrough.command](../scripts/Start-Walkthrough.command) checks the local project processes and starts missing offline components. Keep its terminal open and private. The optional classroom helper below is separate. If all services are already running, go straight to a fresh [Day 14 tab](http://127.0.0.1:8505/). Leave feedback off.

| Click or show | Say |
|---|---|
| Known songs → keep **Fake Plastic Trees Radiohead** and **The Scientist Coldplay** → **Build five bridges** | “I pick the start and end. The app gives me five ways to fill the two gaps.” |
| Bridge 1 → first reason → counts under the pair | “The model used patterns in earlier playlists. The numbers count each step. Zero means I never saw that step in training.” |
| **See the API response** below Bridge 5 | “The server sends the songs, scores, reasons and times together. The score helps sort songs. It is not a probability.” |
| **Cold start** → keep **ambient, piano** and **indie, rock** → **Build five bridges** | “A new listener can describe the music instead. I have no outside songs to check, so the two outside counts say unknown.” |
| **How fast was it?** → [timing handout](../output/pdf/Playlist-Bridge-Day14-Timing.pdf), pages 1 and 2 | “This click is one example. Over 30 repeats per mode my local browser P95 was 61.3 and 48.8 milliseconds. The older remote search run with a local graph missed my goal.” |
| [Repository](https://github.com/rayyanpasha89/playlist-bridge) → [data](http://127.0.0.1:8502/?section=Data%20preparation) → OpenSearch → Neptune → [Stage 1](http://127.0.0.1:8502/?section=Stage%201) → [Stage 2](http://127.0.0.1:8502/?section=Stage%202) | “Now I’ll show the separate classroom evaluation. We can check what happens to the same songs at each step.” |

**Keep the models straight.** The current local app retrieves with an exact MLP and local graph, then applies the Day 13 blend and artist MMR. The classroom comparison uses OpenSearch BM25, ANN and a graph replay verified against Neptune. The original app on 8501 is a separate frozen-reference demonstration. Recent changes are local. The code excerpts in the new handout match the local source.

**If something goes wrong.** A popularity warning means the worker was busy or timed out. Read that warning and skip the normal example counts. If the local app is unavailable, use pages 2 and 3 of the handout. Say which results are saved. Keep AWS account details, terminal, private graph text and feedback controls off screen.

## Before sharing | Allow five minutes

- **Tab 1 · [Day 14 demo](http://127.0.0.1:8505/)**. Open a fresh tab. Keep **Known songs** selected and leave the example fields filled. Open the [projector copy](../output/pdf/Playlist-Bridge-Day14-Timing.pdf) in its own tab.
- **Optional reference tab · [Original recommendation demo](http://127.0.0.1:8501)**. Choose **Reference**, enter **Radiohead** and **Coldplay** and keep the first result in each box. Leave **100** candidates and **0.25** diversity. Check **Compare with opening-track baseline** and click **Generate bridges**. Leave **Bridge 1** visible. Expand **Why these candidates?** during the talk.
- **Tab 2 · [GitHub repository](https://github.com/rayyanpasha89/playlist-bridge)**. Start at the root. Open [SCHEMA.md](https://github.com/rayyanpasha89/playlist-bridge/blob/main/SCHEMA.md) and the [published service report](https://github.com/rayyanpasha89/playlist-bridge/blob/main/experiments/results/sprint6_v1/REPORT.md) in background tabs. The public baseline was d686916 when checked. Identify later experiments as local work.
- **Tab 3 · [Walkthrough](http://127.0.0.1:8502)**. Start on **Data preparation**. The sidebar follows the talk. This tab uses saved classroom evidence and works without AWS. Keep the [two-page results brief](../output/pdf/Playlist-Bridge-Defense-Brief.pdf) available.
- **Tab 4 · [OpenSearch in Mumbai](https://ap-south-1.console.aws.amazon.com/aos/home?region=ap-south-1)**. Sign in privately. If permitted, select **Domains** and the assigned classroom search domain. Domain status alone cannot prove index contents. Use the [saved index mapping](http://127.0.0.1:8502/?section=OpenSearch) or the read-only live tab below for the actual demonstration. Skip the console if access is denied.
- **Tab 5 · [Neptune notebooks in Mumbai](https://ap-south-1.console.aws.amazon.com/neptune/home?region=ap-south-1#notebooks:)**. Select the assigned existing Sprint 6 Workbench. If **Ready**, choose **Actions → Open JupyterLab** and go straight to the assigned capstone folder. Reuse the existing Graph result if available. For a new prompt choose **+ → Console → Python 3** privately. Show the result area only. Avoid browsing shared files or running a loader notebook.

**Private live option.** During the approved weekday window, 09:00–19:00 IST through December 18, open Finder, press Command + Shift + G and go to `~/playlist-bridge/artifacts/interim-review`. Double-click **Open-Classroom-Review.command** once. Keep its terminal private and open. This local helper opens no AWS session by itself. The [live search page](http://127.0.0.1:8504/?section=OpenSearch) becomes available after the helper starts. Stop it with Control + C after the review. The [saved walkthrough](http://127.0.0.1:8502) remains independent.

1. **Search.** Keep the two preset artists. Click **Run read-only search** once. Show the timestamp, 85,051 documents if verified, **Actual index settings and mapping**, BM25 matches and HNSW suggestions. Every live read targets the approved warm scope. If a count differs or a permission check fails, switch to the saved tab.
2. **Graph.** While sharing is paused, go to [live review → Neptune](http://127.0.0.1:8504/?section=Neptune). Turn on **Show private Workbench queries**, copy only **Bounded graph path** including the first `%%gremlin` line and switch it off. Paste privately in the console. Press Shift + Enter once and select **Graph**. Show only its output. The example allows up to three next songs, one artist and three tags. Use the saved scope totals for counts. Never click **Run All**, upload, change settings or retry a loader.
3. **Fallback.** If the kernel, sign-in or network fails, say “I’m showing the saved classroom verification. I haven’t confirmed current availability.” Go straight to **OpenSearch** or **Neptune** on port 8502. Avoid account menus, URLs containing private identifiers, terminal output, secrets and raw records on the projector. Workbench can stop after 60 idle minutes.

## Five-minute script for the original reference and classroom results

### 0:00–0:35 | Demo | Bridge 1

“Professor, I’m building Playlist Bridge. You give me an opening song and a destination, and I suggest five ways to connect them with two songs in the middle. Here’s one example. These three numbers show how often each transition appeared in training. A zero means we never observed that transition. It might still sound good.”

### 0:35–1:10 | GitHub | Root, then SCHEMA.md

“I’ll follow one recommendation through the repository. The data pipeline resolves song identities and preserves playlist order. Retrieval finds possible songs. Models and reranking score and diversify the pairs. Deployment connects the search index and graph. The app explains what it returned. The experiments folder holds the measurements and the tests folder checks these contracts.”

### 1:10–1:50 | Walkthrough | Data preparation

“I sorted 101,343 playlists by time. I used 70,940 for training, 15,201 for validation and 15,202 for testing. The time ranges never overlap. Fewer than half the raw training positions resolved to song IDs. If the middle song is unknown, I never connect the two songs around it. Popularity, graph edges, SVD and tag vocabulary use training data only. I kept 85,051 warm songs separate from 913,402 metadata-only songs.”

### 1:50–2:30 | OpenSearch | Mapping and results

“One warm index supports two kinds of search. BM25 matches words such as an artist or title. HNSW finds songs close to the query the network builds from both endpoints. The learned vectors have 128 dimensions. Inner product preserves the model’s scoring rule. Approximate search agreed with exact search on 99.90 percent of the top 100 neighbours. That measures search fidelity. Next I’ll show how many historical songs we recovered.”

### 2:30–3:05 | Neptune | Path or saved schema

“The graph represents which curator selected a song, its artist and tags, and which songs followed it. Direction matters. I look forward from the opening and backward from the destination. I verified 175,722 vertices and 2,868,316 edges in our scope. All 900 ordered, weighted neighbour checks matched the local graph.”

### 3:05–3:45 | Walkthrough | Stage 1

“I hid two songs in each of 450 validation playlists. That gives 900 targets. Recall at 100 asks whether the correct song reached its own list. BM25 found 64, vector search found 112 and the graph found 41. I combined the three lists using reciprocal ranks. That found 107, or 11.89 percent. Fusion added 33 hits but displaced 38 from vector search. The separate local warm reference found 158, or 17.56 percent.”

### 3:45–4:30 | Walkthrough | Stage 2 and the five rows

“Every ranker received the same 90,000 ordered candidate entries. Raw fusion found 31 targets in the top ten. Blending neural, curator, tag, Cornac and rank scores found 41. Precision at ten rose from 0.00344 to 0.00456. NDCG rose from 0.0209 to 0.0246, but the interval for the gain includes zero. MMR raised artist diversity from 0.46 to 0.64. Only 18 playlists showed a correct song in five alternatives, versus 17 before heavy ranking. None recovered the exact pair on this panel.”

### 4:30–5:00 | Walkthrough | New experiments and feedback

“On a separate 2,000-playlist validation comparison, my challenger improved recall from 11.80 to 15.95 percent. It recovered only four exact pairs. I’d like to test whether listeners prefer the alternatives. For the defense, would you prioritize that quality gap or a combined private deployment? Is the separate Workbench verification sufficient?”

## If time is cut to one minute

“Playlist Bridge fills two missing songs between a start and a destination. I split playlists by time and preserved unknown gaps. OpenSearch supports words and learned vectors, while Neptune captures directed transitions. Across 900 validation targets, the hybrid retrieved 107 at rank 100. Reordering the same candidates lifted top-ten hits from 31 to 41. Only 18 of 450 playlists showed even one correct song after diversity reranking. Exact recovery is still weak. I want to find out whether listeners like plausible alternatives.”

## If the professor asks

- **Why is precision so small?** Each position has one known answer among ten guesses. The maximum P@10 is 0.10. The blend recovered 41/900 positions at ten, or 4.56%. Precision divides by 9,000, giving 0.456%. Historical playlists give only one possible answer.
- **What is NDCG?** Say “N-D-C-G”, normalized discounted cumulative gain. Rank one earns 1, rank three earns 0.5 and an answer outside the top ten earns zero. Average across the 900 positions.
- **What improved statistically?** The separate logistic ranker got 40 hits. P@10 rose by .001 with paired 95% interval [.000111, .002]. Both blend and logistic NDCG intervals include zero. The five-row comparison gained ten playlists and lost nine.
- **Where do pairs disappear?** On this classroom panel, 390 of 450 had both targets in the warm catalog. The channel union found both for 83, fusion retained 24, the blend shortlisted five and displayed zero exact pairs. A perfect final choice could fix at most five here.
- **What about latency?** Live search with the local graph measured 531.06 ms p95 and missed the 150 ms objective. Neptune ran separately in Workbench. A joint private deployment remains unverified. The 20 ms search target also failed on the classroom client.
- **Protected test?** Frozen warm-v1 achieved 9.95% Recall@100 and zero exact pairs on 1,000 later queries. The challenger uses development evidence only. No listener preference has been measured.

## Code shortcuts for questions

[Chronological split and gaps](https://github.com/rayyanpasha89/playlist-bridge/blob/main/data_pipeline/aotm.py#L76-L117) · [BM25 and HNSW mapping](https://github.com/rayyanpasha89/playlist-bridge/blob/main/deployment/day11/search.py#L44-L75) · [Graph export](https://github.com/rayyanpasha89/playlist-bridge/blob/main/data_pipeline/graph_export.py) · [Workbench source, view only](https://github.com/rayyanpasha89/playlist-bridge/blob/main/notebooks/Day11_Neptune_Workbench.ipynb) · [Ranking code](https://github.com/rayyanpasha89/playlist-bridge/blob/main/reranking/sprint.py#L75-L114) · [Local five-row audit](../experiments/results/sprint6_v1/classroom_display.json)
