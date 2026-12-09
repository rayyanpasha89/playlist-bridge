# Multi-modal catalog — source and feature audit
Rayyan Pasha · retrospective metadata, training behavior catalog

All 85,051 training songs retained; 84,758 have strict MSD metadata. Missing features remain null or explicit empty tag sets.
## Source validation
| HDF5 check | count |
| --- | --- |
| source_rows | 1000000 |
| target_rows | 84758 |
| quarantined_track_ids | 0 |
| accepted_track_ids | 84758 |
| duration_pairs | 84758 |
| duration_difference_gt_1s | 0 |
| Last.fm check | count |
| --- | --- |
| source_track_rows | 505216 |
| source_tag_rows | 522366 |
| source_associations | 8598630 |
| orphan_associations | 0 |
| target_tracks_in_tids | 67606 |
| target_associations | 2279139 |
| invalid_associations | 292129 |
| tracks_with_positive_tags | 67606 |
| normalized_positive_associations | 1986664 |
## Acoustic feature coverage
| field | valid | coverage_full | coverage_strict | distinct_values | min | p01 | median | p99 | max |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| tempo | 84643 | 0.9952 | 0.99864 | 59398 | 10.079 | 60.478 | 122.5 | 216.92 | 272.6 |
| loudness | 84758 | 0.99656 | 1 | 18416 | -53.219 | -24.252 | -8.9625 | -2.9406 | 2.36 |
| key | 84758 | 0.99656 | 1 | 12 | 0 | 0 | 5 | 11 | 11 |
| mode | 84758 | 0.99656 | 1 | 2 | 0 | 0 | 1 | 1 | 1 |
| time_signature | 84715 | 0.99605 | 0.99949 | 5 | 1 | 1 | 4 | 7 | 7 |
| key_confidence | 84758 | 0.99656 | 1 | 1001 | 0 | 0 | 0.481 | 1 | 1 |
| mode_confidence | 84758 | 0.99656 | 1 | 1001 | 0 | 0 | 0.495 | 0.901 | 1 |
| time_signature_confidence | 84758 | 0.99656 | 1 | 1001 | 0 | 0 | 0.51 | 1 | 1 |
| duration | 84758 | 0.99656 | 1 | 16371 | 0.60036 | 63.623 | 223.22 | 608.69 | 2875.7 |
| danceability | 0 | 0 | 0 | 0 | — | — | — | — | — |
| energy | 0 | 0 | 0 | 0 | — | — | — | — | — |
![Audio coverage](audio_coverage.png)
Range checks are sanity checks, not proof of valid acoustic measurements. Zero energy/danceability is conservatively unavailable pending provenance. No imputation, no inferred genre or tempo. Tempo, key and mode are descriptors, not audio embeddings.
## Metadata coverage by graph connectivity and popularity
| group | songs | strict_metadata | hdf5_match | tag_coverage | tempo_coverage | core_acoustic_coverage | median_tags_if_present |
| --- | --- | --- | --- | --- | --- | --- | --- |
| all | 85051 | 0.99656 | 0.99656 | 0.79489 | 0.9952 | 0.9952 | 16 |
| graph_isolated | 15366 | 0.99928 | 0.99928 | 0.72237 | 0.99714 | 0.99714 | 9 |
| graph_connected | 69685 | 0.99595 | 0.99595 | 0.81088 | 0.99478 | 0.99478 | 19 |
| rank_1-2500 | 2500 | 0.978 | 0.978 | 0.8992 | 0.9776 | 0.9776 | 76 |
| rank_2501-10000 | 7500 | 0.99173 | 0.99173 | 0.88773 | 0.99133 | 0.99133 | 57 |
| rank_10001-25000 | 15000 | 0.99473 | 0.99473 | 0.85527 | 0.9936 | 0.9936 | 30 |
| rank_25001-50000 | 25000 | 0.99764 | 0.99764 | 0.80408 | 0.9964 | 0.9964 | 15 |
| rank_50001-85051 | 35051 | 0.99892 | 0.99892 | 0.73519 | 0.99712 | 0.99712 | 9 |
![Coverage across ranks](coverage_by_rank.png)
Hidden validation position support: {'positions': 900, 'strict_metadata': 823, 'has_tags': 756, 'has_tempo': 823, 'has_core_acoustic': 823}. Unseen songs remain outside training catalog.
## Decision gate
Compare actual coverage before choosing retrieval features. Treat tags as noisy user-generated retrospective text; do not use current popularity as historical ground truth. Validate unusual durations/tempo and confidence distributions before adopting features. No models trained and no cloud resources created.
