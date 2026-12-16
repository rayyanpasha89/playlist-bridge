# Playlist Bridge · December 18 defense goal

**Give a playlist creator up to five explainable ways to connect two songs. By December 18, demonstrate where the system succeeds, measure whether it can keep both missing songs through ranking at a fixed budget, and defend the choice of model with reproducible evidence.**

Rayyan Pasha · solo Sprint 6 capstone · revised December 16, 2026

## The decision to make

Can a scorer that considers the two middle songs together retain more complete bridges than scoring each position separately? Keep 100 candidates per position and five displayed alternatives. A song in the wrong position is a miss. A bridge must contain four distinct songs. Report how often the recorded pair appears together in the right order. Only a separate consented listener comparison could establish which alternatives people prefer.

The [validation audit](../experiments/results/quality_v1/REPORT.md) explains why this matters. On 1,000 playlists the experimental model found both songs somewhere in its candidate lists 132 times. It kept both at rank 100 on 72 playlists and displayed the exact pair on two. On a separate [internal training check](../experiments/results/quality_v1/context.json), casting a wider net found 14 additional pairs. At the top-100 cut, six of those playlists kept one song and eight lost both. Preserve the original retrieval budget for the next comparison.

## One bounded research question

1. **Diagnose before fitting.** The saved training results distinguish losing one song from losing both. Check the [earlier pair studies](master_completion_plan.md) for duplicate work. If existing records cannot identify which candidates displaced a target, state that limit. Never reconstruct missing scores from test labels.
2. **Compare on equal terms.** Only pursue a distinct hypothesis. Before scoring, record the method, split, budget, baselines and stopping rule. Use training-only behavior and chronological supervision. Compare independent scoring with one bounded pair-aware selection rule on identical starting candidates, before cutting to 100. Keep the decoder, artist MMR and exclusions fixed. Count unknowns as misses. No injected answers or required three-edge paths.
3. **Decide once.** Primary outcome is the fraction of all playlists with both true songs retained in their respective top 100. Use paired whole-playlist bootstrap intervals with 2,000 draws and seed 42. Seek a 95% interval wholly above zero for the gain, with no observed drop in position Recall@100 or NDCG@10. Show wins, losses, ties, Precision@10, exact ordered Hit@5, cross-artist recovery, artist diversity, tail exposure, coverage and p95 cost. Disclose trade-offs and uncertainty even if this criterion is met.
4. **Stop responsibly.** An inconclusive result closes this comparison. Keep EXP-84 optional. Even a positive training result only warrants a separately registered evaluation. Preserve unused validation sources, the protected panel, warm-v1 and the signed charter. A release change requires independent evidence.

## What Rayyan should be able to show

| Defense question | Evidence and completion condition |
|---|---|
| How did you avoid leakage? | Trace one example through [identity resolution and chronological boundaries](day11_data_report.md). Explain missing segments, training-only features and retrospective tags. |
| Which stage helped? | Use the [tournament](../experiments/results/sprint6_v1/REPORT.md) to show retrieval, Day 13 ranking on the same 90,000 entries, and Stage 3 diversity costs. Keep later research samples and the [protected result](model_card_warm_v1.md) separate. |
| Can I try it? | Rehearse a warm request, a cold or unsupported input, and service failure with the [demo](sprint_demo.md). Show evidence behind one recommendation. Identify which data came from a live service and which came from a snapshot. |
| Does it meet the latency targets? | Preserve the measured misses. Report the 20 ms search target and 150 ms application p95 separately. Live search with a local graph measured 531.06 ms p95. Joint hosting still needs an identified approved host and access route. |
| Can someone reproduce it? | Run the suite and freeze checks after changes. Link protocols, aggregate results, failure analysis and the [Days 1–13 checklist](sprint_readiness.md). Rehearse the [15-minute narrative and eight-minute Q&A](sprint_defense.md). Keep slides deferred. |

The defense can present a well-supported negative result. Record unresolved deployment and listener evidence explicitly. Existing classroom ingestion and parity checks stand. Use scoped read-only demonstrations and an offline fallback. No additional infrastructure, spending, transfers, deletion or publication without explicit approval.
