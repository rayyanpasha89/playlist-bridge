# T16l — Warm/cold quota comparison
Exact sparse scores; no target-dependent catalog admission.
| check | value |
| --- | --- |
| warm_catalog | 85051 |
| metadata_only_catalog | 9.134e+05 |
| expanded_catalog | 9.9845e+05 |
| training_vocabulary | 65629 |
| cold_tracks_with_training_vocab_tags | 4.1625e+05 |
| cold_tag_nnz | 4.6739e+06 |
| index_preparation_seconds | 7.3471 |
| cpu_threads | 8 |
| method | budget | recall | joint_count | exact_top5 | exact_top10 | fill | cold_slot_fraction_of_budget | distinct_candidates | metadata_only_distinct_candidates | local_combined_p95_ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| warm_tags | 100 | 0.11333 | 24 | 2 | 3 | 0.98667 | 0 | 14312 | 0 | 24.392 |
| expanded_tags | 100 | 0.075556 | 19 | 0 | 0 | 0.98667 | 0.63522 | 22913 | 15744 | 97.125 |
| warm_aa_tags | 100 | 0.15444 | 32 | 0 | 0 | 1 | 0 | 10076 | 0 | 31.328 |
| expanded_aa_tags | 100 | 0.13333 | 27 | 0 | 0 | 1 | 0.29884 | 14447 | 8825 | 104.12 |
| quota_5 | 100 | 0.15333 | 32 | 0 | 0 | 1 | 0.049333 | 11591 | 1839 | 104.12 |
| quota_10 | 100 | 0.15 | 33 | 0 | 0 | 1 | 0.098667 | 12689 | 3255 | 104.11 |
| quota_20 | 100 | 0.14222 | 31 | 0 | 0 | 1 | 0.19733 | 14574 | 5840 | 104.12 |
| warm_tags | 500 | 0.20333 | 39 | 2 | 3 | 0.98431 | 0 | 31726 | 0 | 24.336 |
| expanded_tags | 500 | 0.13556 | 28 | 0 | 0 | 0.98667 | 0.70934 | 65995 | 50567 | 97.128 |
| warm_aa_tags | 500 | 0.30667 | 59 | 0 | 0 | 1 | 0 | 24074 | 0 | 31.999 |
| expanded_aa_tags | 500 | 0.27333 | 58 | 0 | 0 | 1 | 0.3415 | 44172 | 31088 | 104.77 |
| quota_5 | 500 | 0.30444 | 57 | 0 | 0 | 1 | 0.049333 | 30449 | 6981 | 104.85 |
| quota_10 | 500 | 0.29778 | 58 | 0 | 0 | 1 | 0.098667 | 35037 | 12145 | 104.85 |
| quota_20 | 500 | 0.28556 | 57 | 0 | 0 | 1 | 0.19733 | 41567 | 19996 | 104.84 |
| method | budget | group | positions | hits | recall |
| --- | --- | --- | --- | --- | --- |
| warm_tags | 100 | training_known | 836 | 102 | 0.12201 |
| warm_tags | 100 | genuine_unseen | 64 | 0 | 0 |
| warm_tags | 100 | newly_eligible | 63 | 0 | 0 |
| warm_tags | 100 | warm_tail | 179 | 6 | 0.03352 |
| expanded_tags | 100 | training_known | 836 | 66 | 0.078947 |
| expanded_tags | 100 | genuine_unseen | 64 | 2 | 0.03125 |
| expanded_tags | 100 | newly_eligible | 63 | 2 | 0.031746 |
| expanded_tags | 100 | warm_tail | 179 | 5 | 0.027933 |
| warm_aa_tags | 100 | training_known | 836 | 139 | 0.16627 |
| warm_aa_tags | 100 | genuine_unseen | 64 | 0 | 0 |
| warm_aa_tags | 100 | newly_eligible | 63 | 0 | 0 |
| warm_aa_tags | 100 | warm_tail | 179 | 5 | 0.027933 |
| expanded_aa_tags | 100 | training_known | 836 | 119 | 0.14234 |
| expanded_aa_tags | 100 | genuine_unseen | 64 | 1 | 0.015625 |
| expanded_aa_tags | 100 | newly_eligible | 63 | 1 | 0.015873 |
| expanded_aa_tags | 100 | warm_tail | 179 | 2 | 0.011173 |
| quota_5 | 100 | training_known | 836 | 138 | 0.16507 |
| quota_5 | 100 | genuine_unseen | 64 | 0 | 0 |
| quota_5 | 100 | newly_eligible | 63 | 0 | 0 |
| quota_5 | 100 | warm_tail | 179 | 5 | 0.027933 |
| quota_10 | 100 | training_known | 836 | 134 | 0.16029 |
| quota_10 | 100 | genuine_unseen | 64 | 1 | 0.015625 |
| quota_10 | 100 | newly_eligible | 63 | 1 | 0.015873 |
| quota_10 | 100 | warm_tail | 179 | 5 | 0.027933 |
| quota_20 | 100 | training_known | 836 | 127 | 0.15191 |
| quota_20 | 100 | genuine_unseen | 64 | 1 | 0.015625 |
| quota_20 | 100 | newly_eligible | 63 | 1 | 0.015873 |
| quota_20 | 100 | warm_tail | 179 | 5 | 0.027933 |
| warm_tags | 500 | training_known | 836 | 183 | 0.2189 |
| warm_tags | 500 | genuine_unseen | 64 | 0 | 0 |
| warm_tags | 500 | newly_eligible | 63 | 0 | 0 |
| warm_tags | 500 | warm_tail | 179 | 18 | 0.10056 |
| expanded_tags | 500 | training_known | 836 | 116 | 0.13876 |
| expanded_tags | 500 | genuine_unseen | 64 | 6 | 0.09375 |
| expanded_tags | 500 | newly_eligible | 63 | 6 | 0.095238 |
| expanded_tags | 500 | warm_tail | 179 | 11 | 0.061453 |
| warm_aa_tags | 500 | training_known | 836 | 276 | 0.33014 |
| warm_aa_tags | 500 | genuine_unseen | 64 | 0 | 0 |
| warm_aa_tags | 500 | newly_eligible | 63 | 0 | 0 |
| warm_aa_tags | 500 | warm_tail | 179 | 12 | 0.067039 |
| expanded_aa_tags | 500 | training_known | 836 | 242 | 0.28947 |
| expanded_aa_tags | 500 | genuine_unseen | 64 | 4 | 0.0625 |
| expanded_aa_tags | 500 | newly_eligible | 63 | 4 | 0.063492 |
| expanded_aa_tags | 500 | warm_tail | 179 | 5 | 0.027933 |
| quota_5 | 500 | training_known | 836 | 273 | 0.32656 |
| quota_5 | 500 | genuine_unseen | 64 | 1 | 0.015625 |
| quota_5 | 500 | newly_eligible | 63 | 1 | 0.015873 |
| quota_5 | 500 | warm_tail | 179 | 12 | 0.067039 |
| quota_10 | 500 | training_known | 836 | 266 | 0.31818 |
| quota_10 | 500 | genuine_unseen | 64 | 2 | 0.03125 |
| quota_10 | 500 | newly_eligible | 63 | 2 | 0.031746 |
| quota_10 | 500 | warm_tail | 179 | 12 | 0.067039 |
| quota_20 | 500 | training_known | 836 | 254 | 0.30383 |
| quota_20 | 500 | genuine_unseen | 64 | 3 | 0.046875 |
| quota_20 | 500 | newly_eligible | 63 | 3 | 0.047619 |
| quota_20 | 500 | warm_tail | 179 | 10 | 0.055866 |
Training-only DF>=3 vocabulary and IDF, positive normalized weights. Cold candidates require positive overlap; unsupported rows remain in universe but cannot get positive tag scores. AA uses existing behavioral graph only. Rank fusion at equal K, fixed endpoint weights, same decoder. Warm baseline replay checked. Same retrospective development cohort; not genuine historical metadata availability or final test. CPU sparse operations; no cloud uploads. Separate cold rank uses exact tag similarity; warm rank uses original AA+tags. Fixed 5/10/20% reserved cold quota, fill shortfalls from available other channel, evenly interleave preserving within-channel order; no added candidates beyond K. Timing includes shared expanded merge work even where unnecessary. Paired intervals for quotas versus warm AA+tags are exploratory, not confirmation. No neural cold extension yet.
