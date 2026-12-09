# Day 8 — Multi-hop graph retrieval
Rayyan Pasha · local sparse validation benchmark

## Hypothesis
Multi-hop and hub-dampened graph signals may recover tracks missed by direct transitions. PPR restart may trade local relevance against discovery.
Catalog 85,051; queries 450; hidden catalog availability 92.89%; up to 500 candidates per position.

## Results
| method | recall | recall_given_available | both_retrieved | pair_recall | tail_hits | tail_positions | isolated_hits | isolated_positions | coverage | mean_candidates_per_position | candidate_novelty_bits | p95_ms | delta_vs_direct_bm25 | ci_low | ci_high |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| opener | 0.20667 | 0.22249 | 29 | 0.064444 | 0 | 179 | 0 | 8 | 0.16491 | 500 | 12 | 1.3115 | 0.015556 | -0.013917 | 0.042222 |
| direct_skip | 0.21444 | 0.23086 | 28 | 0.062222 | 0 | 179 | 0 | 8 | 0.23903 | 500 | 12.189 | 1.5577 | 0.023333 | -0.0028056 | 0.046667 |
| direct_bm25 | 0.19111 | 0.20574 | 42 | 0.093333 | 9 | 179 | 0 | 8 | 0.69798 | 500 | 14.652 | 12.143 | 0 | 0 | 0 |
| common_neighbors | 0.29444 | 0.31699 | 47 | 0.10444 | 0 | 179 | 0 | 8 | 0.0588 | 500 | 12.143 | 7.0996 | 0.10333 | 0.075556 | 0.13333 |
| jaccard | 0.27889 | 0.30024 | 51 | 0.11333 | 1 | 179 | 0 | 8 | 0.19618 | 500 | 13.098 | 7.8038 | 0.087778 | 0.057778 | 0.11889 |
| adamic_adar | 0.29556 | 0.31818 | 51 | 0.11333 | 0 | 179 | 0 | 8 | 0.073615 | 500 | 12.196 | 9.5526 | 0.10444 | 0.073861 | 0.13392 |
| raw_walk | 0.22889 | 0.24641 | 37 | 0.082222 | 0 | 179 | 0 | 8 | 0.27061 | 500 | 12.946 | 10.205 | 0.037778 | 0.011111 | 0.064444 |
| normalized_walk | 0.21444 | 0.23086 | 33 | 0.073333 | 1 | 179 | 0 | 8 | 0.47764 | 500 | 13.941 | 11.142 | 0.023333 | -0.0044444 | 0.05 |
| ppr_0.1 | 0.24778 | 0.26675 | 40 | 0.088889 | 0 | 179 | 0 | 8 | 0.31652 | 500 | 12.759 | 82.241 | 0.056667 | 0.03 | 0.083333 |
| ppr_0.2 | 0.24222 | 0.26077 | 40 | 0.088889 | 1 | 179 | 0 | 8 | 0.37031 | 500 | 13.124 | 81.362 | 0.051111 | 0.025556 | 0.074444 |
| ppr_0.4 | 0.23556 | 0.25359 | 39 | 0.086667 | 1 | 179 | 0 | 8 | 0.41907 | 500 | 13.592 | 58.76 | 0.044444 | 0.018889 | 0.068889 |
| ppr_0.6 | 0.22667 | 0.24402 | 35 | 0.077778 | 3 | 179 | 0 | 8 | 0.43639 | 500 | 13.835 | 45.067 | 0.035556 | 0.01 | 0.062222 |
| ppr_bm25_0.1 | 0.20889 | 0.22488 | 49 | 0.10889 | 9 | 179 | 0 | 8 | 0.70966 | 500 | 15.011 | 91.984 | 0.017778 | 0.0033333 | 0.034444 |
| ppr_bm25_0.2 | 0.20444 | 0.2201 | 46 | 0.10222 | 9 | 179 | 0 | 8 | 0.72235 | 500 | 15.25 | 92.295 | 0.013333 | -0.0033333 | 0.031111 |
| ppr_bm25_0.4 | 0.19111 | 0.20574 | 43 | 0.095556 | 10 | 179 | 0 | 8 | 0.73208 | 500 | 15.455 | 68.659 | 0 | -0.018889 | 0.018889 |
| ppr_bm25_0.6 | 0.18778 | 0.20215 | 42 | 0.093333 | 10 | 179 | 0 | 8 | 0.73529 | 500 | 15.537 | 55.288 | -0.0033333 | -0.023333 | 0.016667 |
| popularity | 0.19444 | 0.20933 | 27 | 0.06 | 0 | 179 | 0 | 8 | 0.0059023 | 500 | 11.82 | 0.5729 | 0.0033333 | -0.027778 | 0.033917 |
| pop_tags_df3 | 0.26111 | 0.2811 | 51 | 0.11333 | 12 | 179 | 0 | 8 | 0.26722 | 500 | 13.508 | 27.219 | 0.07 | 0.044444 | 0.095556 |
| direct_tags_df3 | 0.26222 | 0.2823 | 51 | 0.11333 | 12 | 179 | 0 | 8 | 0.39982 | 500 | 13.926 | 28.084 | 0.071111 | 0.05 | 0.092806 |
| ppr_tags_df3_0.2 | 0.27 | 0.29067 | 56 | 0.12444 | 12 | 179 | 0 | 8 | 0.44126 | 500 | 14.436 | 106.74 | 0.078889 | 0.054444 | 0.10333 |
| ppr_fill_0.2 | 0.24222 | 0.26077 | 40 | 0.088889 | 1 | 179 | 0 | 8 | 0.37031 | 500 | 13.124 | 82.037 | 0.051111 | 0.025556 | 0.074444 |
![Graph tournament](recall.png)
![Restart sweep](restart.png)
Highest observed validation recall: adamic_adar (29.56%). This is descriptive, not held-out confirmation.
## Limitations
- Structural methods and walks return only positive-score candidates and may underfill K. Report mean fill before interpreting comparisons; direct baselines can backfill.
- Bipartite graph CF does not encode playlist direction; directed transition walks do.
- Raw and normalized walks use the same hop schedule; PPR uses 30 iterations maximum with dangling mass returned to the seed.
- Candidate novelty is not displayed-slate novelty. Latency is local and includes per-query scoring of both positions; no AWS measurements.
- Reused validation panel, individual paired intervals, no multiple-comparison correction.
- Neptune ingestion, path explanations, semantic cold start and temporal models remain separate work.
## Full-catalog controls
Weighted DF>=3 tags; fixed PPR restart .2 for fusion and explicit-fill control. Compare against popularity+filtered tags and direct graph+filtered tags at identical K. Paired effects for individual and joint recovery are in control_effects.csv.
| method | baseline | metric | delta | lo | hi |
| --- | --- | --- | --- | --- | --- |
| direct_tags_df3 | pop_tags_df3 | hits | 0.0011111 | -0.013333 | 0.016667 |
| direct_tags_df3 | pop_tags_df3 | joint | 0 | -0.017778 | 0.017778 |
| direct_tags_df3 | direct_tags_df3 | hits | 0 | 0 | 0 |
| direct_tags_df3 | direct_tags_df3 | joint | 0 | 0 | 0 |
| ppr_tags_df3_0.2 | pop_tags_df3 | hits | 0.0088889 | -0.012222 | 0.028889 |
| ppr_tags_df3_0.2 | pop_tags_df3 | joint | 0.011111 | -0.0066667 | 0.028889 |
| ppr_tags_df3_0.2 | direct_tags_df3 | hits | 0.0077778 | -0.0066667 | 0.022222 |
| ppr_tags_df3_0.2 | direct_tags_df3 | joint | 0.011111 | -0.0044444 | 0.026667 |
| ppr_fill_0.2 | pop_tags_df3 | hits | -0.018889 | -0.045556 | 0.0088889 |
| ppr_fill_0.2 | pop_tags_df3 | joint | -0.024444 | -0.051111 | 0.0044444 |
| ppr_fill_0.2 | direct_tags_df3 | hits | -0.02 | -0.043917 | 0.0055556 |
| ppr_fill_0.2 | direct_tags_df3 | joint | -0.024444 | -0.048889 | 0.0022222 |
Tail means training rank >10k; isolated means zero incident direct transition edges. Subgroups overlap. No model selection from tiny isolated denominators.
