# T15a — Joint bridge retrieval and decoding
Rayyan Pasha · reused validation; ordered historical reconstruction

## Observed path support
| check | count |
| --- | --- |
| queries | 450 |
| queries_with_observed_path | 447 |
| median_observed_paths | 21 |
| max_observed_paths | 347 |
| true_pair_among_observed_paths | 1 |
| observed_path_exact_hit5 | 1 |
| observed_path_exact_hit10 | 1 |
Enumerate training-only observed A→B→C→D paths. If a path is absent, it is not necessarily musically invalid. Path augmentation reserves at most 100 unique candidates per slot and fills the remainder from graph+filtered tags; may displace useful candidates. No hidden labels enter retrieval.
## Candidate pools
| pool | recall500 | both_retrieved | joint_recall | retrieval_p95_ms |
| --- | --- | --- | --- | --- |
| tags | 0.20667 | 42 | 0.093333 | 24.364 |
| pop_tags | 0.25222 | 48 | 0.10667 | 26.34 |
| graph_tags_df3 | 0.26222 | 51 | 0.11333 | 26.452 |
| path_augmented | 0.26222 | 51 | 0.11333 | 26.83 |
## Decoder comparison
| pool | depth | decoder | both_in_depth | exact_hit5_count | exact_hit5 | exact_hit10_count | mrr10 | decode_p95_ms | local_combined_p95_ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| tags | 20 | legacy | 8 | 2 | 0.0044444 | 2 | 0.001 | 0.096721 | 24.444 |
| tags | 100 | independent | 20 | 2 | 0.0044444 | 2 | 0.0011852 | 0.15505 | 24.507 |
| tags | 100 | markov | 20 | 0 | 0 | 0 | 0 | 1.1316 | 25.31 |
| tags | 100 | middle_lift | 20 | 0 | 0 | 0 | 0 | 0.36751 | 24.725 |
| tags | 500 | independent | 42 | 2 | 0.0044444 | 2 | 0.0011852 | 2.5757 | 26.9 |
| tags | 500 | markov | 42 | 0 | 0 | 0 | 0 | 11.249 | 35.293 |
| tags | 500 | middle_lift | 42 | 0 | 0 | 0 | 0 | 5.8088 | 30.019 |
| pop_tags | 20 | legacy | 5 | 0 | 0 | 0 | 0 | 0.079094 | 26.411 |
| pop_tags | 100 | independent | 22 | 0 | 0 | 0 | 0 | 0.14486 | 26.476 |
| pop_tags | 100 | markov | 22 | 0 | 0 | 0 | 0 | 1.5124 | 27.598 |
| pop_tags | 100 | middle_lift | 22 | 0 | 0 | 0 | 0 | 0.55451 | 26.866 |
| pop_tags | 500 | independent | 48 | 0 | 0 | 0 | 0 | 2.5569 | 28.843 |
| pop_tags | 500 | markov | 48 | 0 | 0 | 0 | 0 | 11.986 | 37.925 |
| pop_tags | 500 | middle_lift | 48 | 0 | 0 | 0 | 0 | 6.1233 | 32.333 |
| graph_tags_df3 | 20 | legacy | 6 | 0 | 0 | 0 | 0 | 0.067702 | 26.516 |
| graph_tags_df3 | 100 | independent | 27 | 0 | 0 | 0 | 0 | 0.14292 | 26.586 |
| graph_tags_df3 | 100 | markov | 27 | 1 | 0.0022222 | 1 | 0.0022222 | 1.2397 | 27.474 |
| graph_tags_df3 | 100 | middle_lift | 27 | 0 | 0 | 0 | 0 | 0.42236 | 26.861 |
| graph_tags_df3 | 500 | independent | 51 | 0 | 0 | 0 | 0 | 2.6287 | 28.936 |
| graph_tags_df3 | 500 | markov | 51 | 1 | 0.0022222 | 1 | 0.0022222 | 11.66 | 37.851 |
| graph_tags_df3 | 500 | middle_lift | 51 | 0 | 0 | 0 | 0 | 6.0407 | 32.275 |
| path_augmented | 20 | legacy | 2 | 1 | 0.0022222 | 1 | 0.0022222 | 0.067069 | 26.912 |
| path_augmented | 100 | independent | 26 | 1 | 0.0022222 | 1 | 0.0022222 | 0.14317 | 26.98 |
| path_augmented | 100 | markov | 26 | 1 | 0.0022222 | 1 | 0.0022222 | 1.2639 | 27.883 |
| path_augmented | 100 | middle_lift | 26 | 1 | 0.0022222 | 1 | 0.0022222 | 0.42571 | 27.244 |
| path_augmented | 500 | independent | 51 | 1 | 0.0022222 | 1 | 0.0022222 | 2.6351 | 29.361 |
| path_augmented | 500 | markov | 51 | 1 | 0.0022222 | 1 | 0.0022222 | 11.476 | 37.957 |
| path_augmented | 500 | middle_lift | 51 | 1 | 0.0022222 | 1 | 0.0022222 | 6.0392 | 32.703 |
![Exact recovery](exact_recovery.png)
Independent score is product of reciprocal slot ranks. Markov score is the smoothed three-transition probability product with alpha=5 and training popularity prior. Middle-lift score adds log P(C|B)/P(C) to log rank product. Compare within shared pool/depth; legacy depth20 is a separate historical control. Distinct tracks only.
## Paired differences vs independent decoder
| pool | depth | decoder | hit5_delta_vs_independent | lo | hi |
| --- | --- | --- | --- | --- | --- |
| tags | 100 | independent | 0 | 0 | 0 |
| tags | 100 | markov | -0.0044444 | -0.011111 | 0 |
| tags | 100 | middle_lift | -0.0044444 | -0.011111 | 0 |
| tags | 500 | independent | 0 | 0 | 0 |
| tags | 500 | markov | -0.0044444 | -0.011111 | 0 |
| tags | 500 | middle_lift | -0.0044444 | -0.011111 | 0 |
| pop_tags | 100 | independent | 0 | 0 | 0 |
| pop_tags | 100 | markov | 0 | 0 | 0 |
| pop_tags | 100 | middle_lift | 0 | 0 | 0 |
| pop_tags | 500 | independent | 0 | 0 | 0 |
| pop_tags | 500 | markov | 0 | 0 | 0 |
| pop_tags | 500 | middle_lift | 0 | 0 | 0 |
| graph_tags_df3 | 100 | independent | 0 | 0 | 0 |
| graph_tags_df3 | 100 | markov | 0.0022222 | 0 | 0.0066667 |
| graph_tags_df3 | 100 | middle_lift | 0 | 0 | 0 |
| graph_tags_df3 | 500 | independent | 0 | 0 | 0 |
| graph_tags_df3 | 500 | markov | 0.0022222 | 0 | 0.0066667 |
| graph_tags_df3 | 500 | middle_lift | 0 | 0 | 0 |
| path_augmented | 100 | independent | 0 | 0 | 0 |
| path_augmented | 100 | markov | 0 | 0 | 0 |
| path_augmented | 100 | middle_lift | 0 | 0 | 0 |
| path_augmented | 500 | independent | 0 | 0 | 0 |
| path_augmented | 500 | markov | 0 | 0 | 0 |
| path_augmented | 500 | middle_lift | 0 | 0 | 0 |
All intervals exploratory; local combined timing sums shared channel work and decoder time per query, not deployed wall-clock. Historical exact recovery does not measure coherence or listener satisfaction. No final test, no AWS.
## Gate
If exact hit counts remain negligible, investigate supervised sequential ranking with training-only generated query examples rather than more hand-tuned weights. Preserve strongest simple baseline and freeze evaluation before independent confirmation.
