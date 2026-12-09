# Data-quality gate — coverage and topology
Rayyan Pasha · training-only EDA and fixed validation cohort

## Catalog exclusion versus unseen tracks
| catalog | queries | position_availability | both_available | one_available | neither_available |
| --- | --- | --- | --- | --- | --- |
| 2500 | 450 | 0.45222 | 99 | 209 | 142 |
| 5000 | 450 | 0.59333 | 164 | 206 | 80 |
| 10000 | 450 | 0.73 | 245 | 167 | 38 |
| 25000 | 450 | 0.85222 | 332 | 103 | 15 |
| 50000 | 450 | 0.90111 | 369 | 73 | 8 |
| 85051 | 450 | 0.92889 | 390 | 56 | 4 |
![Availability ceiling](availability.png)
Hidden positions: {'within_10k': 657, 'strict_metadata_available': 823, 'training_tail_outside_10k': 179, 'unseen_in_training': 64}. Unseen refers to absence from all training matched segments; it does not mean new to the global music catalog.
## Identity missingness strata
| artist_frequency_band | positions | unmatched | strict_metadata | artist_name_groups | unmatched_rate | strict_metadata_rate |
| --- | --- | --- | --- | --- | --- | --- |
| 101-1000 | 512533 | 240322 | 269695 | 1853 | 0.46889 | 0.5262 |
| 0-1 | 84197 | 76186 | 7969 | 84197 | 0.90485 | 0.094647 |
| 21-100 | 211222 | 126685 | 84368 | 4866 | 0.59977 | 0.39943 |
| 1001+ | 385850 | 173683 | 206319 | 188 | 0.45013 | 0.53471 |
| 2-5 | 83086 | 70517 | 12530 | 30139 | 0.84872 | 0.15081 |
| 6-20 | 107684 | 78848 | 28789 | 10416 | 0.73222 | 0.26735 |
| missing_artist | 9079 | 5258 | 3784 | 1 | 0.57914 | 0.41679 |
![Artist-name missingness](artist_missingness.png)
| playlist_length_band | playlists | playlists_with_valid_window | positions | unmatched | strict_metadata | unmatched_rate | strict_metadata_rate |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 21-50 | 27422 | 11936 | 690610 | 396866 | 290297 | 0.57466 | 0.42035 |
| 11-20 | 40008 | 15916 | 673097 | 356797 | 311263 | 0.53008 | 0.46243 |
| 6-10 | 2254 | 467 | 19707 | 11224 | 8322 | 0.56954 | 0.42229 |
| 0-5 | 1133 | 27 | 3222 | 2088 | 1106 | 0.64804 | 0.34327 |
| 51-100 | 123 | 71 | 7015 | 4524 | 2466 | 0.6449 | 0.35153 |
Usable-window playlist counts: {'playlists': 70940, 'playlists_with_valid_window': 28417, 'valid_windows': 81330}. Raw normalized artist names are imperfect groups, not verified artist IDs.
## Metadata coverage by training popularity
| rank_range | songs | strict_metadata | coverage | min_playlist_frequency | max_playlist_frequency |
| --- | --- | --- | --- | --- | --- |
| 1-2500 | 2500 | 2445 | 0.978 | 46 | 651 |
| 2501-5000 | 2500 | 2480 | 0.992 | 26 | 46 |
| 5001-10000 | 5000 | 4958 | 0.9916 | 13 | 26 |
| 10001-25000 | 15000 | 14921 | 0.99473 | 4 | 13 |
| 25001-50000 | 25000 | 24941 | 0.99764 | 2 | 4 |
| 50001-85051 | 35051 | 35013 | 0.99892 | 1 | 2 |
## Graph topology
| catalog | edges | isolated | zero_outdegree | zero_indegree | weak_components | largest_weak_fraction | strong_components | largest_strong_fraction | degree_p50 | degree_p95 | degree_p99 | max_degree | top_1pct_degree_share |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 2500 | 54915 | 0 | 1 | 0 | 1 | 1 | 2 | 0.9996 | 33 | 110 | 177.03 | 328 | 0.051261 |
| 5000 | 94586 | 0 | 2 | 0 | 1 | 1 | 3 | 0.9996 | 26 | 102 | 184 | 414 | 0.063038 |
| 10000 | 145949 | 0 | 20 | 35 | 1 | 1 | 56 | 0.9945 | 18 | 92 | 181.01 | 488 | 0.081823 |
| 25000 | 218342 | 181 | 1050 | 982 | 183 | 0.99268 | 1935 | 0.9226 | 8 | 64 | 142 | 556 | 0.11989 |
| 50000 | 264314 | 3093 | 8231 | 8259 | 3275 | 0.93058 | 14729 | 0.70524 | 4 | 44 | 113 | 577 | 0.16475 |
| 85051 | 290087 | 15366 | 27789 | 27725 | 17131 | 0.77208 | 44603 | 0.47537 | 2 | 29 | 88 | 583 | 0.21357 |
![Graph connectivity](connectivity.png)
A weak component ignores direction; a strong component requires directed reachability in both directions. Top-degree share is a structural concentration measure, not recommendation exposure.
## Data readiness
| file | present | bytes |
| --- | --- | --- |
| msd_summary_file.h5 | True | 316104481 |
| lastfm_tags.db | True | 594083840 |
- File presence is not integrity or schema validation. Last.fm and HDF5 remain unverified until separately inspected.
- No repaired identities, retrained models, final test results or AWS operations. Use coverage ceilings and topology to decide whether to expand the candidate universe and add metadata-only candidates.
