# Playlist Bridge evidence guide

This guide names the inputs and links to their sources. Raw records, credentials, individual predictions and weights stay private. Public evidence uses aggregate measurements. Open the [stage results](../output/defense/Playlist-Bridge-Stage-Results.pdf) for the detailed charts. Use the short presentation during the talk.

## 01 / Where the data came from

### Art of the Mix 2011 supplied real song order

Brian McFee released the collection of playlists made by Art of the Mix contributors, with song matches to the Million Song Dataset. The input was aotm2011_playlists.json.gz. Playlist order is evidence of a creator’s selections. It does not tell us how often someone listened or which songs they disliked.

**Evidence** [Publisher](https://brianmcfee.net/data/aotm2011.html) / [Archive checksum and loader](../data_pipeline/aotm.py)

### The Million Song Dataset supplied recording details

The Echo Nest and LabROSA collection supplied track_metadata.db and unique_tracks.txt for identity checks. I checked recording IDs against song IDs. The msd_summary_file.h5 summary supplied descriptors such as loudness and tempo for later research. It contains measurements of recordings. The model did not stream or train on the recordings.

**Evidence** [Dataset description](http://millionsongdataset.com/) / [Source inventory](../experiments/raw_rebuild.py) / [Strict join](../data_pipeline/msd_metadata.py)

### Last.fm supplied descriptions

The Last.fm companion dataset supplied lastfm_tags.db. I joined descriptive tags by verified identity. A known recording can lack tags. I flag that absence. Unknown recording positions break adjacency. Tags are retrospective and may reflect later knowledge.

**Evidence** [Last.fm dataset](http://millionsongdataset.com/lastfm/) / [Feature preparation](../data_pipeline/multimodal.py)

### Lyrics were a separate experiment

The academic musiXmatch training archive mxm_dataset_train.txt.zip provides word counts without word order. Only 35,102 of 74,520 songs in the earlier research catalogue had lyric vectors. Balanced does not need this file. The publisher’s older pages use HTTP. The checksums protect reproducibility, without granting commercial rights.

**Evidence** [musiXmatch dataset](http://millionsongdataset.com/musixmatch/) / [Encoding code](../deployment/quality/music_encoder.py) / [Measured comparison](../experiments/results/quality_v1/final_checks.md)

## 02 / How I prepared and trained the model

### One training example is four consecutive, distinct songs

Sort by date. Take 70,940 training playlists, 15,201 validation and 15,202 later test playlists. These are partition sizes. Evaluation uses defined samples. Among 1,393,651 training positions, 622,152 had a song ID. I broke runs at unknown IDs. I removed 1,169 repeated examples from 81,330 valid windows to get 80,161. The two outside songs become inputs and the middle songs become targets.

**Evidence** [Split and gaps](../data_pipeline/aotm.py) / [Sequence audit](../experiments/results/data_utilization_v1_mps/sequence_audit.csv) / [Rebuild checks](../experiments/results/raw_rebuild_v1_d43f516a/REPORT.md)

### The network sees two views of each song

One view records which playlists contain the song. The second weights descriptive tags, downweighting common terms with TF-IDF. I fitted the tag vocabulary on training songs, keeping terms present on at least three songs. Truncated SVD compresses each view to 64 numbers. I normalised and combined them into a 128-number input.

**Evidence** [Feature build and training](../experiments/masked_bridge.py) / [Frozen model card](model_card_warm_v1.md)

### The selected network predicts each gap separately

The multilayer perceptron, or MLP, combines both endpoints, uses a hidden layer with GELU activation and produces two 128-number queries. Each query scores candidates by a dot product. Training used sampled cross-entropy with a temperature of 0.07. Each batch included the true middles and up to 2,048 random alternatives. I excluded the endpoints and the other gap’s true song when computing each loss.

**Evidence** [MLP and Transformer architecture](../retrieval/masked_bridge.py) / [Training loop](../experiments/masked_bridge.py)

### The recorded settings are reproducible

The training code used AdamW, learning rate 0.001, weight decay 0.0001, batch size 512, ten epochs and seed 86. I kept the reference seed to avoid picking a lucky run. MLP training loss fell from 6.355 to 5.633. The generic run summary says Adam. The executed training script explicitly constructs AdamW. Loss measures training fit, so I checked retrieval separately.

**Evidence** [Training code](../experiments/masked_bridge.py) / [Run summary](../experiments/results/masked_bridge_full_q450_e10_s86_mps_b512/REPORT.md) / [Training loss](../experiments/results/masked_bridge_full_q450_e10_s86_mps_b512/training_loss.csv) / [Frozen settings](../configs/release_v1.json)

## 03 / What actually runs in Balanced

### Stage 1 finds candidates in two ways

For the first gap, the local app combines a neural list and songs that followed the opener. For the second it checks songs that led into the ending. The Radiohead example has 1,000 neural entries and 234 links on the first side. Removing 67 overlaps leaves 1,167. The other side has 1,124. The first 100 per gap survive. The app searches locally.

**Evidence** [Live trace code](../deployment/experience/tracing.py) / [Selection](../deployment/studio/selection.py) / [Verified example](acceptance.md)

### A worked rank calculation

The first pick ranked 758 in the neural list and 1 in the link list. Reciprocal rank fusion adds 1/(60 + rank) for each list containing that song. Here 1/818 + 1/61 is about 0.017616. That puts the song third. An absent song gets zero from that list. A merged rank of 101 misses the next stage. That explains why a rejected song can have a blank score.

**Evidence** [Reciprocal rank calculation](../deployment/experience/tracing.py) / [Example and scope](acceptance.md)

### Stage 2 weighs five signals

The fixed formula uses neural similarity 35%, shared creators 30%, tag similarity 15%, BPR preference factors 10% and earlier rank 10%. I put values on a common scale and redistribute unavailable weights. BPR learns from curator selections. The two winners moved from third and tenth to first in their respective gaps. The scores 0.75039 and 0.66339 are relative ranking scores.

**Evidence** [Exact weights](../reranking/sprint.py) / [Preference factors](../models/sprint_bpr.py) / [Checked ranks](acceptance.md)

### Stage 3 offers different choices

A hundred by a hundred gives 10,000 combinations. Removing 47 self-pairs leaves 9,953. Smaller products of the two ranks come first. The code uses the equivalent negative sum of their logarithms. Each round of MMR selects from the best 100 pairs by rank relevance minus 0.25 times maximum artist overlap with earlier picks. Pair nine became fifth. Observed links for the first row were 4, 0 and 2. The middle connection is a prediction.

**Evidence** [Rank product](../retrieval/pair_policy.py) / [Artist MMR](../retrieval/release_policy.py) / [Trace verification](../deployment/experience/tracing.py)

## 04 / What we tested and tuned

### Which network worked in combination?

The comparison used the same features, training windows, seed and budget. The Transformer used two attention blocks with four heads each. Alone, it found 116 targets versus the MLP’s 112 out of 900. Adding shared creators and tags reversed that result, 155 versus 158. The smaller network remained the reference. This is development evidence.

**Evidence** [Matched scores](../experiments/results/masked_bridge_full_q450_e10_s86_mps_b512/metrics.csv) / [Architecture](../retrieval/masked_bridge.py)

### Did more difficult training examples help?

I compared 256 hard alternatives with 256 uniform ones while keeping the architecture and input features fixed. The harder set lost 0.56 percentage points of Recall@100. Its 95% interval was −1.44 to +0.33. Adding a swapped-order loss with weight 0.1 gave an uncertain NDCG gain. Neither change justified replacing the reference.

**Evidence** [Objective comparison](../experiments/results/objective_tournament_v1_mps/REPORT.md) / [Experiment code](../experiments/objective_tournament.py)

### Why use a diversity penalty and no popularity penalty?

The frozen policy kept artist MMR at 0.25. An additional popularity penalty of 0.7 reduced exposure inequality on development data but lost more than 0.01 NDCG relative to MMR alone. The frozen research policy therefore kept popularity weight zero. This is a documented decision among tested policies. It does not establish a global optimum.

**Evidence** [Selection rationale](../configs/release_v1.json) / [Measured limits](model_card_warm_v1.md)

### What is the optional Wider search?

A histogram gradient boosting model learns from eight sources including artist, playlist and transition history. It used 80 iterations, learning rate 0.08, up to 15 leaves, at least 100 examples per leaf, L2 of 2 and seed 42. On 4,000 development positions it found 638 versus 472 for the frozen reference, a gain of 4.15 points with a 95% interval of 3.17 to 5.24. It displayed four exact pairs in 2,000 playlists.

**Evidence** [Fit parameters](../deployment/quality/fit.py) / [Development results](../experiments/results/quality_v1/REPORT.md) / [Intervals](../experiments/results/quality_v1/curator_sensitivity.json)

## 05 / What the results prove

### The classroom comparison measured each stage

On 450 playlists, BM25 word search, HNSW vector search and song links found 107 of 900 positions together. All 64 unavailable songs counted as misses. The five-signal rule raised top-ten hits from 31 to 41 on fixed lists. Artist diversity rose from 0.464 to 0.640 with MMR. Visible success fell from 19 to 18 playlists. The offline comparisons and the local Balanced request use different retrieval lists.

**Evidence** [Retrieval](../experiments/results/sprint6_v1/retrieval.csv) / [Ranking](../experiments/results/sprint6_v1/ranking.csv) / [Displayed choices](../experiments/results/sprint6_v1/classroom_display.json)

### The frozen test is the headline result

Frozen warm-v1 uses the MLP, shared creators and tags. The opener-only method found 61 of 2,000, while warm-v1 found 199, or 9.95%. This includes 513 unavailable targets as misses. Both targets survived in 33 of 1,000 playlists. Zero of 1,000 showed the exact ordered pair among five choices. The 50% ambition remains open. The historical model’s score cannot be assigned to the live Balanced mode.

**Evidence** [Later evaluation](../experiments/results/protected_evaluation_v1_mps/REPORT.md) / [Release freeze](../experiments/results/release_freeze_v1/REPORT.md) / [Model card](model_card_warm_v1.md)

### V2 remains a training experiment

Sequence and audio descriptors plus lyric counts raised hit counts from 443 to 461 of 2,644. The full search pool held 1,451 before truncation. It lost 990 at the cutoff. The 0.68-point gain had a 95% interval of −0.22 to +1.54 using 2,000 resamples of creator groups. Exact pairs fell from five to zero in 1,322 cases. Joint decoding improved visible successes from 45 to 49 and kept zero exact pairs. New release claims need a new preregistered protocol and independent data.

**Evidence** [Locked comparison](v2_protocol.md) / [V2 report](../experiments/results/v2_123/REPORT.md) / [Aggregate results](../experiments/results/v2_123/metrics.json)

### A demonstration cannot establish user preference

For a blind comparison of musical fit we prepared a study design and enrolled zero listeners. The 1,563 unused validation sources are still reserved. An individual recommendation has no known correct song in a live session. The evidence above measures recovery of historical choices.

**Evidence** [Study design](listener_study.md) / [Sampling and limits](technical_report.md)

## 06 / What works and what would pay

### Discover and Lab share the same request

A user selects two songs and the local service builds and checks five pairs. Lab can inspect that same result after a manual edit. Its animation replays the verified calculation. The browser p95 was 49.1 ms on 24 uncached builds with loaded models and reduced motion. It excludes startup, audio, remote deployment and reading time. The separate QR editor runs a browser rule on 72 examples.

**Evidence** [Timing record](../experiments/results/experience_v1/browser.json) / [Browser checks](acceptance.md) / [Public edition](web_edition.md)

### The AWS results are separate service checks

OpenSearch held 85,051 vectors. The single December 18 search probe passed. Earlier Neptune checks recorded 175,722 vertices, 2,868,316 edges and 900 matching neighbour lists. There was no fresh graph check today. Remote search with a local graph took 531.06 ms at p95 over 200 warm requests. Combined cloud hosting, production reliability and operating cost remain unmeasured.

**Evidence** [Service records](../experiments/results/sprint6_v1/REPORT.md) / [December 18 scope](deployment_window_runbook.md)

### The product needs licensed music and real demand

A music platform could license the recommendation feature for its own catalogue. Playback rights, identity checks and the cost of serving the feature matter. The current app has two opt-in public Apple samples and a queue for permitted local files. It exports a list of songs. It does not redistribute the recordings.

**Evidence** [Provider checks](playback.md) / [Local product](acceptance.md)

### The break-even calculation is an example

Randomly assign consenting creators to the same editor with or without suggestions. Compare confirmed saves within 30 minutes on their first eligible session, including failed attempts. At an assumed ₹5 contribution per extra saving session and ₹1,000 monthly cost, 200 more saves would cover costs. Across 10,000 eligible sessions that is two percentage points. A platform would need evidence linking those saves to repeat use, revenue or saved time.

**Evidence** [Business assumptions and trial](studio_value.md) / [Risk and rollout](technical_report.md)
