# T17b — Serving snapshot and ordered-pair ranking
Local development only; no final test or deployment.
| check | value |
| --- | --- |
| catalog_rows | 85051 |
| training_windows | 80161 |
| retrieval_recall500 | 0.33556 |
| joint500 | 74 |
| snapshot_roundtrip | True |
| synthetic_endpoint_smoke_passed | 4 |
| device | mps |
| seed | 86 |
| optimizer | AdamW |
| method | queries | both_in_decoder_pool | exact_top5 | exact_top10 | pair_mrr10 | discounted_slot_match_rate | pair_latent_ild | novelty_bits | displayed_catalog_coverage | exposure_gini_all_catalog | local_combined_p95_ms |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| independent100 | 450 | 36 | 0 | 0 | 0 | 0.0073319 | 0.28074 | 12.347 | 0.016331 | 0.99329 | 44.982 |
| independent500 | 450 | 74 | 0 | 0 | 0 | 0.0073319 | 0.28074 | 12.347 | 0.016331 | 0.99329 | 47.077 |
| middle100 | 450 | 36 | 0 | 0 | 0 | 0.0076616 | 0.27272 | 12.386 | 0.016179 | 0.99321 | 45.145 |
| middle500 | 450 | 74 | 0 | 0 | 0 | 0.0076616 | 0.27272 | 12.386 | 0.016179 | 0.99321 | 52.944 |
| middle100_mmr | 450 | 36 | 0 | 0 | 0 | 0.0077966 | 0.2791 | 12.371 | 0.01612 | 0.99327 | 45.42 |
| case | left_candidates | right_candidates | valid_bridges |
| --- | --- | --- | --- |
| 1 | 500 | 500 | 5 |
| 2 | 500 | 500 | 5 |
| 3 | 500 | 500 | 5 |
| 4 | 500 | 500 | 5 |
Rebuilt MLP+AA+tags, private checksum-verified serving snapshot. Independent rank product vs directed learned middle similarity (weight2), depth100/500, fixed MMR penalty .25 on top100 pair shortlist. Directed middle training uses all valid windows and sampled alternatives; no validation fitting. Pair recovery, normalized discounted slot matches (not NDCG), latent pair ILD, catalog-wide exposure Gini, novelty and local combined timings. Gini includes zero-exposure tracks. No listener coherence claims. Smoke cases are deterministic catalog-index endpoints, not UI/browser testing. No new cohort or test scores. Snapshot remains private.
