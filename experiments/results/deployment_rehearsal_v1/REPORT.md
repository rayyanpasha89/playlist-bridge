# P9a — Local deployment rehearsal
| device | load_ms | http_p50_ms | http_p95_ms | http_p99_ms | compute_p95_ms | four_client_p95_ms | four_client_rps | underfilled | fill |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| cpu | 333.6 | 38.457 | 44.842 | 47.148 | 44.316 | 165.05 | 26.285 | 0 | 1 |
| mps | 752 | 42.905 | 49.972 | 51.221 | 49.416 | 187.91 | 23.765 | 0 | 1 |
| check | value |
| --- | --- |
| queries_per_device | 200 |
| cpu_mps_candidate_order_matches | 200 |
| cpu_mps_display_order_matches | 200 |
| display_pair_jaccard_mean | 1.0 |
| max_neural_score_abs_error_24_queries | 4.172325134277344e-07 |
| exact_cross_device_parity | True |
| synthetic_lifecycle | {'synthetic_activation': True, 'synthetic_rollback': True, 'corrupt_candidate_rejected': True} |
| cloud_tested | False |
| protected_panel_scored | False |
Fixed frozen release; CPU and MPS on same Mac. 24 direct/HTTP parity cases and nine invalid requests per device, 200 warm sequential loopback requests per device, four-client/40-request contention probe on serial reference server. Cross-device exact candidate order and displayed order compared; mismatch blocks a claim of exact portable parity. No protected labels read or scored. Synthetic pointer rollback is not rollback between two trained models. Loopback timings exclude cloud/network distance and are not the deployed charter latency. Reference server is loopback-only, unauthenticated and not production-hardened. No AWS provision/upload.
