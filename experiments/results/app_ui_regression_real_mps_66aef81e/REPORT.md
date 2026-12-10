# P2 — Automated Streamlit regression
AppTest executes the actual UI script and simulates widget interactions. No browser rendering, network or cloud tests.

Passed 10/10 cases; scope: real_mps; Streamlit 1.68.0.

| Case | Status | Seconds |
|---|---|---:|
| test_startup_and_empty_search | passed | 0.167 |
| test_same_endpoints_blocked | passed | 0.074 |
| test_generate_neural_and_evidence | passed | 0.251 |
| test_switch_model_and_clear_stale_result | passed | 0.121 |
| test_mmr_and_opener_comparison | passed | 0.099 |
| test_classical_fallback_controls | passed | 0.094 |
| test_no_positive_evidence | passed | 0.090 |
| test_loading_failure | passed | 0.065 |
| test_request_failure_clears_previous_result | passed | 0.089 |
| test_real_catalog_and_neural_ui | passed | 9.680 |

Synthetic tests use real sparse retrieval and deterministic substitute neural scores. The opt-in real case uses the verified actual catalog/model across seven configurations. Only aggregate test evidence is written; raw JUnit XML and failure details stay local. This is functional regression testing, not independent model quality or visual browser verification.
