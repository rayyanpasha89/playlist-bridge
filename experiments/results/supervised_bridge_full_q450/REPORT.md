# T15b — Chronological supervised ranking
Rayyan Pasha · fixed reused validation cohort

## Split and training support
| check | value |
| --- | --- |
| prefix_playlists | 56752 |
| example_period_playlists | 14188 |
| eligible_example_playlists | 2111 |
| sampled_examples | 1500 |
| prefix_cutoff | 2004-02-05T23:28:00 |
| validation_start | 2004-12-13T14:34:00 |
| prefix_known_tracks | 74520 |
| prefix_edges | 230051 |
| retrieved_training_positive_slots | 806 |
| training_rows | 41106 |
| training_positives | 806 |
| training_negatives | 40300 |
| logistic_fit_seconds | 0.016037 |
| hist_gradient_boosting_fit_seconds | 0.23161 |
| validation_pool_recall500 | 0.26 |
| validation_pool_both | 50 |
Early 80% of original training playlists form fixed behavioral graph/popularity. Late training examples are deduplicated against prefix windows; one window per eligible playlist. Full training catalog and retrospective tags are transductive, not strict as-of data. No validation labels used to fit features or models. Sample negatives from retrieved non-targets only; absence is not dislike. Fit only slots with natural positives; conditional training selection may bias the model.
## Shared candidate pool ranking
| ranker | recall10 | recall100 | mrr10 | both_in_depth100 |
| --- | --- | --- | --- | --- |
| pool_order | 0.031111 | 0.11778 | 0.01191 | 25 |
| logistic | 0.028889 | 0.09 | 0.0095538 | 13 |
| hist_gradient_boosting | 0.02 | 0.11889 | 0.0049885 | 12 |
![Slot ranking](slot_recall.png)
## Ordered pair recovery
| ranker | decoder | exact_hit5_count | exact_hit10_count | pair_mrr10 | local_combined_p95_ms |
| --- | --- | --- | --- | --- | --- |
| pool_order | independent | 0 | 0 | 0 | 39.862 |
| pool_order | middle_edge | 0 | 0 | 0 | 40.088 |
| logistic | independent | 0 | 0 | 0 | 40.216 |
| logistic | middle_edge | 0 | 0 | 0 | 40.542 |
| hist_gradient_boosting | independent | 0 | 0 | 0 | 41.724 |
| hist_gradient_boosting | middle_edge | 0 | 0 | 0 | 41.981 |
## Paired effects
| comparison | metric | delta | lo | hi |
| --- | --- | --- | --- | --- |
| pool_order | slot_recall10 | 0 | 0 | 0 |
| logistic | slot_recall10 | -0.0022222 | -0.015556 | 0.011111 |
| hist_gradient_boosting | slot_recall10 | -0.011111 | -0.025556 | 0.0033333 |
| pool_order/independent | exact_hit5 | 0 | 0 | 0 |
| pool_order/middle_edge | exact_hit5 | 0 | 0 | 0 |
| logistic/independent | exact_hit5 | 0 | 0 | 0 |
| logistic/middle_edge | exact_hit5 | 0 | 0 | 0 |
| hist_gradient_boosting/independent | exact_hit5 | 0 | 0 | 0 |
| hist_gradient_boosting/middle_edge | exact_hit5 | 0 | 0 | 0 |
The independent decoder adds slot ranking scores; learned scores are uncalibrated log odds. Middle-edge challenger adds a fixed .25 log(1+count) from the prefix graph. All pair searches limited to top100 per slot. Compare within this run: earlier full-history pools have more behavioral information. Timing is local and excludes startup. No final test or AWS.
## Decision gate
Require meaningful improvement over same-pool ranker and inspect training support. If retrieval still dominates, prioritize candidate generation using collaborative/sequence signals rather than deeper pair decoding. Freeze before independent confirmation.
