# Day 6 — Capstone trade-offs
Rayyan Pasha · Playlist Bridge

## Setup and reproducibility
Catalog: 2,500 tracks; curators: 10,763; test queries: 1000.
Code commit: `2ffea1ae22d964dcdcdea6c229ab9ba1e3016392`; dataset SHA-256: `bafd7329784201d874be6b4f440d832b243d011dc6f1d51f99a78b7465e4c83b`.
Python 3.12.16; Darwin / arm64.

## Model tournament — held-out historical pilot panel
| Model | Recall@100 | NDCG@10 | Ordered Hit@5 | Artist ILD@5 | Novelty@10 (bits) | Coverage@10 | Artist Gini | Local p95 ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Popularity | 0.0595 | 0.0043584 | 0 | 0.53333 | 8.8881 | 0.0048 | 0.98839 | 0.034291 |
| Opener only | 0.069 | 0.0072931 | 0 | 0.73593 | 10.319 | 0.8332 | 0.79221 | 0.12405 |
| Both endpoints | 0.077 | 0.011306 | 0.001 | 0.74778 | 10.62 | 0.904 | 0.74186 | 0.16117 |
| Shrunk ItemKNN | 0.077 | 0.019205 | 0.001 | 0.6706 | 10.104 | 0.7012 | 0.84947 | 0.18875 |
| Truncated SVD | 0.077 | 0.016963 | 0.001 | 0.7116 | 10.5 | 0.8504 | 0.76958 | 0.19122 |
| Implicit ALS | 0.077 | 0.019135 | 0.003 | 0.68555 | 10.682 | 0.908 | 0.72998 | 0.1878 |
| Cornac BPR | 0.077 | 0.018636 | 0.002 | 0.68622 | 10.674 | 0.9108 | 0.73606 | 0.18709 |
| Shrunk ItemKNN + MMR | 0.077 | 0.019105 | 0.001 | 0.69953 | 10.104 | 0.7012 | 0.84947 | 0.27988 |

![Ranking quality](ndcg.png)
![Accuracy and coverage](accuracy_coverage.png)

## Q1 — Storage and scoring latency
Analytical model-array estimates; not measured process RAM. The 100x kernel uses synthetic arrays, not a trained 100x catalog.
| catalog | curators | factors | dense_knn_float32_bytes | mf_float32_bytes | scope |
| --- | --- | --- | --- | --- | --- |
| 2500 | 10763 | 32 | 25000000 | 1697664 | estimate; model arrays only |
| 250000 | 10763 | 32 | 250000000000 | 33377664 | estimate; model arrays only |
| 250000 | 1076300 | 32 | 250000000000 | 169766400 | estimate; model arrays only |

| catalog | candidate_count | model | workload | p50_ms | p95_ms | p99_ms |
| --- | --- | --- | --- | --- | --- | --- |
| 2500 | 100 | KNN | trained arrays | 0.001375 | 0.001417 | 0.0014599 |
| 2500 | 100 | ALS | trained arrays | 0.002042 | 0.002292 | 0.002375 |
| 2500 | 2500 | KNN | trained arrays | 0.005333 | 0.0054191 | 0.0055005 |
| 2500 | 2500 | ALS | trained arrays | 0.021125 | 0.024958 | 0.025042 |
| 250000 | 100 | KNN | synthetic arrays | 0.001417 | 0.001625 | 0.0016664 |
| 250000 | 100 | ALS | synthetic arrays | 0.00225 | 0.002375 | 0.0024585 |
| 250000 | 250000 | KNN | synthetic arrays | 0.38688 | 0.38992 | 0.39138 |
| 250000 | 250000 | ALS | synthetic arrays | 1.7547 | 1.9037 | 1.946 |

![Current pilot local latency](local_latency.png)
Local pilot timing includes retrieval and pair decoding; kernel timings above isolate scoring. Neither measures EC2 end-to-end latency.

## Q2 — Updating and cold start
| cohort | queries | fold_in_p50_ms | fold_in_p95_ms | fold_in_ndcg | endpoint_only_als_ndcg |
| --- | --- | --- | --- | --- | --- |
| validation known endpoints; simulated request profile | 450 | 0.021542 | 0.023065 | 0.018868 | 0.01752 |
Folding-in uses known endpoints as a simulated profile; no claim of real new-user or new-song performance. Proposed fallback: metadata retrieval when collaborative factors are missing, endpoint/transition scoring when available, popularity as a last resort; refresh global factors in batch.

## Q3 — Objective alignment
Playlist membership is implicit feedback, not star ratings. WMF/ALS uses confidence weighting; BPR optimizes pairwise preference. RMSE is not a valid capstone metric without ratings. A lower RMSE on a rating task does not guarantee better top-K ranking.

## Q4 — Exposure and reranking
| model | factors | norm_mean | pearson_log_pop_norm |
| --- | --- | --- | --- |
| Truncated SVD | 16 | 4.6562 | 0.73481 |
| Truncated SVD | 32 | 5.365 | 0.74998 |
| Implicit ALS | 16 | 0.53262 | 0.91661 |
| Implicit ALS | 32 | 0.7111 | 0.9508 |
| Cornac BPR | 16 | 2.1244 | -0.3581 |
| Cornac BPR | 32 | 2.2906 | -0.36959 |
Factor-norm correlations are diagnostics, not causal evidence of bias. Popularity scaling is a heuristic, not causal IPS. The current ALS affinity uses normalized factors.
![Validation reranking trade-off](rerank_tradeoff.png)

## Statistical evidence
| Model | Comparator | Metric | Difference | 95% low | 95% high |
| --- | --- | --- | --- | --- | --- |
| Both endpoints | Opener only | Recall@100 | 0.008 | -0.0005 | 0.016 |
| Shrunk ItemKNN | Both endpoints | NDCG@10 | 0.0078991 | 0.0049032 | 0.010878 |
| Shrunk ItemKNN + MMR | Shrunk ItemKNN | Artist ILD@5 | 0.028933 | 0.025448 | 0.032542 |
| Shrunk ItemKNN + MMR | Shrunk ItemKNN | NDCG@10 | -0.00010013 | -0.00026572 | 0 |

## Findings and decision log
- Highest observed test NDCG: **Shrunk ItemKNN**, 0.01921. This is descriptive, not a new model selection.
- Highest observed coverage: **Cornac BPR**, 91.08%.
- Inspect paired confidence intervals before interpreting small differences.
- Choose new reranking parameters using validation only; reserve an untouched confirmation cohort.
- Investigate candidate and catalog constraints before escalating ranker complexity.
- Review whether the fixed exposure metric measures the actual displayed top-five bridges.

## Limitations
- 100x storage projections are analytical; 100x score timings are synthetic.
- Scoring kernel timing excludes retrieval, pair decoding, networking and deployment.
- Folding-in is a known-endpoint profile experiment, not a true cold-start evaluation.
- Rerank sweeps use validation only; historical test panel was already inspected.
- No explicit ratings or valid historical exposure propensities exist.
- Original MovieLens lab output and true new-song cold-start are not verified by this run.
