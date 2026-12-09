# Catalog growth and weighted fusion
Rayyan Pasha · validation only

## Hypothesis
Catalog exclusion limits retrieval; redundant lexical channels may overweight text in equal-weight RRF.
Fixed panel: 450 playlists with both endpoints inside the smallest catalog. Every hidden target is evaluated, including unavailable targets. Training-derived metadata only. No claim of a new test result.

## Results
| catalog | method | recall | availability |
| --- | --- | --- | --- |
| 2500 | graph+tfidf | 0.1 | 0.45222 |
| 5000 | graph+tfidf | 0.11556 | 0.59333 |
| 10000 | graph+bm25 | 0.11667 | 0.73 |
![Recall and availability](catalog_growth.png)

| catalog | method | queries | budget | availability | recall | recall_given_available | fusion_only_p95_ms |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 2500 | opener | 450 | 100 | 0.45222 | 0.072222 | 0.15971 | — |
| 2500 | graph | 450 | 100 | 0.45222 | 0.082222 | 0.18182 | 0.029292 |
| 2500 | tfidf | 450 | 100 | 0.45222 | 0.074444 | 0.16462 | 0.038292 |
| 2500 | bm25 | 450 | 100 | 0.45222 | 0.076667 | 0.16953 | 0.036127 |
| 2500 | graph+tfidf | 450 | 100 | 0.45222 | 0.1 | 0.22113 | 0.041795 |
| 2500 | graph+bm25 | 450 | 100 | 0.45222 | 0.1 | 0.22113 | 0.039667 |
| 2500 | all_equal | 450 | 100 | 0.45222 | 0.085556 | 0.18919 | 0.043048 |
| 2500 | graph_x2 | 450 | 100 | 0.45222 | 0.098889 | 0.21867 | 0.040836 |
| 2500 | graph_x4 | 450 | 100 | 0.45222 | 0.096667 | 0.21376 | 0.04021 |
| 2500 | graph_plus_half_text | 450 | 100 | 0.45222 | 0.098889 | 0.21867 | 0.038209 |
| 5000 | opener | 450 | 100 | 0.59333 | 0.077778 | 0.13109 | — |
| 5000 | graph | 450 | 100 | 0.59333 | 0.081111 | 0.1367 | 0.049711 |
| 5000 | tfidf | 450 | 100 | 0.59333 | 0.083333 | 0.14045 | 0.065922 |
| 5000 | bm25 | 450 | 100 | 0.59333 | 0.084444 | 0.14232 | 0.063301 |
| 5000 | graph+tfidf | 450 | 100 | 0.59333 | 0.11556 | 0.19476 | 0.070686 |
| 5000 | graph+bm25 | 450 | 100 | 0.59333 | 0.11333 | 0.19101 | 0.069596 |
| 5000 | all_equal | 450 | 100 | 0.59333 | 0.096667 | 0.16292 | 0.074629 |
| 5000 | graph_x2 | 450 | 100 | 0.59333 | 0.11333 | 0.19101 | 0.070883 |
| 5000 | graph_x4 | 450 | 100 | 0.59333 | 0.10778 | 0.18165 | 0.070592 |
| 5000 | graph_plus_half_text | 450 | 100 | 0.59333 | 0.11333 | 0.19101 | 0.066918 |
| 10000 | opener | 450 | 100 | 0.73 | 0.073333 | 0.10046 | — |
| 10000 | graph | 450 | 100 | 0.73 | 0.083333 | 0.11416 | 0.082254 |
| 10000 | tfidf | 450 | 100 | 0.73 | 0.08 | 0.10959 | 0.10425 |
| 10000 | bm25 | 450 | 100 | 0.73 | 0.082222 | 0.11263 | 0.10375 |
| 10000 | graph+tfidf | 450 | 100 | 0.73 | 0.11333 | 0.15525 | 0.11396 |
| 10000 | graph+bm25 | 450 | 100 | 0.73 | 0.11667 | 0.15982 | 0.10994 |
| 10000 | all_equal | 450 | 100 | 0.73 | 0.092222 | 0.12633 | 0.1135 |
| 10000 | graph_x2 | 450 | 100 | 0.73 | 0.11333 | 0.15525 | 0.11234 |
| 10000 | graph_x4 | 450 | 100 | 0.73 | 0.10222 | 0.14003 | 0.11009 |
| 10000 | graph_plus_half_text | 450 | 100 | 0.73 | 0.11333 | 0.15525 | 0.10733 |

## Channel overlap and target contribution
| catalog | graph_tfidf | graph_bm25 | tfidf_bm25 | graph_hit | tfidf_hit | bm25_hit | graph_unique | tfidf_unique | bm25_unique | union_hit | graph_channel_p95_ms | tfidf_channel_p95_ms | bm25_channel_p95_ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2500 | 0.091294 | 0.091533 | 0.84268 | 0.082222 | 0.074444 | 0.076667 | 0.052222 | 0.0011111 | 0.0055556 | 0.13222 | 0.059173 | 0.20691 | 0.19489 |
| 5000 | 0.055627 | 0.055039 | 0.79705 | 0.081111 | 0.083333 | 0.084444 | 0.052222 | 0.0022222 | 0.0033333 | 0.13889 | 0.096177 | 0.36807 | 0.33075 |
| 10000 | 0.035715 | 0.034754 | 0.75482 | 0.083333 | 0.08 | 0.082222 | 0.055556 | 0.0033333 | 0.0055556 | 0.14111 | 0.14788 | 0.64791 | 0.56579 |
![Channel overlap](overlap.png)

