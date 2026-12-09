# T16e — Playlist context and Item2Vec-style retrieval
Rayyan Pasha · reused validation only
## Training support
| check | value |
| --- | --- |
| playlist_rows | 68312 |
| playlist_track_nnz | 621027 |
| curator_track_nnz | 541138 |
| matched_positive_pairs_per_model | 446882 |
| local_distinct_pairs | 431645 |
| broad_distinct_pairs | 439974 |
| identical_context_draw_fraction | 0.11088 |
| epochs | 5 |
| seed | 83 |
| torch_version | 2.15.0 |
| item2vec_local_supported_tracks | 69670 |
| item2vec_local_parameters | 10886528 |
| item2vec_playlist_supported_tracks | 75896 |
| item2vec_playlist_parameters | 10886528 |
Playlist membership is unordered; never join sequence edges across gaps. Matched local/broad positives share the same anchor occurrence and sample count. Broad context may include the adjacent track. Singleton anchors and unsupported items cannot learn ID embeddings from this objective. SGNS uses 16 sampled alternatives, context frequency^.75 distribution separately per representation, so comparison changes both context and induced negative distribution. Colliding anchor/positive negatives masked. Not calibrated probabilities or dislikes.
## Retrieval results
| method | budget | recall | joint_count | exact_top5 | exact_top10 | mrr10 | fill | candidate_coverage | local_combined_p95_ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| popularity | 100 | 0.07 | 4 | 0 | 0 | 0 | 1 | 0.0011993 | 0.77642 |
| tags_df3 | 100 | 0.11333 | 24 | 2 | 3 | 0.0012222 | 0.98667 | 0.16828 | 25.375 |
| curator_aa | 100 | 0.12111 | 15 | 1 | 1 | 0.00055556 | 1 | 0.025773 | 7.8634 |
| playlist_aa | 100 | 0.15333 | 26 | 0 | 0 | 0 | 1 | 0.11312 | 7.6242 |
| playlist_common | 100 | 0.15889 | 27 | 0 | 0 | 0 | 1 | 0.086078 | 7.332 |
| item2vec_local | 100 | 0.076667 | 7 | 0 | 0 | 0 | 1 | 0.24489 | 11.757 |
| item2vec_playlist | 100 | 0.063333 | 5 | 0 | 0 | 0 | 1 | 0.25429 | 12.445 |
| popularity_tags | 100 | 0.12667 | 23 | 0 | 0 | 0 | 1 | 0.11122 | 27.009 |
| curator_aa_tags | 100 | 0.15444 | 32 | 0 | 0 | 0 | 1 | 0.11847 | 33.506 |
| playlist_aa_tags | 100 | 0.16111 | 33 | 1 | 2 | 0.00096296 | 1 | 0.15427 | 33.668 |
| item2vec_local_tags | 100 | 0.11111 | 23 | 1 | 1 | 0.0022222 | 1 | 0.24371 | 37.804 |
| item2vec_playlist_tags | 100 | 0.11333 | 25 | 0 | 1 | 0.00024691 | 1 | 0.24639 | 38.46 |
| popularity | 500 | 0.19444 | 27 | 0 | 0 | 0 | 1 | 0.0059023 | 0.72667 |
| tags_df3 | 500 | 0.20333 | 39 | 2 | 3 | 0.0012222 | 0.98431 | 0.37302 | 25.368 |
| curator_aa | 500 | 0.29556 | 51 | 1 | 1 | 0.00055556 | 1 | 0.073615 | 7.8589 |
| playlist_aa | 500 | 0.26222 | 50 | 0 | 0 | 0 | 1 | 0.44015 | 7.6327 |
| playlist_common | 500 | 0.29111 | 60 | 0 | 0 | 0 | 1 | 0.23261 | 7.326 |
| item2vec_local | 500 | 0.17667 | 21 | 0 | 0 | 0 | 1 | 0.47201 | 11.751 |
| item2vec_playlist | 500 | 0.16 | 19 | 0 | 0 | 0 | 1 | 0.4983 | 12.462 |
| popularity_tags | 500 | 0.26111 | 51 | 0 | 0 | 0 | 1 | 0.26722 | 27.415 |
| curator_aa_tags | 500 | 0.30667 | 59 | 0 | 0 | 0 | 1 | 0.28305 | 34.017 |
| playlist_aa_tags | 500 | 0.29 | 59 | 1 | 2 | 0.00096296 | 1 | 0.42058 | 34.274 |
| item2vec_local_tags | 500 | 0.24222 | 45 | 1 | 1 | 0.0022222 | 1 | 0.49561 | 38.344 |
| item2vec_playlist_tags | 500 | 0.23111 | 43 | 0 | 1 | 0.00024691 | 1 | 0.51 | 39.014 |
![Recall](recall.png)
## Learning curves
| model | epoch | sampled_sgns_loss | seconds |
| --- | --- | --- | --- |
| item2vec_local | 1 | 8.1369 | 2.8648 |
| item2vec_local | 2 | 4.6407 | 2.807 |
| item2vec_local | 3 | 3.6045 | 2.7871 |
| item2vec_local | 4 | 2.7968 | 2.7559 |
| item2vec_local | 5 | 2.2099 | 2.7571 |
| item2vec_playlist | 1 | 8.0784 | 2.7389 |
| item2vec_playlist | 2 | 4.6776 | 2.7664 |
| item2vec_playlist | 3 | 3.69 | 2.932 |
| item2vec_playlist | 4 | 2.8923 | 2.8907 |
| item2vec_playlist | 5 | 2.3045 | 3.0319 |
![Training loss](loss.png)
Playlist AA uses playlist degree; curator AA uses curator degree. Embeddings normalized input+context vectors; exact cosine dot product, fixed endpoint weighting, equal candidate budgets and fixed rank-product decoder depth100. Local timing includes shared channel work and max-depth sorting, no deployed latency. Subgroups and paired intervals in CSV; candidate coverage not displayed-slate coverage. Single seed and reused validation; no independent confirmation. No true catalog-unseen retrieval yet, no AWS.
## Gate
Compare broad/local context, AA+tags and simple controls before selecting further neural work. Do not adopt a model on training loss or small exploratory differences alone.
