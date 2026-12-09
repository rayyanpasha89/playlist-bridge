# Sprint 6 · Day 1–7 research journey
Rayyan Pasha · Playlist Bridge · reused validation cohort

## Day 1 — Data and baselines
Catalog 10,000; curators 11,517; interaction density 0.301%; hidden catalog availability 73.00%.
Random and popularity establish minimum references. Prior EDA and catalog reports remain in the dashboard.

## Days 2–3 — Content and retrieval
| budget | method | recall | p95_ms |
| --- | --- | --- | --- |
| 50 | positive_graph_bm25 | 0.078889 | 1.6043 |
| 100 | graph_bm25 | 0.11667 | 1.5517 |
| 200 | graph_bm25 | 0.14667 | 1.5886 |
| 500 | graph | 0.22 | 0.27606 |
![Candidate budget sweep](retrieval_budget.png)
Compare lexical-only, graph-only, hybrid and positive-match-only variants. See retrieval.csv and paired effects for all rows. These are local exact methods, not actual AWS services.

## Days 4 and 6 — Memory and latent models
| configuration | ndcg | ordered_hit5 | position_coverage | displayed_gini |
| --- | --- | --- | --- | --- |
| retrieval_only | 0.016198 | 0 | 0.332 | 0.93874 |
| ItemKNN_0 | 0.021293 | 0 | 0.294 | 0.94002 |
| ItemKNN_5 | 0.021679 | 0 | 0.2525 | 0.94725 |
| ItemKNN_20 | 0.020487 | 0 | 0.2362 | 0.95009 |
| ItemKNN_100 | 0.019403 | 0 | 0.2287 | 0.95324 |
| UserKNN_20 | 0.015998 | 0 | 0.3206 | 0.93935 |
| UserKNN_50 | 0.016545 | 0 | 0.282 | 0.94524 |
| UserKNN_100 | 0.017131 | 0 | 0.2345 | 0.95195 |
| SVD16 | 0.020903 | 0 | 0.3133 | 0.93324 |
| ALS16 | 0.020866 | 0 | 0.3158 | 0.93376 |
| SVD32 | 0.021071 | 0 | 0.302 | 0.93485 |
| ALS32 | 0.017239 | 0 | 0.3272 | 0.93083 |
| BPR16 | 0.020883 | 0 | 0.3502 | 0.92817 |
| BPR32 | 0.021227 | 0 | 0.3538 | 0.92936 |
![Shared-candidate model tournament](models.png)
UserKNN is an endpoint-conditioned proxy, not a known-user experiment. Item similarities are computed on demand. SVD is truncated spectral factorization, ALS uses confidence-weighted implicit observations, BPR optimizes pairwise ranking. Explicit-rating RMSE is inappropriate here.

## Day 5 — Exposure and exploration
| configuration | ndcg | artist_ild | displayed_gini | displayed_coverage |
| --- | --- | --- | --- | --- |
| rerank_0.0_1.0 | 0.024128 | 0.49541 | 0.94224 | 0.1029 |
| rerank_0.0_0.8 | 0.023982 | 0.5487 | 0.94173 | 0.1005 |
| rerank_0.0_0.6 | 0.023982 | 0.63089 | 0.94158 | 0.0954 |
| rerank_0.0_0.4 | 0.024125 | 0.70919 | 0.93997 | 0.0922 |
| rerank_0.1_1.0 | 0.022012 | 0.43407 | 0.9329 | 0.1165 |
| rerank_0.1_0.8 | 0.022234 | 0.49526 | 0.9327 | 0.1146 |
| rerank_0.1_0.6 | 0.022089 | 0.57522 | 0.93072 | 0.1124 |
| rerank_0.1_0.4 | 0.02232 | 0.6773 | 0.92886 | 0.1083 |
| rerank_0.2_1.0 | 0.020829 | 0.40256 | 0.92602 | 0.1333 |
| rerank_0.2_0.8 | 0.020961 | 0.4493 | 0.92433 | 0.1331 |
| rerank_0.2_0.6 | 0.021115 | 0.54419 | 0.92131 | 0.1318 |
| rerank_0.2_0.4 | 0.021287 | 0.65126 | 0.91732 | 0.1301 |
| rerank_0.4_1.0 | 0.018647 | 0.35337 | 0.91914 | 0.1522 |
| rerank_0.4_0.8 | 0.018502 | 0.41563 | 0.91487 | 0.155 |
| rerank_0.4_0.6 | 0.018946 | 0.51641 | 0.90845 | 0.1557 |
| rerank_0.4_0.4 | 0.018896 | 0.62311 | 0.90358 | 0.1551 |
![Displayed exposure](exposure.png)
![Synthetic bandit regret](bandits.png)
Bandit rewards are simulated, not real listener feedback; popularity scaling is not causal IPS.

## Day 7 — Hybrid integration
| configuration | ndcg | ordered_hit5 |
| --- | --- | --- |
| hybrid_minmax_0.0 | 0.024128 | 0 |
| hybrid_minmax_0.25 | 0.02345 | 0 |
| hybrid_minmax_0.5 | 0.021304 | 0 |
| hybrid_minmax_0.75 | 0.019829 | 0 |
| hybrid_minmax_1.0 | 0.016198 | 0 |
| hybrid_zscore_0.0 | 0.024128 | 0 |
| hybrid_zscore_0.25 | 0.023826 | 0 |
| hybrid_zscore_0.5 | 0.021128 | 0 |
| hybrid_zscore_0.75 | 0.019264 | 0 |
| hybrid_zscore_1.0 | 0.016198 | 0 |
| hybrid_rrf_0.0 | 0.024128 | 0 |
| hybrid_rrf_0.25 | 0.022581 | 0 |
| hybrid_rrf_0.5 | 0.021679 | 0 |
| hybrid_rrf_0.75 | 0.020565 | 0 |
| hybrid_rrf_1.0 | 0.016198 | 0 |
![Hybrid weight sweep](hybrid.png)
Validation-selected ranking challenger: ItemKNN_5. Best observed pre-reranking configuration: hybrid_minmax_0.0.
## Decisions and limitations
- These are exploratory validation results, not independent confirmation. Preserve all failures and compare paired intervals.
- Cached rank/decode timing excludes retrieval and affinity computation; it is not full serving latency.
- Investigate misses at retrieval, rank-depth and pair-decoder stages before drawing conclusions.
- Original charter still requires AWS ingestion, real cold-start tests, actual exposure logging and deployed p95. No simulated reward or projected latency substitutes for these.
- Next: inspect the measured outputs, write evidence-based decisions, then evaluate a frozen configuration on a fresh cohort.
