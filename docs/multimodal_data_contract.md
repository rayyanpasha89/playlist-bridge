# Multi-modal data contract (candidate v1)

Grain: one row per observed matched training song ID; retain the full 85,051-song behavioral universe. A strict MSD track ID is optional. Identity and behavior are separate: ambiguous MSD track mappings do not invalidate original AOTM song IDs. No fuzzy identity repair.

Source lineage: original AOTM archive, strict MSD metadata/mapping audit, HDF5 summary, Last.fm tags database. Hash sources and output; keep raw/processed data local and ignored. Do not publish full source records without verifying terms.

| Field group | Purpose | Guardrail |
|---|---|---|
| song_id, track_id | join and graph identity | no ordinal interpretation |
| training rank/count, transition degree | behavioral support and diagnostic | training only; popularity bias |
| fallback_artist, fallback_text | baseline for missing strict metadata | raw AOTM names may be ambiguous |
| artist_id, artist_name, title, release | exact metadata for content and graph | retrospective metadata |
| duration, year | descriptive attributes | nonpositive/zero missing per audit |
| artist_familiarity, artist_hotttnesss | diagnostics only by default | retrospective popularity leakage |
| msd_* | selected numeric summary descriptors | validate identity, range, missingness, confidence, variation; no assumed energy/danceability |
| tags_json, tag_count | weighted tag text and coverage | positive weights, normalize duplicate tag strings, never interpret as ratings or exposure propensities |
| strict_metadata, hdf5_matched, has_tags, has_tempo, has_key_mode, has_core_acoustic | modality masks | explicit missingness; no fabricated values |

HDF5 analysis track ID cross-checked against row-aligned metadata song ID; duplicates/disagreements quarantined. Last.fm link rowids checked for orphan associations; source opened read-only. A successful join does not prove correctness of the underlying shared MSD identity or time-of-playlist feature availability.

After the runner: inspect actual coverage, distributions, data quality and tag/descriptor support for graph-isolated and long-tail songs. Freeze only after review. Next controlled comparison should hold cohort and candidate budget constant, compare full-catalog behavioral baseline to individual validated modalities and their fusion. No AWS provisioning until data gate approval.