Unique contributions are fractions of all hidden positions retrieved by exactly one channel at K; union hit uses up to 3K, not a fair K-budget method.
Fusion-only latency uses precomputed channel lists and excludes retrieval. Individual channel latency is per position. Neither is service latency.
## Paired catalog changes
| catalog | reference_catalog | method | delta | ci_low | ci_high |
| --- | --- | --- | --- | --- | --- |
| 5000 | 2500 | opener | 0.0055556 | -0.0011111 | 0.012222 |
| 5000 | 2500 | graph | -0.0011111 | -0.01 | 0.0088889 |
| 5000 | 2500 | tfidf | 0.0088889 | -0.0055556 | 0.023917 |
| 5000 | 2500 | bm25 | 0.0077778 | -0.0066667 | 0.023333 |
| 5000 | 2500 | graph+tfidf | 0.015556 | 0.0022222 | 0.03 |
| 5000 | 2500 | graph+bm25 | 0.013333 | 0.00052778 | 0.027778 |
| 5000 | 2500 | all_equal | 0.011111 | -0.0022222 | 0.026667 |
| 5000 | 2500 | graph_x2 | 0.014444 | 0.0022222 | 0.028889 |
| 5000 | 2500 | graph_x4 | 0.011111 | 0.0011111 | 0.023333 |
| 5000 | 2500 | graph_plus_half_text | 0.014444 | 0.0022222 | 0.028889 |
| 10000 | 2500 | opener | 0.0011111 | -0.0066667 | 0.01 |
| 10000 | 2500 | graph | 0.0011111 | -0.01 | 0.011111 |
| 10000 | 2500 | tfidf | 0.0055556 | -0.011111 | 0.023333 |
| 10000 | 2500 | bm25 | 0.0055556 | -0.011111 | 0.023917 |
| 10000 | 2500 | graph+tfidf | 0.013333 | -0.0022222 | 0.028889 |
| 10000 | 2500 | graph+bm25 | 0.016667 | 0.0011111 | 0.033333 |
| 10000 | 2500 | all_equal | 0.0066667 | -0.01 | 0.024444 |
| 10000 | 2500 | graph_x2 | 0.014444 | -0.0011111 | 0.03 |
| 10000 | 2500 | graph_x4 | 0.0055556 | -0.0077778 | 0.02 |
| 10000 | 2500 | graph_plus_half_text | 0.014444 | -0.0011111 | 0.03 |

## Paired changes versus opener
| catalog | method | reference | delta | ci_low | ci_high |
| --- | --- | --- | --- | --- | --- |
| 2500 | opener | opener | 0 | 0 | 0 |
| 2500 | graph | opener | 0.01 | -0.0022222 | 0.022222 |
| 2500 | tfidf | opener | 0.0022222 | -0.018889 | 0.022222 |
| 2500 | bm25 | opener | 0.0044444 | -0.017778 | 0.025556 |
| 2500 | graph+tfidf | opener | 0.027778 | 0.01 | 0.046667 |
| 2500 | graph+bm25 | opener | 0.027778 | 0.01 | 0.046139 |
| 2500 | all_equal | opener | 0.013333 | -0.0066667 | 0.033333 |
| 2500 | graph_x2 | opener | 0.026667 | 0.0088889 | 0.045556 |
| 2500 | graph_x4 | opener | 0.024444 | 0.01 | 0.04 |
| 2500 | graph_plus_half_text | opener | 0.026667 | 0.0088889 | 0.045556 |
| 5000 | opener | opener | 0 | 0 | 0 |
| 5000 | graph | opener | 0.0033333 | -0.01 | 0.016667 |
| 5000 | tfidf | opener | 0.0055556 | -0.018889 | 0.03 |
| 5000 | bm25 | opener | 0.0066667 | -0.017778 | 0.031111 |
| 5000 | graph+tfidf | opener | 0.037778 | 0.017778 | 0.06 |
| 5000 | graph+bm25 | opener | 0.035556 | 0.015556 | 0.057778 |
| 5000 | all_equal | opener | 0.018889 | -0.0033333 | 0.042222 |
| 5000 | graph_x2 | opener | 0.035556 | 0.015556 | 0.057778 |
| 5000 | graph_x4 | opener | 0.03 | 0.013333 | 0.048889 |
| 5000 | graph_plus_half_text | opener | 0.035556 | 0.015556 | 0.057778 |
| 10000 | opener | opener | 0 | 0 | 0 |
| 10000 | graph | opener | 0.01 | -0.0033333 | 0.024444 |
| 10000 | tfidf | opener | 0.0066667 | -0.017778 | 0.031694 |
| 10000 | bm25 | opener | 0.0088889 | -0.015556 | 0.033333 |
| 10000 | graph+tfidf | opener | 0.04 | 0.018889 | 0.063333 |
| 10000 | graph+bm25 | opener | 0.043333 | 0.022222 | 0.066667 |
| 10000 | all_equal | opener | 0.018889 | -0.0044444 | 0.044444 |
| 10000 | graph_x2 | opener | 0.04 | 0.018889 | 0.063333 |
| 10000 | graph_x4 | opener | 0.028889 | 0.012222 | 0.047778 |
| 10000 | graph_plus_half_text | opener | 0.04 | 0.018889 | 0.063333 |

## Interpretation
Check whether lexical overlap exceeds graph-text overlap, whether weighting improves recall, and whether catalog availability translates into recall. These are descriptive validation comparisons, not causal proof or independent confirmation.
RRF uses channel lists of depth 2K. All configurations use the same query panel and K. Text rankings can include zero-score backfill tied by catalog order, so investigate positive-match-only variants before attributing all gains to lexical relevance.
