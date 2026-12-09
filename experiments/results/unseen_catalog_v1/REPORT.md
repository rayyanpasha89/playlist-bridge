# T16j — Genuine unseen-item catalog audit
Rayyan Pasha · original development cohort only
## Independent universe
| check | count |
| --- | --- |
| mapping_rows | 1000000 |
| strict_metadata_song_ids | 998160 |
| strict_training_song_ids | 84758 |
| metadata_only_song_ids | 913402 |
| training_catalog | 85051 |
| expanded_catalog | 998453 |
| development_queries | 450 |
| hidden_positions | 900 |
| unseen_positions | 64 |
| distinct_unseen_targets | 62 |
| unseen_positions_strict_metadata | 63 |
| unseen_positions_positive_tags | 55 |
| distinct_unseen_strict_metadata | 61 |
| distinct_unseen_positive_tags | 53 |
## Availability ceilings
| eligibility | positions | total_positions | position_fraction | both_available | queries | joint_fraction |
| --- | --- | --- | --- | --- | --- | --- |
| behavioral | 836 | 900 | 0.92889 | 390 | 450 | 0.86667 |
| expanded_strict | 899 | 900 | 0.99889 | 449 | 450 | 0.99778 |
| expanded_positive_tag_target_support | 891 | 900 | 0.99 | 441 | 450 | 0.98 |
Full metadata source singleton track-ID agreement, independent of validation targets. Original behavioral universe retained; metadata-only ID catalog stored privately. Original raw panel replay exactly matches encoded panel. Only after catalog construction were original unseen target identities inspected for strict agreement and positive tags.
The positive-tag row is a target-support diagnostic, not a proposed retrieval universe or measured recall. No candidate admission based on targets, no model scoring, no name repair. Tags not yet filtered against training vocabulary for unseen tracks; positive tags do not guarantee useful overlap. Metadata is retrospective and historical availability unproven. Full expanded retrieval and calibration pending. No new cohort/test scoring or AWS.
