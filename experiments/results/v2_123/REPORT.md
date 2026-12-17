# The wider search found enough candidates, but ordering lost most of them

EXP-123–125 · 18 December 2026 · exploratory **training-only** comparison. [Locked protocol](../../../docs/v2_protocol.md) · [Aggregate record](metrics.json) · [Implementation](../../../deployment/v2/). The check sample was used in earlier research. A release requires a new preregistration and new independent data. No protected inference, reserved sources, online behavior or release decision.

## Where the targets disappeared

From a 56,752-playlist prefix with 74,520 tracks, we learned on 3,963 subsequent sources in four chronological blocks. Every behavior snapshot stops strictly before its block. Checking used 1,322 later sources, one window each. The last history snapshot had 67,179 playlists. Unknown positions split transition runs. Membership only denotes co-occurrence. Static descriptors are retrospective, and creator names are imperfect clusters.

|Cumulative gate|Targets / 2,644|Both / 1,322|
|---|---:|---:|
|Original channels|806|195|
|Artist and title expansion|854|209|
|Add directed one- and two-step backoff|1,134|312|
|Add cross-artist diffusion|1,451|453|
|Multimodal top 100 per position|461|91|
|Ordered pair in first 100 pairs|—|11|
|First five before artist penalty|—|1|
|Five displayed after penalty|—|0|

382 targets were outside the fixed vocabulary, 811 more missed the union, and 990 retrieved targets missed the top 100. The union averages 4,420.38 candidates **per position**. Its 54.88% is a ceiling before truncation. A 50% result would require 1,322 hits, retaining 91.11% of those 1,451 candidates. We kept 31.77%. Sorting within a wide pool and retaining both positions are the bottlenecks. No hard cases were removed.

## Matched comparisons

All three trees used the same union, naturally retrieved positives and shared sampled negatives. We fit 80 iterations with 15 leaves, learning rate .08, minimum 100 per leaf and L2 of 2. Of 35,099,358 candidate rows, 1,101,714 entered fitting including 4,552 positives. Training took 169.77 s including preparation and fits with peak process RSS 2.70 GB. Descriptors cover 74,159 tempo values and 74,254 each for loudness, duration, key and mode. Only 35,102 songs had academic lyric vectors. No recordings or raw lyrics were downloaded. The combined arm cannot isolate individual modalities.

|Model|Hits / 2,644|Joint / 1,322|Different artist / 1,968|Hits at 10|Visible / 1,322|Exact / 1,322|CPU p50 / p95 ms|
|---|---:|---:|---:|---:|---:|---:|---:|
|Context, 80 features|443 (16.75%)|88|279|108|39|5|46.21 / 51.41|
|Sequence, 105|455 (17.21%)|90|287|111|38|2|47.04 / 51.94|
|Multimodal, 121|461 (17.44%)|91|295|115|45|0|48.07 / 53.43|
|Joint decoder, same pools|461 (17.44%)|91|295|115|49|0|48.89 / 54.28|

Different artist requires known identities distinct from both endpoints. Of 822 playlists with two such targets, exact counts were 1, 0, 0, 0. Visible means either correct position on any of five rows. Exact requires both on one row in order. Top-ten metrics use the first ten distinct entries in each displayed column. CPU time adds measured shared preparation, tree scoring and decoding per query. The decoder reuses the multimodal scores and their timing. No network, UI or service startup.

|Arm|NDCG@10|Artist ILD@5|Novelty bits|Track coverage|Artist Gini|
|---|---:|---:|---:|---:|---:|
|Context|.02129|.7202|12.509|6.43%|.9721|
|Sequence|.02084|.7051|12.759|6.56%|.9751|
|Multimodal|.02201|.7033|12.796|6.78%|.9746|
|Joint|.02228|.7353|12.552|5.97%|.9784|

Paired 95% percentile intervals use 2,000 resamples of 687 creator-name clusters, retaining playlist weighting. Sequence gained 0.45 percentage points [−0.38, +1.28]. Adding music features gained 0.23 [−0.26, +0.71]. The primary combined gain against context was **+0.68 [−0.22, +1.54]**. It missed the one-point gate, the positive lower bound and the exact recovery guard. Joint decoding rewarded logged adjacency and shared membership. Its visible gain was +0.30 [−0.15, +0.79] points. Artist diversity increased .032 [.028, .036] while exposure concentrated. Neither challenger advanced. Rare zero counts do not establish impossibility.

## Reproduction boundary

Use `.venv/bin/python -m deployment.v2.verify` on the authorized machine. It checks the receipt, frozen hashes, split digests and private ledger, then reconstructs aggregate results and the primary confidence interval without predicting again. Public tests exercise the formulas and invariants. The original fit and check runners bind their inputs and preserve completed results. A future experiment should test training on hard negatives near the top-100 boundary and aligned pair loss on new data. This remains a proposal.
