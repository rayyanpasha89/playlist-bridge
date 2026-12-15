# Playlist Bridge · Day 11 data contract

Rayyan Pasha · solo capstone · 15 December 2026

The immutable research pipeline lives in `data_pipeline/`, `retrieval/`, `evaluation/` and `mlops/`. Stage 1 adapters live in [deployment/day11](deployment/day11) because the release guard also covers transitive source files and experiment runners. The [verifier](verify_day11.py) checks the guard against the original freeze commit before loading real data.

## Identities and time

| Relation and grain | Keys and values | Source and exclusions |
|---|---|---|
| Playlist | unique nonnull mix_id, naive ISO timestamp, optional named curator | AOTM chronological 70/15/15 boundaries, all observations for each playlist stay together |
| Position | mix_id and original ordinal, nullable song_id, raw artist/title | Null songs split runs. Adjacent and distance-two links stay inside one run |
| Training window | ordered tuple of four distinct consecutive song IDs | Deduplicate tuples for neural examples. Repeated observed transitions retain counts |
| Warm catalog | unique song_id, one-based behavior_rank, playlist_count, fallback_artist/text | Distinct membership per training playlist. Sort by count descending then song ID ascending. Model and graph indexes are zero-based |
| Identity | optional unique track_id and artist_id foreign key, title, artist_name, release, year | Require unique track agreement between MSD mapping and SQLite. Check HDF5 track/song alignment. Keep ambiguous songs in warm behavior only |
| Tags | track_id, normalized tag, positive weight | Last.fm rowid join, casefold and collapse spaces, max per duplicate. Training-catalog DF ≥3 and log1p weight before TF-IDF |
| Metadata-only | unique song_id, track_id | Strict full MSD identities anti-joined against the training song map, ordered by song ID. Retrospective metadata is available for search |
| Validation | one eligible deduplicated window per sampled source playlist | Original development selection with seed 42 and endpoints in the first 2,500. Missing targets retain the miss sentinel in local evaluation only |

Artist IDs can repeat across songs. Curator names supply an internal row key only. No generated ratings, user attributes, propensity logs or listening events. Acoustic masks and optional metadata are defined in the [multimodal contract](docs/multimodal_data_contract.md).

## Stage 1 search document

The [explicit mapping](experiments/results/day11_stage1_v1/mapping.json) is installed before the first bulk operation. Each NDJSON pair uses the song ID as the action ID. The strict document has these fields.

| Field | Type | Contract |
|---|---|---|
| song_id, track_id, artist_id | keyword | Required song key. Omit unresolved track and artist IDs |
| artist_name, title, release | text with exact keyword subfield | Unicode NFKC and collapsed spaces, observed training fallback for ambiguous rows, omit missing fields |
| tags | text array with exact subfield | Positive descriptors, empty array where unavailable. Lexical search uses all accepted strings. DF3 belongs to the neural and graph inputs |
| year, training_popularity | integer | Positive where present. Cold records omit behavioral counts |
| metadata_available, cold_start, embedding_available | boolean | Strict identity, absent from training, and actual vector present respectively |
| catalog_version, representation_version | keyword | Version of the source catalog and learned projection or metadata-only marker. Scope and stream hash distinguish catalog subsets |
| embedding | knn_vector, 128 floats | Frozen MLP item output, finite and nonzero with original magnitude. Missing on metadata-only items. Query is one slot of the two-endpoint MLP |

## Graph snapshot

Source pb1 has 4 vertex CSVs and 5 edge CSVs. Conversion creates an exclusive private directory. For confirmed team prefix P and fresh run R, vertex IDs are `P_T_R_<row>`, `P_U_R_<row>`, `P_A_R_<digest>`, `P_G_R_<digest>`. Edge IDs are `P_E_R_<label>_<ordinal>`. Each ~from and ~to follows the corresponding vertex conversion. Every entity carries pb_scope = P_R. The CSV column types are String(single) on vertices and String on edges for that property.

| Label | Count | Properties and direction |
|---|---:|---|
| Track | 85,051 | playlist_count Int(single) |
| Artist | 13,126 | hash of strict artist ID |
| Curator | 11,916 | snapshot-local row index |
| Tag | 65,629 | hash of training DF3 tag |
| SELECTED | 541,138 | Curator → Track, playlist membership count |
| NEXT_TRACK | 290,087 | Track → Track, observed next-position count |
| SKIP_TRACK | 149,148 | Track → Track, observed two-position count |
| PERFORMED_BY | 84,758 | Track → Artist, unit edge |
| HAS_TAG | 1,803,185 | Track → Tag, positive Double weight |

Counts and unit weights use Int. The loader receives only the CSV directory. Private manifests, parity cases, job receipts, raw data, model weights and evaluation labels stay outside the loader prefix. [Data audit and verification](docs/day11_data_report.md) · [Deployment procedure](docs/day11_operations.md)
