# Metadata integration — exact ID audit
Rayyan Pasha · training identifiers; retrospective MSD metadata

## Research question
How much reliable metadata can we add without guessing track identities?
Training IDs: 85,051; exact agreements: 84,758.
| status | distinct_song_ids | training_positions |
| --- | --- | --- |
| exact_agreement | 84758 | 613454 |
| one_to_many | 293 | 8698 |
![Join coverage](join_coverage.png)

## Metadata feature quality
| field | present | rows | coverage |
| --- | --- | --- | --- |
| track_id | 84758 | 84758 | 1 |
| song_id | 84758 | 84758 | 1 |
| artist_id | 84758 | 84758 | 1 |
| artist_name | 84758 | 84758 | 1 |
| title | 84758 | 84758 | 1 |
| release | 84758 | 84758 | 1 |
| duration | 84758 | 84758 | 1 |
| year | 65774 | 84758 | 0.77602 |
| artist_familiarity | 84756 | 84758 | 0.99998 |
| artist_hotttnesss | 84696 | 84758 | 0.99927 |
![Field coverage](feature_coverage.png)
Year zero and nonpositive duration treated as unavailable; familiarity/hotttnesss checked against [0,1]. Valid range does not guarantee measurement quality. The SQLite source does not contain tempo or other acoustic features besides duration.

## Name matching diagnostic
| check | positions |
| --- | --- |
| known_name_positions | 618096 |
| ambiguous | 95409 |
| no_match | 270159 |
| unique_name_match | 252528 |
| agrees_with_existing_id | 242353 |
Unique-name matches agree with existing IDs on 95.97% of the uniquely matched known positions (if any). Existing AOTM IDs are not independently verified ground truth.
| check | positions |
| --- | --- |
| unmatched_positions | 771499 |
| no_match | 756413 |
| unique_candidate | 10852 |
| ambiguous | 4234 |
Do not adopt unmatched candidates automatically: same-title recordings, covers, remasters and alias collisions are possible. No sequences were modified.

## Next decision
Join Last.fm and HDF5 via verified track IDs, inspect coverage, then compare metadata-enhanced retrieval against unchanged baseline using identical cohorts. Source metadata was collected retrospectively; strict historical availability is not established. Exclude popularity/familiarity features from temporal causal claims.
