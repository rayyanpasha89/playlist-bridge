# Compute backend benchmark
Synthetic workload; no recommendation quality claims.
| device | dense_adam_examples_per_second | training_seconds_20_steps | last_training_loss | batch64_score_p50_ms | batch64_score_p95_ms | max_abs_score_error_vs_cpu | mps_driver_allocated_bytes_after_work |
| --- | --- | --- | --- | --- | --- | --- | --- |
| cpu | 1.8261e+05 | 0.056075 | 5.5493 | 0.65948 | 0.69154 | 0 | — |
| mps | 1.96e+05 | 0.052245 | 5.5493 | 0.90581 | 0.95755 | 0 | 1.0871e+09 |
Same initialization, inputs and dense Adam training objective on CPU and MPS. Five warm-up updates, 20 timed steps; 64-query full-catalog matrix multiplication, three warmups and 20 synchronized measurements. Scoring parity checked within tolerance; timing excludes host transfer and ranking. Memory is driver allocation at measurement, not peak. No claim of full GPU utilization. Actual sparse CPU model may be faster.
