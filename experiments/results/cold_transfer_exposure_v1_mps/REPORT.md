# P5c/d — Cold transfer and exposure trade-offs
| check | value |
| --- | --- |
| warm_catalog | 85051 |
| cold_catalog | 9.134e+05 |
| expanded_catalog | 9.9845e+05 |
| cold_tag_supported | 4.1625e+05 |
| tag_basis_cosine_p01 | 1 |
| mapping_fit_items | 53667 |
| mapping_holdout_items | 13416 |
| holdout_cosine_mean | 0.38857 |
| holdout_mean_vector_cosine | 0.2817 |
| preparation_seconds | 9.1029 |
## Primary cold contrast: fused projected vs tag-only, fixed 5% quota K500
| method | budget | baseline | group | delta | lo | hi |
| --- | --- | --- | --- | --- | --- | --- |
| tag_projected_fusion_q5 | 500 | tag_q5 | genuine_unseen | 0 | 0 | 0 |
## Cold retrieval
| method | budget | recall | joint | exact10 | cold_budget_fraction | distinct_cold_candidates | shared_scan_p95_ms |
| --- | --- | --- | --- | --- | --- | --- | --- |
| warm_reference | 100 | 0.17556 | 0.075556 | 0 | 0 | 0 | 45.994 |
| tag_q5 | 100 | 0.17111 | 0.075556 | 0 | 0.049333 | 1839 | 126.43 |
| neural_tag_q5 | 100 | 0.17111 | 0.075556 | 0 | 0.05 | 1757 | 126.4 |
| projected_q5 | 100 | 0.17111 | 0.075556 | 0 | 0.05 | 3213 | 126.4 |
| tag_projected_fusion_q5 | 100 | 0.17111 | 0.075556 | 0 | 0.05 | 2440 | 126.43 |
| tag_q10 | 100 | 0.16889 | 0.077778 | 0 | 0.098667 | 3255 | 126.4 |
| neural_tag_q10 | 100 | 0.16778 | 0.075556 | 0 | 0.1 | 2998 | 126.4 |
| projected_q10 | 100 | 0.16778 | 0.075556 | 0 | 0.1 | 5935 | 126.4 |
| tag_projected_fusion_q10 | 100 | 0.16778 | 0.075556 | 0 | 0.1 | 4407 | 126.39 |
| warm_reference | 500 | 0.33556 | 0.16444 | 0 | 0 | 0 | 46.633 |
| tag_q5 | 500 | 0.33 | 0.16 | 0 | 0.049333 | 6981 | 126.69 |
| neural_tag_q5 | 500 | 0.33 | 0.15778 | 0 | 0.05 | 5971 | 126.67 |
| projected_q5 | 500 | 0.32889 | 0.15778 | 0 | 0.05 | 12981 | 126.64 |
| tag_projected_fusion_q5 | 500 | 0.33 | 0.16 | 0 | 0.05 | 10104 | 126.64 |
| tag_q10 | 500 | 0.32778 | 0.16 | 0 | 0.098667 | 12145 | 126.64 |
| neural_tag_q10 | 500 | 0.32778 | 0.15778 | 0 | 0.1 | 9965 | 126.64 |
| projected_q10 | 500 | 0.32556 | 0.15556 | 0 | 0.1 | 22631 | 126.65 |
| tag_projected_fusion_q10 | 500 | 0.32667 | 0.15778 | 0 | 0.1 | 18258 | 126.65 |
## Cold target support
| method | budget | group | positions | hits | recall |
| --- | --- | --- | --- | --- | --- |
| warm_reference | 100 | warm | 836 | 158 | 0.189 |
| warm_reference | 100 | genuine_unseen | 64 | 0 | 0 |
| warm_reference | 100 | warm_tail | 179 | 9 | 0.050279 |
| tag_q5 | 100 | warm | 836 | 154 | 0.18421 |
| tag_q5 | 100 | genuine_unseen | 64 | 0 | 0 |
| tag_q5 | 100 | warm_tail | 179 | 8 | 0.044693 |
| neural_tag_q5 | 100 | warm | 836 | 154 | 0.18421 |
| neural_tag_q5 | 100 | genuine_unseen | 64 | 0 | 0 |
| neural_tag_q5 | 100 | warm_tail | 179 | 8 | 0.044693 |
| projected_q5 | 100 | warm | 836 | 154 | 0.18421 |
| projected_q5 | 100 | genuine_unseen | 64 | 0 | 0 |
| projected_q5 | 100 | warm_tail | 179 | 8 | 0.044693 |
| tag_projected_fusion_q5 | 100 | warm | 836 | 154 | 0.18421 |
| tag_projected_fusion_q5 | 100 | genuine_unseen | 64 | 0 | 0 |
| tag_projected_fusion_q5 | 100 | warm_tail | 179 | 8 | 0.044693 |
| tag_q10 | 100 | warm | 836 | 151 | 0.18062 |
| tag_q10 | 100 | genuine_unseen | 64 | 1 | 0.015625 |
| tag_q10 | 100 | warm_tail | 179 | 7 | 0.039106 |
| neural_tag_q10 | 100 | warm | 836 | 151 | 0.18062 |
| neural_tag_q10 | 100 | genuine_unseen | 64 | 0 | 0 |
| neural_tag_q10 | 100 | warm_tail | 179 | 7 | 0.039106 |
| projected_q10 | 100 | warm | 836 | 151 | 0.18062 |
| projected_q10 | 100 | genuine_unseen | 64 | 0 | 0 |
| projected_q10 | 100 | warm_tail | 179 | 7 | 0.039106 |
| tag_projected_fusion_q10 | 100 | warm | 836 | 151 | 0.18062 |
| tag_projected_fusion_q10 | 100 | genuine_unseen | 64 | 0 | 0 |
| tag_projected_fusion_q10 | 100 | warm_tail | 179 | 7 | 0.039106 |
| warm_reference | 500 | warm | 836 | 302 | 0.36124 |
| warm_reference | 500 | genuine_unseen | 64 | 0 | 0 |
| warm_reference | 500 | warm_tail | 179 | 12 | 0.067039 |
| tag_q5 | 500 | warm | 836 | 296 | 0.35407 |
| tag_q5 | 500 | genuine_unseen | 64 | 1 | 0.015625 |
| tag_q5 | 500 | warm_tail | 179 | 12 | 0.067039 |
| neural_tag_q5 | 500 | warm | 836 | 296 | 0.35407 |
| neural_tag_q5 | 500 | genuine_unseen | 64 | 1 | 0.015625 |
| neural_tag_q5 | 500 | warm_tail | 179 | 12 | 0.067039 |
| projected_q5 | 500 | warm | 836 | 296 | 0.35407 |
| projected_q5 | 500 | genuine_unseen | 64 | 0 | 0 |
| projected_q5 | 500 | warm_tail | 179 | 12 | 0.067039 |
| tag_projected_fusion_q5 | 500 | warm | 836 | 296 | 0.35407 |
| tag_projected_fusion_q5 | 500 | genuine_unseen | 64 | 1 | 0.015625 |
| tag_projected_fusion_q5 | 500 | warm_tail | 179 | 12 | 0.067039 |
| tag_q10 | 500 | warm | 836 | 293 | 0.35048 |
| tag_q10 | 500 | genuine_unseen | 64 | 2 | 0.03125 |
| tag_q10 | 500 | warm_tail | 179 | 12 | 0.067039 |
| neural_tag_q10 | 500 | warm | 836 | 293 | 0.35048 |
| neural_tag_q10 | 500 | genuine_unseen | 64 | 2 | 0.03125 |
| neural_tag_q10 | 500 | warm_tail | 179 | 12 | 0.067039 |
| projected_q10 | 500 | warm | 836 | 293 | 0.35048 |
| projected_q10 | 500 | genuine_unseen | 64 | 0 | 0 |
| projected_q10 | 500 | warm_tail | 179 | 12 | 0.067039 |
| tag_projected_fusion_q10 | 500 | warm | 836 | 293 | 0.35048 |
| tag_projected_fusion_q10 | 500 | genuine_unseen | 64 | 1 | 0.015625 |
| tag_projected_fusion_q10 | 500 | warm_tail | 179 | 12 | 0.067039 |
## Warm exposure control
| budget | alpha | mmr | recall | joint | ndcg10 | exact10 | artist_ild5 | novelty_bits10 | coverage10 | artist_gini10 | exposed_artists | artist_universe | display_coverage5 | display_artist_gini5 | display_artist_count | display_head_share | p95_ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 100 | 0 | 0 | 0.17556 | 0.075556 | 0.025252 | 0 | 0.40659 | 12.605 | 0.025302 | 0.98837 | 738 | 16284 | 0.011934 | 0.99153 | 404 | 0.91511 | 45.923 |
| 100 | 0 | 0.25 | 0.17556 | 0.075556 | 0.02485 | 0 | 0.5827 | 12.605 | 0.025302 | 0.98837 | 738 | 16284 | 0.011487 | 0.99049 | 463 | 0.92333 | 47.912 |
| 100 | 0.15 | 0 | 0.17556 | 0.075556 | 0.025014 | 0 | 0.40296 | 12.879 | 0.028242 | 0.98681 | 830 | 16284 | 0.012369 | 0.99134 | 420 | 0.90289 | 45.92 |
| 100 | 0.15 | 0.25 | 0.17556 | 0.075556 | 0.024589 | 0 | 0.57719 | 12.879 | 0.028242 | 0.98681 | 830 | 16284 | 0.012063 | 0.99015 | 483 | 0.90933 | 47.713 |
| 100 | 0.35 | 0 | 0.17556 | 0.075556 | 0.021725 | 0 | 0.40363 | 13.573 | 0.034615 | 0.98193 | 1096 | 16284 | 0.013968 | 0.99028 | 486 | 0.84511 | 45.924 |
| 100 | 0.35 | 0.25 | 0.17556 | 0.075556 | 0.021667 | 0 | 0.57352 | 13.573 | 0.034615 | 0.98193 | 1096 | 16284 | 0.014333 | 0.98808 | 594 | 0.82933 | 47.636 |
| 100 | 0.7 | 0 | 0.17556 | 0.075556 | 0.014658 | 0 | 0.4647 | 15.625 | 0.047313 | 0.96278 | 1743 | 16284 | 0.018671 | 0.98258 | 776 | 0.55644 | 45.936 |
| 100 | 0.7 | 0.25 | 0.17556 | 0.075556 | 0.014535 | 0 | 0.64419 | 15.625 | 0.047313 | 0.96278 | 1743 | 16284 | 0.019447 | 0.977 | 960 | 0.51756 | 47.828 |
| 500 | 0 | 0 | 0.33556 | 0.16444 | 0.026132 | 0 | 0.39641 | 12.578 | 0.024762 | 0.98878 | 705 | 16284 | 0.011828 | 0.99161 | 400 | 0.91778 | 46.55 |
| 500 | 0 | 0.25 | 0.33556 | 0.16444 | 0.025333 | 0 | 0.58044 | 12.578 | 0.024762 | 0.98878 | 705 | 16284 | 0.011617 | 0.99051 | 458 | 0.92422 | 48.385 |
| 500 | 0.15 | 0 | 0.33556 | 0.16444 | 0.025098 | 0 | 0.39674 | 12.793 | 0.027078 | 0.98764 | 771 | 16284 | 0.012099 | 0.99147 | 410 | 0.90933 | 46.598 |
| 500 | 0.15 | 0.25 | 0.33556 | 0.16444 | 0.024279 | 0 | 0.57337 | 12.793 | 0.027078 | 0.98764 | 771 | 16284 | 0.011993 | 0.99029 | 469 | 0.914 | 48.341 |
| 500 | 0.35 | 0 | 0.33556 | 0.16444 | 0.022798 | 0 | 0.39178 | 13.364 | 0.032569 | 0.98431 | 966 | 16284 | 0.013662 | 0.99064 | 464 | 0.85911 | 46.591 |
| 500 | 0.35 | 0.25 | 0.33556 | 0.16444 | 0.022187 | 0 | 0.56763 | 13.364 | 0.032569 | 0.98431 | 966 | 16284 | 0.013851 | 0.98883 | 545 | 0.85444 | 48.4 |
| 500 | 0.7 | 0 | 0.33556 | 0.16444 | 0.015401 | 0 | 0.43785 | 15.372 | 0.045749 | 0.9662 | 1658 | 16284 | 0.017919 | 0.98479 | 710 | 0.614 | 46.626 |
| 500 | 0.7 | 0.25 | 0.33556 | 0.16444 | 0.015304 | 0 | 0.62274 | 15.372 | 0.045749 | 0.9662 | 1658 | 16284 | 0.018871 | 0.97922 | 906 | 0.574 | 48.395 |
![Exposure trade-off](exposure_tradeoff.png)
Fit warm tag SVD and verify frozen basis alignment; learn ridge projection from normalized content to collaborative features. Item holdout only for mapping diagnostic, not independent factors; refit on all warm supported items for genuine catalog-unseen inference. Tags retrospective. No admission based on held-out labels. Exact scan over supported cold rows, fixed quotas and same warm reference. Neural tag-only uses zero collaborative half, projected uses learned half. Cold metrics keep all 64 genuinely unseen positions in denominator; no novelty defined for zero-history cold tracks. Intervals for masked subgroups use query-cluster differences with fixed observed support, not a ratio bootstrap. Shared cold timing includes all three scans and is not isolated per-policy latency.
Warm penalties reorder within fixed candidate pools; decoder depth100 means decoder support can change at K500. Alpha and MMR fixed before scoring. Record charter rank-slot exposure and actual top-five displayed artist Gini separately; not IPS or fairness guarantees. No final test, no deployment or promotion. Retain reference unless primary and guardrails support a change.
