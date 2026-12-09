# Data foundation and evaluation audit
Rayyan Pasha · training-only raw audit; reused validation cohort

## Raw data identity and sequence checks
| check | count |
| --- | --- |
| all_playlists | 101343 |
| training_playlists | 70940 |
| positions | 1393651 |
| unmatched_positions | 771499 |
| matched_positions | 622152 |
| raw_reconstructed_windows | 81330 |
| provided_segment_windows | 81330 |
| missing_artist | 9079 |
| missing_title | 8650 |
| unique_ids_with_names | 84813 |
| ids_with_multiple_normalized_names | 31437 |
| unique_normalized_name_pairs | 156203 |
| name_pairs_with_multiple_ids | 9430 |
![Mapping missingness](missingness.png)
Multiple normalized names per ID and multiple IDs per name are ambiguity flags, not automatic duplicate matches. Segment mismatch is a diagnostic; inspect the original archive semantics before changing segmentation.

## Retrieval and decoder failure analysis
| depth | queries | both_available | both_retrieved | both_in_decoder | exact_top5 | oracle_bottom_exact_top5 | oracle_first_exact_top5 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 10 | 450 | 245 | 25 | 2 | 0 | 0 | 245 |
| 20 | 450 | 245 | 25 | 5 | 0 | 0 | 245 |
| 50 | 450 | 245 | 25 | 17 | 0 | 0 | 245 |
| 100 | 450 | 245 | 25 | 25 | 0 | 0 | 245 |
![Bridge failure funnel](failure_funnel.png)
Counts use all queries, with oracle counts restricted to both targets available. Oracle injections use hidden labels only for diagnosis and cannot be deployed. Bottom-injection still ranks targets at the end of the decoder input; first-injection supplies an ideal ranking. Neither is model accuracy. This diagnostic uses retrieval ordering only, not the trained ItemKNN ranker.
## Decision gate
Review identity and segment audit before changing preprocessing. Obtain independently keyed MSD/Last.fm metadata. Use the failure funnel to justify candidate, ranker and joint decoder improvements. Do not use the reused validation panel for final confirmation.
