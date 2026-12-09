# Full-catalog modality ablation
Rayyan Pasha · reused validation cohort; no final test

Catalog 85,051, 450 queries. All channels use the same candidate universe, max K per slot and endpoint exclusion.
Legacy graph/BM25 reproduces prior scoring including zero-match lexical backfill. Positive lexical and graph variants admit only evidence-bearing candidates. New content channels do not pad with arbitrary tracks; mean fill is reported. Metadata BM25 uses artist/title with original text fallback. Tags use log-weighted TF-IDF cosine; acoustic similarity uses robust log-tempo/loudness distances, with a separate exploratory confidence-weighted pitch/mode challenger. These descriptors do not establish listener-perceived coherence.
## Retrieval metrics
| budget | method | recall | conditional_recall | both_retrieved | pair_recall | unique_hits_vs_legacy | lost_hits_vs_legacy | mean_fill | mean_jaccard_vs_legacy | local_two_slot_p95_ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 100 | popularity | 0.07 | 0.075359 | 4 | 0.0088889 | 49 | 75 | 1 | 0.04414 | 0.52275 |
| 100 | graph | 0.077778 | 0.083732 | 5 | 0.011111 | 10 | 29 | 1 | 0.35014 | 1.4769 |
| 100 | legacy_bm25 | 0.074444 | 0.080144 | 27 | 0.06 | 14 | 36 | 1 | 0.34512 | 8.0883 |
| 100 | legacy_graph_bm25 | 0.098889 | 0.10646 | 21 | 0.046667 | 0 | 0 | 1 | 1 | 10.948 |
| 100 | positive_graph | 0.065556 | 0.070574 | 5 | 0.011111 | 2 | 32 | 0.80909 | 0.39588 | 1.3302 |
| 100 | positive_lexical | 0.074444 | 0.080144 | 27 | 0.06 | 14 | 36 | 0.99924 | 0.34457 | 12.318 |
| 100 | positive_graph_lexical | 0.096667 | 0.10407 | 21 | 0.046667 | 1 | 3 | 1 | 0.9731 | 14.735 |
| 100 | metadata_bm25 | 0.072222 | 0.077751 | 25 | 0.055556 | 13 | 37 | 1 | 0.29858 | 9.1844 |
| 100 | tags | 0.10778 | 0.11603 | 20 | 0.044444 | 49 | 41 | 0.98667 | 0.089017 | 23.876 |
| 100 | audio | 0.0022222 | 0.0023923 | 0 | 0 | 2 | 89 | 0.99778 | 0.00084464 | 12.875 |
| 100 | audio_harmony | 0.0022222 | 0.0023923 | 0 | 0 | 2 | 89 | 0.99778 | 0.00059241 | 14.299 |
| 100 | graph_metadata | 0.10111 | 0.10885 | 23 | 0.051111 | 2 | 0 | 1 | 0.80752 | 11.714 |
| 100 | graph_tags | 0.12556 | 0.13517 | 25 | 0.055556 | 35 | 11 | 1 | 0.40776 | 26.304 |
| 100 | graph_audio | 0.06 | 0.064593 | 4 | 0.0088889 | 1 | 36 | 1 | 0.33018 | 15.497 |
| 100 | graph_metadata_tags | 0.11778 | 0.12679 | 29 | 0.064444 | 28 | 11 | 1 | 0.49334 | 33.807 |
| 100 | graph_metadata_audio | 0.082222 | 0.088517 | 17 | 0.037778 | 1 | 16 | 1 | 0.46313 | 24.626 |
| 100 | graph_metadata_tags_audio | 0.10556 | 0.11364 | 26 | 0.057778 | 27 | 21 | 1 | 0.35996 | 46.696 |
| 100 | content_only | 0.083333 | 0.089713 | 22 | 0.048889 | 23 | 37 | 1 | 0.21358 | 45.302 |
| 500 | popularity | 0.19444 | 0.20933 | 27 | 0.06 | 78 | 75 | 1 | 0.22958 | 0.52257 |
| 500 | graph | 0.21444 | 0.23086 | 28 | 0.062222 | 61 | 40 | 1 | 0.35683 | 1.4768 |
| 500 | legacy_bm25 | 0.096667 | 0.10407 | 31 | 0.068889 | 7 | 92 | 1 | 0.35517 | 8.0882 |
| 500 | legacy_graph_bm25 | 0.19111 | 0.20574 | 42 | 0.093333 | 0 | 0 | 1 | 1 | 11.286 |
| 500 | positive_graph | 0.07 | 0.075359 | 5 | 0.011111 | 0 | 109 | 0.2062 | 0.20261 | 1.3302 |
| 500 | positive_lexical | 0.086667 | 0.093301 | 29 | 0.064444 | 7 | 101 | 0.9739 | 0.33687 | 12.318 |
| 500 | positive_graph_lexical | 0.12556 | 0.13517 | 32 | 0.071111 | 3 | 62 | 0.98577 | 0.53778 | 15.126 |
| 500 | metadata_bm25 | 0.082222 | 0.088517 | 29 | 0.064444 | 3 | 101 | 0.98722 | 0.28169 | 9.1844 |
| 500 | tags | 0.20667 | 0.22249 | 42 | 0.093333 | 98 | 84 | 0.98431 | 0.072821 | 23.876 |
| 500 | audio | 0.015556 | 0.016746 | 0 | 0 | 12 | 170 | 0.99778 | 0.0034019 | 12.875 |
| 500 | audio_harmony | 0.0033333 | 0.0035885 | 0 | 0 | 3 | 172 | 0.99778 | 0.0031825 | 14.299 |
| 500 | graph_metadata | 0.18889 | 0.20335 | 41 | 0.091111 | 1 | 3 | 1 | 0.7745 | 12.117 |
| 500 | graph_tags | 0.25667 | 0.27632 | 50 | 0.11111 | 75 | 16 | 1 | 0.37326 | 26.688 |
| 500 | graph_audio | 0.14333 | 0.15431 | 16 | 0.035556 | 4 | 47 | 1 | 0.33205 | 15.895 |
| 500 | graph_metadata_tags | 0.23778 | 0.25598 | 52 | 0.11556 | 62 | 20 | 1 | 0.49278 | 34.302 |
| 500 | graph_metadata_audio | 0.16222 | 0.17464 | 34 | 0.075556 | 2 | 28 | 1 | 0.44459 | 25.183 |
| 500 | graph_metadata_tags_audio | 0.20667 | 0.22249 | 45 | 0.1 | 50 | 36 | 1 | 0.35163 | 47.353 |
| 500 | content_only | 0.15778 | 0.16986 | 34 | 0.075556 | 55 | 85 | 1 | 0.19986 | 45.929 |
![Recall at 100](recall_k100.png)
![Recall at 500](recall_k500.png)
## Subgroup performance
| budget | method | group | positions | hits | recall |
| --- | --- | --- | --- | --- | --- |
| 100 | popularity | head_10k | 657 | 63 | 0.09589 |
| 100 | popularity | tail_10k | 179 | 0 | 0 |
| 100 | popularity | isolated | 8 | 0 | 0 |
| 100 | graph | head_10k | 657 | 70 | 0.10654 |
| 100 | graph | tail_10k | 179 | 0 | 0 |
| 100 | graph | isolated | 8 | 0 | 0 |
| 100 | legacy_bm25 | head_10k | 657 | 59 | 0.089802 |
| 100 | legacy_bm25 | tail_10k | 179 | 8 | 0.044693 |
| 100 | legacy_bm25 | isolated | 8 | 0 | 0 |
| 100 | legacy_graph_bm25 | head_10k | 657 | 83 | 0.12633 |
| 100 | legacy_graph_bm25 | tail_10k | 179 | 6 | 0.03352 |
| 100 | legacy_graph_bm25 | isolated | 8 | 0 | 0 |
| 100 | positive_graph | head_10k | 657 | 59 | 0.089802 |
| 100 | positive_graph | tail_10k | 179 | 0 | 0 |
| 100 | positive_graph | isolated | 8 | 0 | 0 |
| 100 | positive_lexical | head_10k | 657 | 59 | 0.089802 |
| 100 | positive_lexical | tail_10k | 179 | 8 | 0.044693 |
| 100 | positive_lexical | isolated | 8 | 0 | 0 |
| 100 | positive_graph_lexical | head_10k | 657 | 80 | 0.12177 |
| 100 | positive_graph_lexical | tail_10k | 179 | 7 | 0.039106 |
| 100 | positive_graph_lexical | isolated | 8 | 0 | 0 |
| 100 | metadata_bm25 | head_10k | 657 | 57 | 0.086758 |
| 100 | metadata_bm25 | tail_10k | 179 | 8 | 0.044693 |
| 100 | metadata_bm25 | isolated | 8 | 0 | 0 |
| 100 | tags | head_10k | 657 | 90 | 0.13699 |
| 100 | tags | tail_10k | 179 | 7 | 0.039106 |
| 100 | tags | isolated | 8 | 0 | 0 |
| 100 | audio | head_10k | 657 | 2 | 0.0030441 |
| 100 | audio | tail_10k | 179 | 0 | 0 |
| 100 | audio | isolated | 8 | 0 | 0 |
| 100 | audio_harmony | head_10k | 657 | 2 | 0.0030441 |
| 100 | audio_harmony | tail_10k | 179 | 0 | 0 |
| 100 | audio_harmony | isolated | 8 | 0 | 0 |
| 100 | graph_metadata | head_10k | 657 | 84 | 0.12785 |
| 100 | graph_metadata | tail_10k | 179 | 7 | 0.039106 |
| 100 | graph_metadata | isolated | 8 | 0 | 0 |
| 100 | graph_tags | head_10k | 657 | 108 | 0.16438 |
| 100 | graph_tags | tail_10k | 179 | 5 | 0.027933 |
| 100 | graph_tags | isolated | 8 | 0 | 0 |
| 100 | graph_audio | head_10k | 657 | 54 | 0.082192 |
| 100 | graph_audio | tail_10k | 179 | 0 | 0 |
| 100 | graph_audio | isolated | 8 | 0 | 0 |
| 100 | graph_metadata_tags | head_10k | 657 | 99 | 0.15068 |
| 100 | graph_metadata_tags | tail_10k | 179 | 7 | 0.039106 |
| 100 | graph_metadata_tags | isolated | 8 | 0 | 0 |
| 100 | graph_metadata_audio | head_10k | 657 | 70 | 0.10654 |
| 100 | graph_metadata_audio | tail_10k | 179 | 4 | 0.022346 |
| 100 | graph_metadata_audio | isolated | 8 | 0 | 0 |
| 100 | graph_metadata_tags_audio | head_10k | 657 | 89 | 0.13546 |
| 100 | graph_metadata_tags_audio | tail_10k | 179 | 6 | 0.03352 |
| 100 | graph_metadata_tags_audio | isolated | 8 | 0 | 0 |
| 100 | content_only | head_10k | 657 | 68 | 0.1035 |
| 100 | content_only | tail_10k | 179 | 7 | 0.039106 |
| 100 | content_only | isolated | 8 | 0 | 0 |
| 500 | popularity | head_10k | 657 | 175 | 0.26636 |
| 500 | popularity | tail_10k | 179 | 0 | 0 |
| 500 | popularity | isolated | 8 | 0 | 0 |
| 500 | graph | head_10k | 657 | 193 | 0.29376 |
| 500 | graph | tail_10k | 179 | 0 | 0 |
| 500 | graph | isolated | 8 | 0 | 0 |
| 500 | legacy_bm25 | head_10k | 657 | 77 | 0.1172 |
| 500 | legacy_bm25 | tail_10k | 179 | 10 | 0.055866 |
| 500 | legacy_bm25 | isolated | 8 | 0 | 0 |
| 500 | legacy_graph_bm25 | head_10k | 657 | 163 | 0.2481 |
| 500 | legacy_graph_bm25 | tail_10k | 179 | 9 | 0.050279 |
| 500 | legacy_graph_bm25 | isolated | 8 | 0 | 0 |
| 500 | positive_graph | head_10k | 657 | 63 | 0.09589 |
| 500 | positive_graph | tail_10k | 179 | 0 | 0 |
| 500 | positive_graph | isolated | 8 | 0 | 0 |
| 500 | positive_lexical | head_10k | 657 | 68 | 0.1035 |
| 500 | positive_lexical | tail_10k | 179 | 10 | 0.055866 |
| 500 | positive_lexical | isolated | 8 | 0 | 0 |
| 500 | positive_graph_lexical | head_10k | 657 | 104 | 0.1583 |
| 500 | positive_graph_lexical | tail_10k | 179 | 9 | 0.050279 |
| 500 | positive_graph_lexical | isolated | 8 | 0 | 0 |
| 500 | metadata_bm25 | head_10k | 657 | 65 | 0.098935 |
| 500 | metadata_bm25 | tail_10k | 179 | 9 | 0.050279 |
| 500 | metadata_bm25 | isolated | 8 | 0 | 0 |
| 500 | tags | head_10k | 657 | 168 | 0.25571 |
| 500 | tags | tail_10k | 179 | 18 | 0.10056 |
| 500 | tags | isolated | 8 | 0 | 0 |
| 500 | audio | head_10k | 657 | 9 | 0.013699 |
| 500 | audio | tail_10k | 179 | 5 | 0.027933 |
| 500 | audio | isolated | 8 | 0 | 0 |
| 500 | audio_harmony | head_10k | 657 | 3 | 0.0045662 |
| 500 | audio_harmony | tail_10k | 179 | 0 | 0 |
| 500 | audio_harmony | isolated | 8 | 0 | 0 |
| 500 | graph_metadata | head_10k | 657 | 161 | 0.24505 |
| 500 | graph_metadata | tail_10k | 179 | 9 | 0.050279 |
| 500 | graph_metadata | isolated | 8 | 0 | 0 |
| 500 | graph_tags | head_10k | 657 | 219 | 0.33333 |
| 500 | graph_tags | tail_10k | 179 | 12 | 0.067039 |
| 500 | graph_tags | isolated | 8 | 0 | 0 |
| 500 | graph_audio | head_10k | 657 | 128 | 0.19482 |
| 500 | graph_audio | tail_10k | 179 | 1 | 0.0055866 |
| 500 | graph_audio | isolated | 8 | 0 | 0 |
| 500 | graph_metadata_tags | head_10k | 657 | 200 | 0.30441 |
| 500 | graph_metadata_tags | tail_10k | 179 | 14 | 0.078212 |
| 500 | graph_metadata_tags | isolated | 8 | 0 | 0 |
| 500 | graph_metadata_audio | head_10k | 657 | 137 | 0.20852 |
| 500 | graph_metadata_audio | tail_10k | 179 | 9 | 0.050279 |
| 500 | graph_metadata_audio | isolated | 8 | 0 | 0 |
| 500 | graph_metadata_tags_audio | head_10k | 657 | 173 | 0.26332 |
| 500 | graph_metadata_tags_audio | tail_10k | 179 | 13 | 0.072626 |
| 500 | graph_metadata_tags_audio | isolated | 8 | 0 | 0 |
| 500 | content_only | head_10k | 657 | 127 | 0.1933 |
| 500 | content_only | tail_10k | 179 | 15 | 0.083799 |
| 500 | content_only | isolated | 8 | 0 | 0 |
![Subgroups](subgroup_recall.png)
## Paired query bootstrap versus legacy hybrid
| budget | method | recall_delta_vs_legacy | ci_low | ci_high |
| --- | --- | --- | --- | --- |
| 100 | popularity | -0.028889 | -0.057778 | -0.0033333 |
| 100 | graph | -0.021111 | -0.037778 | -0.0066667 |
| 100 | legacy_bm25 | -0.024444 | -0.041111 | -0.0077778 |
| 100 | legacy_graph_bm25 | 0 | 0 | 0 |
| 100 | positive_graph | -0.033333 | -0.048889 | -0.02 |
| 100 | positive_lexical | -0.024444 | -0.041111 | -0.0077778 |
| 100 | positive_graph_lexical | -0.0022222 | -0.0066667 | 0.0022222 |
| 100 | metadata_bm25 | -0.026667 | -0.043333 | -0.011111 |
| 100 | tags | 0.0088889 | -0.013333 | 0.03 |
| 100 | audio | -0.096667 | -0.12333 | -0.074444 |
| 100 | audio_harmony | -0.096667 | -0.12225 | -0.074444 |
| 100 | graph_metadata | 0.0022222 | 0 | 0.0055556 |
| 100 | graph_tags | 0.026667 | 0.012222 | 0.042222 |
| 100 | graph_audio | -0.038889 | -0.056667 | -0.024444 |
| 100 | graph_metadata_tags | 0.018889 | 0.0044444 | 0.034444 |
| 100 | graph_metadata_audio | -0.016667 | -0.025556 | -0.0088889 |
| 100 | graph_metadata_tags_audio | 0.0066667 | -0.01 | 0.022222 |
| 100 | content_only | -0.015556 | -0.034444 | 0.0022222 |
| 500 | popularity | 0.0033333 | -0.028889 | 0.033333 |
| 500 | graph | 0.023333 | -0.0022222 | 0.046694 |
| 500 | legacy_bm25 | -0.094444 | -0.11781 | -0.072222 |
| 500 | legacy_graph_bm25 | 0 | 0 | 0 |
| 500 | positive_graph | -0.12111 | -0.14556 | -0.097778 |
| 500 | positive_lexical | -0.10444 | -0.12889 | -0.081111 |
| 500 | positive_graph_lexical | -0.065556 | -0.083333 | -0.048889 |
| 500 | metadata_bm25 | -0.10889 | -0.13333 | -0.086667 |
| 500 | tags | 0.015556 | -0.014444 | 0.047778 |
| 500 | audio | -0.17556 | -0.21 | -0.14444 |
| 500 | audio_harmony | -0.18778 | -0.22 | -0.15667 |
| 500 | graph_metadata | -0.0022222 | -0.0066667 | 0.0022222 |
| 500 | graph_tags | 0.065556 | 0.044444 | 0.086667 |
| 500 | graph_audio | -0.047778 | -0.065556 | -0.03 |
| 500 | graph_metadata_tags | 0.046667 | 0.026667 | 0.066667 |
| 500 | graph_metadata_audio | -0.028889 | -0.041111 | -0.016667 |
| 500 | graph_metadata_tags_audio | 0.015556 | -0.0044444 | 0.035583 |
| 500 | content_only | -0.033333 | -0.06 | -0.0066667 |
Intervals are descriptive on repeatedly reused validation queries, not adjusted for multiple comparisons. Conditional recall denominator is all known training targets, not only targets with a given modality. Isolated overlaps with head/tail; report denominators.
## Timing scope
Local p95 of summed per-query channel scoring and maximum-depth sort plus fusion work, measured on shared cached runs; not standalone wall-clock service latency. Build times separate. No AWS or ANN.
## Decision gate
Inspect actual incremental gains, losses, fill and subgroup denominators. Do not select a new channel merely for coverage or complexity. Investigate raw Last.fm rejected-weight reasons and tag noise before freezing final feature policy. All metadata is retrospective; do not claim historically available features.
