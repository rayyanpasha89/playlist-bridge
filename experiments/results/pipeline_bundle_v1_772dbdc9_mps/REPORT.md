# P3b — Candidate model bundle and data lineage
| check | value |
| --- | --- |
| catalog_rows | 85051 |
| checks_passed | 14 |
| parity_cases | 60 |
| max_score_error | 0 |
| input_bytes_audited | 2.2082e+09 |
| bundle_bytes | 1.7282e+08 |
| source_integrity_seconds | 0.89834 |
| feature_rebuild_seconds | 7.3758 |
| bundle_write_seconds | 0.90637 |
| bundle_load_seconds | 0.29144 |
| check | passed |
| --- | --- |
| aotm integrity | True |
| msd_metadata integrity | True |
| msd_mapping integrity | True |
| msd_audio_summary integrity | True |
| lastfm integrity | True |
| strict_catalog integrity | True |
| multimodal_catalog integrity | True |
| cold_identity_catalog integrity | True |
| neural_manifest integrity | True |
| Graph export integrity | True |
| Training IDs, counts, degree and tag records | True |
| Sparse feature support and numeric contracts | True |
| Standalone bundle verified without source refit | True |
| 60 candidate/pair parity cases; no served validation labels | True |
Warm behavioral reconstruction and refit of tags from hash-verified multimodal catalog; not a raw MSD/Last.fm join rebuild or SVD/MLP retrain. Verify input hashes, graph files, numeric contracts, private weights, standalone reload and candidate/rank parity. Environment inventory is not a lockfile. No quality scoring, final-test access, UI changes, promotion or cloud. Cold catalog/graph exports audited but not packaged.
