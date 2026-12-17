# EXP-122 · Same suggestions with less sorting

On the Mac, Balanced now takes **3.576 ms p95** to retrieve two pools. The full-sort baseline took **17.473 ms p95 on the same 200 requests**. Both met 20 ms in this paired run. The previous [28.900 ms observation](REPORT.md#exp-121--where-does-the-time-go) came from another process and 30 browser requests. It remains a miss on that workload. Subtracting it from the new result would confound the change with the different conditions.

[Protocol](../../../docs/studio_retrieval_protocol.md) · [Selection](../../../deployment/studio/selection.py) · [Paired check](../../../deployment/studio/profile_selection.py) · [Browser test](../../../scripts/studio_selection.cjs) · [Rows and source hashes](selection.json)

## Why it works

The model still scores all 85,051 songs. For each gap the previous implementation sorted that whole array for the first 1,000 neural results. It then sorted another full array to fuse those results with directed neighbors. The new selector finds the cutoff score, keeps every higher score, resolves ties by original catalog position and sorts just the survivors. Reciprocal-rank fusion needs only songs returned by at least one channel. The candidate count stays at 100 per gap. No model, training data, rank weights, diversity control or cache policy changed.

## Paired local comparison

December 17, 2026. Protocol at c1ffa2c after a catalog-only prefix amendment, implementation at 76e702c. Apple Silicon, CPython 3.12.16, CPU, single-threaded math, one loaded model. Ten disjoint warmups preceded 200 serial, uncached, label-free requests. The two implementations alternated first position within each group. **200/200** matched exactly on both ordered channels for each gap, both pools and the five displayed pairs, including all paths, link counts, ranks, scores and five additive contributions per song. Full-catalog checks ran outside the timers. No mismatches or dropped trials.

| Clock in ms | Requests | p50 | p95 | p99 |
|---|---:|---:|---:|---:|
| Original retrieval, both endpoints in first 1,000 | 100 | 15.1484 | 17.1269 | 17.9765 |
| Partial selection, same requests | 100 | 2.8038 | 3.4963 | 3.8419 |
| Original retrieval, both endpoints outside first 1,000 | 100 | 15.3685 | 17.4863 | 17.8228 |
| Partial selection, same requests | 100 | 2.9446 | 3.6920 | 3.8942 |
| Original retrieval, pooled | 200 | 15.2727 | 17.4729 | 17.9765 |
| Partial selection, pooled | 200 | 2.8791 | 3.5757 | 3.8553 |
| Original through evidence assembly | 200 | 17.5181 | 20.2144 | 20.6636 |
| Partial selection through evidence assembly | 200 | 4.9876 | 6.1019 | 6.6565 |

Retrieval starts at request entry and includes lock and thread setup, graph reads, neural inference, selection and fusion. The second clock ends after pairing, diversity and evidence assembly, before UI formatting. Median retrieval time saved per pair was **12.4665 ms**, 95% interval **[12.4151, 12.5443]** from 10,000 stratified paired bootstrap samples. Serial measurements on one machine cannot quantify load or machine-to-machine variation. Neither sample reflects a measured user traffic mix.

## Fresh browser exercise

Twenty more distinct Balanced requests from a fresh Chrome profile on a separate loopback process completed without cache hits, external requests, automatic fallback or error. Each displayed five pairs and two explanations for the selected pair. The test used the first autocomplete result for each prefix. An unsupported prefix was identified before measurement and checked separately for empty results.

| Clock in ms | Requests | p50 | p95 | p99 |
|---|---:|---:|---:|---:|
| Retrieval inside the app | 20 | 5.370 | 6.320 | 6.691 |
| Server handler | 20 | 10.645 | 11.821 | 12.472 |
| Click through two animation frame callbacks | 20 | 48.0 | 49.3 | 62.9 |

Nearest ranks. Browser p95 is observation 19 of 20. This measures an opportunity to render, excluding boot, typing and reading. The CPU sample and browser sample use different inputs. The existing Studio functional checks also passed on the new entry point and port 8506. Busy and timeout behavior were tested with controlled workers.

**Decision.** All local adoption conditions passed. Use the new adapter for Balanced only. Other modes and the original demo remain unchanged. The remote OpenSearch profile with a graph snapshot still missed its target. Joint cloud timing, preference and better recovery are separate questions.

Verify without inference from the project root with `.venv/bin/python -m deployment.studio.profile_selection`. CPU rows are original retrieval, original total, partial retrieval and partial total in milliseconds. Row one is from the first 1,000, alternating groups thereafter. Web rows are retrieval, server and browser milliseconds. The receipt contains no endpoint IDs, song names or evaluation labels.
