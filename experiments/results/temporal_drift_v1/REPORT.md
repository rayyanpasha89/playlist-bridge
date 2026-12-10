# P3a — Temporal drift and recency intelligence
Original training only; prefix fit, later internal evaluation.
## Design
| check | value |
| --- | --- |
| original_training_playlists | 70940 |
| prefix_playlists | 56752 |
| internal_late_playlists | 14188 |
| prefix_cutoff | 2004-02-05T23:28:00 |
| original_validation_start | 2004-12-13T14:34:00 |
| prefix_catalog | 74520 |
| eligible_internal_playlists | 1876 |
| sampled_queries | 1000 |
| known_positions | 1893 |
| both_known | 897 |
| known_not_recent_positions | 51 |
| timestamped_source_playlists | 101343 |
| panel_sha256 | 5cc2f08e0913277f59d8759038b97c4edd811452ac8f50300176767bbf662a3b |
| half_life_days | 365 |
| recent_window_days | 365 |
## Annual behavior
| year | playlists | track_memberships | raw_positions | matched_positions | valid_windows | distinct_tracks | newly_observed_tracks | distinct_matched_artist_names | named_curators | distinct_directed_edges | matched_position_fraction | top100_track_membership_share |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1998 | 963 | 7271 | 20215 | 7275 | 798 | 5099 | 5099 | 2231 | 476 | 3226 | 0.35988 | 0.08582 |
| 1999 | 1920 | 19313 | 43593 | 19358 | 2633 | 10278 | 7766 | 3924 | 418 | 9177 | 0.44406 | 0.064671 |
| 2000 | 4288 | 40467 | 90825 | 40549 | 5322 | 18004 | 11204 | 6387 | 890 | 19224 | 0.44645 | 0.054365 |
| 2001 | 9336 | 80590 | 187361 | 80783 | 10389 | 27057 | 14002 | 8776 | 2066 | 37638 | 0.43116 | 0.058605 |
| 2002 | 17003 | 145326 | 335230 | 145607 | 17707 | 40387 | 18671 | 12167 | 3462 | 67135 | 0.43435 | 0.056645 |
| 2003 | 21608 | 188002 | 412745 | 188335 | 24852 | 45451 | 16649 | 13549 | 4916 | 89137 | 0.4563 | 0.057563 |
| 2004 | 15822 | 140058 | 303682 | 140245 | 19629 | 41253 | 11660 | 11599 | 3740 | 67983 | 0.46182 | 0.058183 |
![Annual activity](annual_activity.png)
## Distribution drift
| earlier_year | later_year | track_jsd_bits | artist_jsd_bits | transition_jsd_bits | top1000_track_jaccard | top1000_artist_jaccard |
| --- | --- | --- | --- | --- | --- | --- |
| 1998 | 1999 | 0.57074 | 0.26808 | 0.99843 | 0.21212 | 0.4245 |
| 1999 | 2000 | 0.46169 | 0.21168 | 0.99614 | 0.25707 | 0.53139 |
| 2000 | 2001 | 0.35469 | 0.15787 | 0.99381 | 0.38313 | 0.60514 |
| 2001 | 2002 | 0.27454 | 0.11518 | 0.99172 | 0.48148 | 0.68067 |
| 2002 | 2003 | 0.23955 | 0.096426 | 0.98976 | 0.49589 | 0.69779 |
| 2003 | 2004 | 0.24589 | 0.094856 | 0.99123 | 0.48699 | 0.74064 |
![Annual drift](annual_drift.png)
## Temporal training support
| weighting | nonzero_track_support | directed_edges | skip_edges | total_playlist_weight_before_scaling | effective_playlist_sample_size | global_rescale |
| --- | --- | --- | --- | --- | --- | --- |
| static | 74520 | 230051 | 117504 | 56752 | 56752 | 1 |
| recent365 | 44740 | 86284 | 44389 | 20920 | 20920 | 2.7128 |
| decay365 | 74520 | 230051 | 117504 | 23764 | 41132 | 2.3882 |
## Predeclared primary exploratory contrast
| method | budget | baseline | metric | delta | lo | hi |
| --- | --- | --- | --- | --- | --- | --- |
| graph_decay_both | 100 | graph_static | position | -0.003 | -0.0075 | 0.0015 |
## Retrieval
| method | budget | queries | recall | conditional_recall | joint_count | joint_recall | conditional_joint_recall | candidate_coverage | local_retrieval_p95_ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| pop_static | 100 | 1000 | 0.071 | 0.075013 | 14 | 0.014 | 0.015608 | 0.0013688 | 0.54723 |
| pop_static | 500 | 1000 | 0.197 | 0.20814 | 57 | 0.057 | 0.063545 | 0.0067364 | 0.54723 |
| pop_recent | 100 | 1000 | 0.072 | 0.07607 | 15 | 0.015 | 0.016722 | 0.0013688 | 3.6781 |
| pop_recent | 500 | 1000 | 0.2005 | 0.21183 | 61 | 0.061 | 0.068004 | 0.0067364 | 3.6781 |
| pop_decay | 100 | 1000 | 0.0695 | 0.073428 | 13 | 0.013 | 0.014493 | 0.0013688 | 9.869 |
| pop_decay | 500 | 1000 | 0.203 | 0.21447 | 63 | 0.063 | 0.070234 | 0.0067364 | 9.869 |
| graph_static | 100 | 1000 | 0.0705 | 0.074485 | 7 | 0.007 | 0.0078038 | 0.28692 | 1.4155 |
| graph_static | 500 | 1000 | 0.2115 | 0.22345 | 64 | 0.064 | 0.071349 | 0.3101 | 1.4155 |
| graph_recent_only | 100 | 1000 | 0.073 | 0.077126 | 13 | 0.013 | 0.014493 | 0.17873 | 1.2229 |
| graph_recent_only | 500 | 1000 | 0.205 | 0.21659 | 60 | 0.06 | 0.06689 | 0.17927 | 1.2229 |
| graph_decay_only | 100 | 1000 | 0.0675 | 0.071315 | 6 | 0.006 | 0.006689 | 0.29949 | 1.3131 |
| graph_decay_only | 500 | 1000 | 0.2115 | 0.22345 | 64 | 0.064 | 0.071349 | 0.3101 | 1.3131 |
| graph_prior_decay | 100 | 1000 | 0.0705 | 0.074485 | 8 | 0.008 | 0.0089186 | 0.28713 | 10.283 |
| graph_prior_decay | 500 | 1000 | 0.222 | 0.23455 | 71 | 0.071 | 0.079153 | 0.3101 | 10.283 |
| graph_recent_both | 100 | 1000 | 0.0715 | 0.075541 | 12 | 0.012 | 0.013378 | 0.17866 | 4.2218 |
| graph_recent_both | 500 | 1000 | 0.2095 | 0.22134 | 64 | 0.064 | 0.071349 | 0.17927 | 4.2218 |
| graph_decay_both | 100 | 1000 | 0.0675 | 0.071315 | 7 | 0.007 | 0.0078038 | 0.29949 | 10.332 |
| graph_decay_both | 500 | 1000 | 0.222 | 0.23455 | 71 | 0.071 | 0.079153 | 0.3101 | 10.332 |
![Recall](recall.png)
## K100 subgroups
| method | budget | group | positions | hits | recall |
| --- | --- | --- | --- | --- | --- |
| pop_static | 100 | known | 1893 | 142 | 0.075013 |
| pop_static | 100 | unseen | 107 | 0 | 0 |
| pop_static | 100 | known_recent | 1842 | 142 | 0.07709 |
| pop_static | 100 | known_not_recent | 51 | 0 | 0 |
| pop_static | 100 | known_tail | 395 | 0 | 0 |
| pop_recent | 100 | known | 1893 | 144 | 0.07607 |
| pop_recent | 100 | unseen | 107 | 0 | 0 |
| pop_recent | 100 | known_recent | 1842 | 144 | 0.078176 |
| pop_recent | 100 | known_not_recent | 51 | 0 | 0 |
| pop_recent | 100 | known_tail | 395 | 0 | 0 |
| pop_decay | 100 | known | 1893 | 139 | 0.073428 |
| pop_decay | 100 | unseen | 107 | 0 | 0 |
| pop_decay | 100 | known_recent | 1842 | 139 | 0.075461 |
| pop_decay | 100 | known_not_recent | 51 | 0 | 0 |
| pop_decay | 100 | known_tail | 395 | 0 | 0 |
| graph_static | 100 | known | 1893 | 141 | 0.074485 |
| graph_static | 100 | unseen | 107 | 0 | 0 |
| graph_static | 100 | known_recent | 1842 | 140 | 0.076004 |
| graph_static | 100 | known_not_recent | 51 | 1 | 0.019608 |
| graph_static | 100 | known_tail | 395 | 2 | 0.0050633 |
| graph_recent_only | 100 | known | 1893 | 146 | 0.077126 |
| graph_recent_only | 100 | unseen | 107 | 0 | 0 |
| graph_recent_only | 100 | known_recent | 1842 | 146 | 0.079262 |
| graph_recent_only | 100 | known_not_recent | 51 | 0 | 0 |
| graph_recent_only | 100 | known_tail | 395 | 0 | 0 |
| graph_decay_only | 100 | known | 1893 | 135 | 0.071315 |
| graph_decay_only | 100 | unseen | 107 | 0 | 0 |
| graph_decay_only | 100 | known_recent | 1842 | 134 | 0.072747 |
| graph_decay_only | 100 | known_not_recent | 51 | 1 | 0.019608 |
| graph_decay_only | 100 | known_tail | 395 | 2 | 0.0050633 |
| graph_prior_decay | 100 | known | 1893 | 141 | 0.074485 |
| graph_prior_decay | 100 | unseen | 107 | 0 | 0 |
| graph_prior_decay | 100 | known_recent | 1842 | 140 | 0.076004 |
| graph_prior_decay | 100 | known_not_recent | 51 | 1 | 0.019608 |
| graph_prior_decay | 100 | known_tail | 395 | 2 | 0.0050633 |
| graph_recent_both | 100 | known | 1893 | 143 | 0.075541 |
| graph_recent_both | 100 | unseen | 107 | 0 | 0 |
| graph_recent_both | 100 | known_recent | 1842 | 143 | 0.077633 |
| graph_recent_both | 100 | known_not_recent | 51 | 0 | 0 |
| graph_recent_both | 100 | known_tail | 395 | 0 | 0 |
| graph_decay_both | 100 | known | 1893 | 135 | 0.071315 |
| graph_decay_both | 100 | unseen | 107 | 0 | 0 |
| graph_decay_both | 100 | known_recent | 1842 | 134 | 0.072747 |
| graph_decay_both | 100 | known_not_recent | 51 | 1 | 0.019608 |
| graph_decay_both | 100 | known_tail | 395 | 2 | 0.0050633 |
Calendar-year membership counts are per playlist; artist counts are matched normalized raw names, not canonical artist IDs. First and last calendar years may be partial, and changing observation volume and support affect JSD. Track order uses original segments. Annual summaries cover original training only, including the internal later period; do not feed these diagnostics into fixed recency parameters.
Fit catalog and rank from prefix only. Recent365 includes events within 365 days; decay365 gives half weight after 365 days. Scale edge weights to equal global playlist mass; local support still differs. Prior is separately normalized. Fixed weight policies compare graph-only, prior-only and combined; no future behavior features, no tag/neural effects measured here. Same known head endpoint policy and K; unknown targets misses. Paired query bootstrap intervals exploratory; primary graph_decay_both versus graph_static at K100. Timing includes exact top500 sorting even for K100. No actual music release/listening timestamps. No original validation/test scores, no AWS.
Decision rule: do not adopt temporal weighting solely on drift. Retain static if primary interval includes zero or favors static, unless separately justified and evaluated. No tuning on later internal panel after this run for confirmation claims.
