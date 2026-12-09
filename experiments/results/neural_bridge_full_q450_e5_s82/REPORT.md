# T16d — Neural endpoint retrieval
Fixed full catalog; reused validation; exploratory single seed
## Training support
| check | value |
| --- | --- |
| unique_windows | 80161 |
| window_supported_tracks | 42901 |
| tag_supported_tracks | 67083 |
| epochs | 5 |
| seed | 82 |
| torch_version | 2.15.0 |
## Model comparison
| method | budget | recall | joint_count | exact_top5 | exact_top10 | mrr10 | fill | local_retrieval_plus_decode_p95_ms | delta_vs_aa | lo | hi |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| neural_id | 100 | 0.033333 | 2 | 0 | 0 | 0 | 1 | 8.6469 | -0.087778 | -0.11333 | -0.063333 |
| neural_id | 500 | 0.14889 | 16 | 0 | 0 | 0 | 1 | 8.6253 | -0.14667 | -0.17556 | -0.11778 |
| neural_hybrid | 100 | 0.097778 | 8 | 0 | 0 | 0 | 1 | 12.895 | -0.023333 | -0.046667 | -0.0022222 |
| neural_hybrid | 500 | 0.25667 | 45 | 0 | 0 | 0 | 1 | 12.891 | -0.038889 | -0.068889 | -0.01 |
| popularity | 100 | 0.07 | 4 | 0 | 0 | 0 | 1 | 0.6146 | -0.051111 | -0.07 | -0.032222 |
| popularity | 500 | 0.19444 | 27 | 0 | 0 | 0 | 1 | 0.61158 | -0.10111 | -0.12889 | -0.074444 |
| tags_df3 | 100 | 0.11333 | 24 | 2 | 3 | 0.0012222 | 0.98667 | 25.548 | -0.0077778 | -0.034444 | 0.02 |
| tags_df3 | 500 | 0.20333 | 39 | 2 | 3 | 0.0012222 | 0.98431 | 25.548 | -0.092222 | -0.12556 | -0.058889 |
| adamic_adar | 100 | 0.12111 | 15 | 1 | 1 | 0.00055556 | 1 | 7.6865 | 0 | 0 | 0 |
| adamic_adar | 500 | 0.29556 | 51 | 1 | 1 | 0.00055556 | 1 | 7.6836 | 0 | 0 | 0 |
| graph_tags_df3 | 100 | 0.12556 | 27 | 0 | 0 | 0 | 1 | 28.586 | 0.0044444 | -0.021111 | 0.030028 |
| graph_tags_df3 | 500 | 0.26222 | 51 | 0 | 0 | 0 | 1 | 28.585 | -0.033333 | -0.063333 | -0.0055278 |
| pop_tags_df3 | 100 | 0.13 | 24 | 0 | 0 | 0 | 1 | 27.677 | 0.0088889 | -0.013333 | 0.032222 |
| pop_tags_df3 | 500 | 0.26111 | 51 | 0 | 0 | 0 | 1 | 27.676 | -0.034444 | -0.063333 | -0.0066667 |
## Training objective
| model | epoch | sampled_train_loss | seconds |
| --- | --- | --- | --- |
| neural_id | 1 | 4.9049 | 0.43693 |
| neural_id | 2 | 4.6693 | 0.41206 |
| neural_id | 3 | 4.4064 | 0.41204 |
| neural_id | 4 | 4.1477 | 0.40868 |
| neural_id | 5 | 3.8152 | 0.41013 |
| neural_hybrid | 1 | 4.3882 | 0.4885 |
| neural_hybrid | 2 | 3.6866 | 0.48476 |
| neural_hybrid | 3 | 3.128 | 0.48122 |
| neural_hybrid | 4 | 2.711 | 0.4856 |
| neural_hybrid | 5 | 2.2721 | 0.48692 |
All distinct valid chronological training windows; endpoints condition two separate query embeddings. Sampled softmax over one positive and up to 256 uniform alternatives, masking all four known window IDs. Sampled classification loss not full-catalog likelihood. ID-only restricts to window-supported IDs; hybrid includes tag-supported items using fixed 64D truncated-SVD tags. Not a transformer or fully joint likelihood. All methods use same full universe and max K, except evidence-only methods may underfill; report fill. Equal rank-product decoder depth100. Timing includes exact score scan and top500 sorting even at K100; no AWS/ANN claims. Unseen catalog targets remain misses; window-unseen is not true cold start. Paired effects and subgroup support in CSV. No final test.
