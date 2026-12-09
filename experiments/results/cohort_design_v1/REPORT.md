# T16f — Validation cohort composition
No model scoring. Original panel replay verified.

| cohort | queries | positions | known_positions | both_known | tail_positions | isolated_known_positions | window_unsupported_known_positions | same_endpoint_artist | different_endpoint_artist | unknown_artist_or_unseen |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| original_head | 450 | 900 | 836 | 390 | 179 | 8 | 42 | 64 | 722 | 114 |
| additional_head | 600 | 1200 | 1096 | 507 | 277 | 19 | 80 | 79 | 937 | 184 |
| additional_broad | 600 | 1200 | 990 | 410 | 376 | 24 | 106 | 87 | 856 | 257 |
Additional head excludes all original source playlists; additional broad requires at least one endpoint outside top2500 and excludes source playlists selected by either head cohort. Global raw-window dedup against training and earlier validation windows. At most one selected case per playlist. Known tail is rank >10k; isolated means zero incident direct transitions. Artist masks need both endpoints and target known artist IDs.
Same validation period, not independent test or random population sample. Other historical pilot exposures are not proven absent. No true catalog-unseen retrieval universe yet. Private encoded queries stay under ignored data/processed. Freeze primary comparisons before scoring.
