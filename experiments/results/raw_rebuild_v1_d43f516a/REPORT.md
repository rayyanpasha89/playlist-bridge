# P3c — Isolated raw preprocessing reproducibility
| check | value |
| --- | --- |
| raw_sources_verified | 5 |
| catalog_hash_matches | 3 |
| matrix_fingerprint_matches | 4 |
| catalog_rows | 85051 |
| cold_catalog_rows | 9.134e+05 |
| wall_seconds | 53.275 |
| stages_passed | 6 |
| stage | seconds | status |
| --- | --- | --- |
| raw_source_integrity | 0.8031 | passed |
| strict_identity_rebuild | 19.688 | passed |
| multimodal_rebuild | 21.46 | passed |
| independent_cold_catalog_rebuild | 4.4073 | passed |
| feature_fingerprint_replay | 1.7367 | passed |
| raw_source_integrity_after_rebuild | 0.66836 | passed |
Re-execute original strict and multimodal joins in an isolated working directory; rebuild the independent cold identity catalog; compare byte-level catalog hashes and four semantic sparse fingerprints against P3b. Existing private artifacts untouched. Same observed package versions and platform required, not a portable dependency lock. Legacy multimodal audit replays existing development metadata coverage, no new model scores or final evaluation. No model retraining, AWS or deployment.
