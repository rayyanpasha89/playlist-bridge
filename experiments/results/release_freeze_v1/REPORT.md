# P6 — release freeze and exposure audit
| check | value |
| --- | --- |
| pilot_validation_eligible | 1585 |
| pilot_test_eligible | 1090 |
| pilot_test_replayed | 1000 |
| pilot_distinct_sources_excluded | 1000 |
| pilot_test_hidden_availability | 0.3875 |
| charter_example_source_matches | 0 |
| selected_queries | 1000 |
| pilot_source_overlap | 0 |
| pilot_window_overlap | 0 |
| earlier_source_overlap | 0 |
| selected_head_endpoint_queries | 17 |
| selected_broad_endpoint_queries | 983 |
| blocked_source_records | 1000 |
| eligible_source_playlists | 3226 |
| scoring_performed | False |
Freeze seed86 MLP+AA+DF3, K100, depth100, MMR .25, no popularity penalty; K500 diagnostic only. Reference selected for reproducibility, not best random seed. Replay exact Day6 sampling against verified historical notebook/source and aggregate counts. Exclude earlier source IDs and recovered pilot test sources/windows; deduplicate chronological raw windows. Sample up to1000 remaining eligible source playlists with known warm endpoints, seed104. Head/broad are post-strata, not equal-quota groups. No evaluation labels published, no model scoring. Historical replay lacks stored per-query hash; unknown undocumented exposures cannot be ruled out. No AWS or automatic promotion.
