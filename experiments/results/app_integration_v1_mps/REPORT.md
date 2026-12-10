# P2 — Local application integration
Shared policy parity, actual channel evidence and local request timing.
| check | value |
| --- | --- |
| catalog_rows | 85051 |
| model_device | mps |
| initial_load_seconds | 8.505 |
| policy_parity_cases | 84 |
| cases_with_five_bridges | 84 |
| warm_requests | 200 |
| invalid_endpoint_cases_rejected | 3 |
| browser_tested | False |
| stage | p50_ms | p95_ms | p99_ms |
| --- | --- | --- | --- |
| retrieval_ms | 41.299 | 45.198 | 46.304 |
| ranking_ms | 0.95083 | 1.0177 | 1.1552 |
| explanation_ms | 0.18252 | 0.20335 | 0.24176 |
| total_ms | 42.783 | 46.699 | 47.847 |
Six deterministic endpoint pairs, each evaluated across all supported policies and budgets; MMR only for neural hybrid. Candidate and displayed pair arrays compared directly with P1 functions. Two hundred warm development endpoint requests with fixed MLP/K100/MMR. No hidden target scores, no browser/network or cloud timing. Manual browser smoke still required.
