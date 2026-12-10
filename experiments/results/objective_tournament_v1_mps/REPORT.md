# P5a — Hard-negative mining and order-sensitive learning
Original development only; architecture and frozen feature basis held fixed.
| check | value |
| --- | --- |
| training_windows | 80161 |
| swap_eligible_windows | 80096 |
| observed_endpoint_pairs | 79677 |
| epochs | 10 |
| seed | 86 |
| batch | 512 |
| shared_uniform_pool | 2048 |
| selected_negatives_per_slot | 256 |
| swap_weight | 0.1 |
| catalog_rows | 85051 |
| device | mps |
| reference_replay | True |
## Primary contrast: hard vs uniform 256
| method | baseline | budget | metric | delta | lo | hi |
| --- | --- | --- | --- | --- | --- | --- |
| hard256 | uniform256 | 100 | recall | -0.0055556 | -0.014444 | 0.0033333 |
## Auxiliary swap contrast
| method | baseline | budget | metric | delta | lo | hi |
| --- | --- | --- | --- | --- | --- | --- |
| hard256_swap | hard256 | 100 | ndcg10 | 0.00035001 | -0.0011689 | 0.0019484 |
## Retrieval and ranking
| method | budget | queries | recall | joint | ndcg10 | mrr10 | slot_hit10 | exact1 | exact5 | exact10 | artist_ild5 | novelty_bits10 | coverage10 | artist_gini10 | exposed_artists | artist_universe | p95_ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| aa_tags | 100 | 450 | 0.15444 | 0.071111 | 0.024029 | 0.017495 | 0.045556 | 0 | 0 | 0 | 0.45726 | 12.077 | 0.018589 | 0.99199 | 625 | 16284 | 31.008 |
| reference_full | 100 | 450 | 0.17556 | 0.075556 | 0.025252 | 0.017745 | 0.05 | 0 | 0 | 0 | 0.40659 | 12.605 | 0.025302 | 0.98837 | 738 | 16284 | 44.624 |
| uniform256 | 100 | 450 | 0.17333 | 0.073333 | 0.024355 | 0.016616 | 0.05 | 0 | 0 | 0 | 0.40381 | 12.615 | 0.025079 | 0.98839 | 733 | 16284 | 45.195 |
| hard256 | 100 | 450 | 0.16778 | 0.075556 | 0.023975 | 0.017194 | 0.046667 | 0 | 0 | 0 | 0.42444 | 12.636 | 0.024785 | 0.98859 | 746 | 16284 | 45.191 |
| hard256_swap | 100 | 450 | 0.17 | 0.075556 | 0.024325 | 0.017334 | 0.047778 | 0 | 0 | 0 | 0.42622 | 12.639 | 0.024961 | 0.9885 | 754 | 16284 | 45.106 |
| aa_tags | 500 | 450 | 0.30667 | 0.13111 | 0.025584 | 0.017921 | 0.051111 | 0 | 0 | 0 | 0.44878 | 12.01 | 0.018013 | 0.99256 | 574 | 16284 | 31.457 |
| reference_full | 500 | 450 | 0.33556 | 0.16444 | 0.026132 | 0.017629 | 0.054444 | 0 | 0 | 0 | 0.39641 | 12.578 | 0.024762 | 0.98878 | 705 | 16284 | 45.093 |
| uniform256 | 500 | 450 | 0.33444 | 0.16 | 0.026843 | 0.018171 | 0.055556 | 0 | 0 | 0 | 0.39741 | 12.58 | 0.024703 | 0.98879 | 698 | 16284 | 45.797 |
| hard256 | 500 | 450 | 0.33 | 0.16 | 0.024838 | 0.017609 | 0.048889 | 0 | 0 | 0 | 0.41993 | 12.59 | 0.024044 | 0.98897 | 704 | 16284 | 46.003 |
| hard256_swap | 500 | 450 | 0.33111 | 0.15778 | 0.025301 | 0.017642 | 0.051111 | 0 | 0 | 0 | 0.42148 | 12.594 | 0.024256 | 0.98896 | 710 | 16284 | 45.506 |
![Recall](recall.png)
Reference is the existing 2048 shared uniform + batch-positive full CE snapshot, not newly retrained here. New variants share architecture, initialization seed, batch order, candidate pool, mask, optimizer and number of selected negatives. For each slot mask endpoints, both actual hidden tracks, and known same-endpoint same-slot positives from training. Uniform priority chooses a random shared ordering, hard selects highest current detached logits from the sampled pool, not full-catalog hard negatives. Auxiliary softplus margin compares correct versus swapped slot scores, skips known ambiguous alternatives. Unobserved alternatives may still be valid; no claim of true dislikes. Losses across different objectives or sample sizes are not directly comparable. Pair decoder remains independent rank product, depth100. Compare candidate and signed charter metrics; no final test, no new cohorts, no human coherence claim. Single-seed exploratory; require primary interval and quality trade-off review before multi-seed confirmation. Private candidate snapshots are not promoted.
