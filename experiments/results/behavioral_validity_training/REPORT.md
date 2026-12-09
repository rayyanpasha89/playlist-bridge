# T16c — Behavioral validity and learnability
Training-only; one paired contrast per eligible playlist.
## Behavioral support
| check | value |
| --- | --- |
| playlists | 70940 |
| matched_positions | 622152 |
| repeat_matched_positions | 1125 |
| windows | 81330 |
| unique_windows | 80161 |
| unique_endpoint_pairs | 79677 |
| endpoint_pairs_with_multiple_distinct_bridges | 462 |
| tracks_in_valid_windows | 42901 |
| tracks_without_valid_window | 42150 |
| curators | 12298 |
| curator_playlist_count_quantiles | [1.0, 1.0, 2.0, 4.0, 22.0, 68.0, 768.0] |
| top_1pct_curator_playlist_share | 0.21053299313494692 |
| matched_contrast_playlists | 44997 |
## Paired feature contrasts
| feature | control | paired_playlists | adjacent_mean | control_mean | delta | lo | hi |
| --- | --- | --- | --- | --- | --- | --- | --- |
| same_artist | same_segment_nonadjacent | 43052 | 0.06462 | 0.059881 | 0.0047385 | 0.0034145 | 0.0062715 |
| same_artist | rank_band_catalog | 43178 | 0.064315 | 0.0013664 | 0.062949 | 0.060795 | 0.065404 |
| tag_cosine | same_segment_nonadjacent | 30025 | 0.094122 | 0.087584 | 0.0065379 | 0.0053694 | 0.0077212 |
| tag_cosine | rank_band_catalog | 29793 | 0.093747 | 0.036839 | 0.056908 | 0.055525 | 0.058304 |
| absolute_log_tempo_ratio | same_segment_nonadjacent | 42984 | 0.28574 | 0.28765 | -0.0019128 | -0.004668 | 0.0006973 |
| absolute_log_tempo_ratio | rank_band_catalog | 43110 | 0.28569 | 0.29551 | -0.0098256 | -0.012424 | -0.0072728 |
| absolute_loudness_difference | same_segment_nonadjacent | 43052 | 3.6978 | 3.7728 | -0.074998 | -0.11377 | -0.037524 |
| absolute_loudness_difference | rank_band_catalog | 43178 | 3.6971 | 4.3451 | -0.64801 | -0.68678 | -0.60867 |
| circular_key_distance_conf_ge_0.5 | same_segment_nonadjacent | 5488 | 2.9462 | 2.9645 | -0.018222 | -0.079273 | 0.05231 |
| circular_key_distance_conf_ge_0.5 | rank_band_catalog | 5289 | 2.9775 | 2.9818 | -0.0043486 | -0.076574 | 0.059208 |
## Temporal support
| year | playlists | windows |
| --- | --- | --- |
| 1998 | 963 | 798 |
| 1999 | 1920 | 2633 |
| 2000 | 4288 | 5322 |
| 2001 | 9336 | 10389 |
| 2002 | 17003 | 17707 |
| 2003 | 21608 | 24852 |
| 2004 | 15822 | 19629 |
Forward adjacent vs a random farther-forward distinct track from the same matched segment, and a random track in the same training popularity-rank band not present in the playlist. Controls are not verified dislikes. Feature-specific common-support counts differ. Negative deltas indicate smaller differences for adjacent tracks; positive tag/artist differences indicate greater similarity. Bootstrap by playlist, unadjusted intervals. Nonadjacent comparison also changes distance and available segment lengths; not a causal effect.
Repeated endpoint pairs can have several observed bridges; this is not a theoretical ceiling. Window support is not equivalent to catalog or graph support. Retrospective tags/audio are not guaranteed historical features. No validation/test labels used in contrasts.
