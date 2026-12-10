# P3d — Data utilization and sequence supervision
| scope | playlists | raw_positions | raw_matched_positions | raw_strict_positions | raw_tagged_positions | provided_segment_positions | playlists_with_window | provided_valid_windows | segment_structure_mismatch_playlists | raw_only_valid_window_occurrences | filtered_only_valid_window_occurrences | raw_window_missing_id | raw_window_valid | raw_window_repeated_id | unique_windows | duplicate_window_occurrences | tracks_with_window | tracks_with_adjacent_edge | edge_supported_not_window | distinct_adjacent_edges | distinct_window_edges | additional_adjacent_edges | duplicate_source_id_records | fully_matched_duplicate_sequence_excess | slot_0_distinct_tracks | slot_1_distinct_tracks | slot_2_distinct_tracks | slot_3_distinct_tracks |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| full_training | 70940 | 1393651 | 622152 | 613454 | 540366 | 622152 | 28417 | 81330 | 0 | 0 | 0 | 1100038 | 81330 | 272 | 80161 | 1169 | 42901 | 69670 | 26769 | 289909 | 149496 | 140413 | 0 | 3 | 26961 | 26951 | 27185 | 27335 |
| prefix | 56752 | 1120975 | 496254 | 489455 | 430495 | 496254 | 22400 | 63762 | 0 | 0 | 0 | 887368 | 63762 | 241 | 62796 | 966 | 36934 | 60861 | 23927 | 229904 | 117453 | 112451 | 0 | 3 | 22881 | 22898 | 23102 | 23287 |
## Catalog support
| scope | rank_band | tracks | strict_metadata | tagged | window_supported | adjacent_supported |
| --- | --- | --- | --- | --- | --- | --- |
| full_training | 1-2500 | 2500 | 2445 | 2248 | 2500 | 2500 |
| full_training | 2501-10000 | 7500 | 7438 | 6658 | 7446 | 7500 |
| full_training | 10001-25000 | 15000 | 14921 | 12829 | 12837 | 14957 |
| full_training | 25001-50000 | 25000 | 24941 | 20102 | 12620 | 22847 |
| full_training | 50001-85051 | 35051 | 35013 | 25769 | 7498 | 21866 |
| prefix | 1-2500 | 2500 | 2447 | 2242 | 2500 | 2500 |
| prefix | 2501-10000 | 7500 | 7449 | 6632 | 7384 | 7500 |
| prefix | 10001-25000 | 15000 | 14916 | 12736 | 11905 | 14892 |
| prefix | 25001-50000 | 25000 | 24955 | 19595 | 9880 | 20553 |
| prefix | 50001-74520 | 24520 | 24487 | 18127 | 5265 | 15416 |
## Training weighting
| method | unique_windows | effective_windows | weight_min | weight_max | weight_p99 |
| --- | --- | --- | --- | --- | --- |
| unique | 62796 | 62796 | 1 | 1 | 1 |
| frequency | 62796 | 61637 | 0.98485 | 5.9091 | 1.9697 |
| curator_playlist_balanced | 62796 | 25420 | 0.02394 | 14.353 | 6.5921 |
## Primary matched auxiliary contrast
| method | baseline | budget | metric | delta | lo | hi |
| --- | --- | --- | --- | --- | --- | --- |
| aux_all_edges | aux_window_edges | 100 | recall | -0.00033333 | -0.0026667 | 0.002 |
## Internal retrieval
| method | budget | queries | recall | joint | ndcg10 | exact10 | artist_ild5 | novelty_bits10 | coverage10 | artist_gini10 | exposed_artists | artist_universe | p95_ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| aa_tags | 100 | 1500 | 0.16733 | 0.066667 | 0.021677 | 0.0046667 | 0.44659 | 12.011 | 0.038875 | 0.98971 | 1052 | 14833 | 27.452 |
| unique_reference | 100 | 1500 | 0.17833 | 0.078 | 0.024368 | 0.004 | 0.38622 | 12.54 | 0.049396 | 0.9862 | 1092 | 14833 | 39.647 |
| frequency | 100 | 1500 | 0.17767 | 0.076667 | 0.02459 | 0.004 | 0.38524 | 12.538 | 0.049101 | 0.98632 | 1078 | 14833 | 39.5 |
| curator_playlist_balanced | 100 | 1500 | 0.17833 | 0.073333 | 0.022999 | 0.004 | 0.40353 | 12.498 | 0.050094 | 0.98614 | 1123 | 14833 | 40.083 |
| aux_window_edges | 100 | 1500 | 0.17833 | 0.076667 | 0.02524 | 0.004 | 0.38611 | 12.546 | 0.049369 | 0.98618 | 1086 | 14833 | 40.022 |
| aux_all_edges | 100 | 1500 | 0.178 | 0.076 | 0.024612 | 0.0033333 | 0.3867 | 12.544 | 0.049101 | 0.98623 | 1078 | 14833 | 39.946 |
| aa_tags | 500 | 1500 | 0.325 | 0.15 | 0.022209 | 0.0046667 | 0.44273 | 11.947 | 0.036702 | 0.9906 | 952 | 14833 | 27.899 |
| unique_reference | 500 | 1500 | 0.34167 | 0.16733 | 0.024907 | 0.004 | 0.37832 | 12.517 | 0.046833 | 0.98682 | 1005 | 14833 | 40.079 |
| frequency | 500 | 1500 | 0.343 | 0.16933 | 0.024987 | 0.004 | 0.37872 | 12.52 | 0.046766 | 0.98683 | 1002 | 14833 | 40.09 |
| curator_playlist_balanced | 500 | 1500 | 0.34467 | 0.172 | 0.023689 | 0.004 | 0.39773 | 12.474 | 0.047437 | 0.98677 | 1038 | 14833 | 40.518 |
| aux_window_edges | 500 | 1500 | 0.34267 | 0.17067 | 0.025515 | 0.004 | 0.37933 | 12.526 | 0.047048 | 0.98671 | 1012 | 14833 | 40.538 |
| aux_all_edges | 500 | 1500 | 0.34367 | 0.17 | 0.02484 | 0.004 | 0.37883 | 12.523 | 0.046981 | 0.98675 | 1018 | 14833 | 40.579 |
![Recall](recall.png)
Audit raw positions versus supplied segments, without altering the reference or repairing gaps. Weight policies normalize total mass across identical unique windows. Anonymous records separate; balanced weight uses inverse unique-window count per playlist and inverse square-root eligible curator activity. Auxiliary controls use equal example counts/weight and main updates; predict observed neighbor with opposite projected anchor zero. All-edge variant includes short segments outside valid four-window supervision. Auxiliary variants cost extra compute relative to reference. Only early original training fitted, later internal training panel reused from ranker experiment, not independent confirmation. Static tags retrospective. No original development or final-test scoring, cloud or promotion.
