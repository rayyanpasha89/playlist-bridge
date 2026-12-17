# Playlist Bridge · December 18 defense goal

**Give a playlist creator up to five explainable ways to connect two songs. By December 18, demonstrate where the system succeeds, measure whether it can keep both missing songs through ranking at a fixed budget, and defend the choice of model with reproducible evidence.**

Rayyan Pasha · solo Sprint 6 capstone · revised December 17, 2026

## Local result through EXP-121

[Studio](studio.md) is the working editor. Try the default Balanced pair, inspect **Why these songs?**, then edit and save a mix. Compare Deep search with No repeats to see the choice between repeated favorites and ten different songs. [How it works](http://127.0.0.1:8506/#evidence) connects the data and three stages to their recorded results.

The [final audit](final_stage_audit.md) checks the 14 days of course material. The [new model trials](../experiments/results/quality_v1/final_checks.md) did not justify changing warm-v1. The [browser measurements](../experiments/results/studio_v1/REPORT.md) support a local demonstration. The [business case](studio_value.md) specifies how to test for additional saved mixes once authorized. The software and local checks are complete. Listener outcomes, joint hosting and final assessment remain open.

## December 17 evening · final engineering objective

Ship a usable local playlist builder with real catalog search, named or tag inputs, transparent reasons for both songs, five editable choices, a private save and export path, a popularity fallback and visible failure recovery. Keep the existing Streamlit demonstration operational. Measure the new experience independently. Make a decision about an academic lyrics encoder and a stronger predictor using the [locked comparison](encoder_protocol.md). Preserve the original model, the protected panel and the 1,563 unused validation sources.

The final review needs evidence from data preparation, Stage 1 candidate recall, Stage 2 ranking on the same candidates and Stage 3 visible outcomes, plus operational limits and a measurable business case. Follow the day-specific materials in the instructor folder. Prepare research evidence and working software first. No slides, publication, human collection or further AWS changes in this work.

## Defense recommendation

Start with Studio. Use the frozen reference for held-out results and the experimental bridge ranker for development comparisons. A consented pilot would address the separate question of perceived fit. The preselection question below was closed by EXP-89. Full-pool joint compatibility in EXP-98 also missed its criterion. On 1,322 training checks the original shortlist retained 16 historical answers, the balanced score retained 15 and both displayed three. Keep independent selection.

Use the [dashboard](../experiments/results/quality_v1/defense.html) to explain why stronger song retrieval still rarely reconstructs an ordered pair. In the [artist audit](../experiments/results/quality_v1/artist_audit.json), the challenger improved retrieval even when neither target artist appeared at the endpoints. All 22 correct pairs that survived K100 in that subgroup fell out before MMR. The [blinded pilot](listener_study.md) is ready for supervised rehearsal. It contains no ratings. The [deployment gate](deployment_window_runbook.md#joint-profile-approval-boundary) remains closed pending authorized infrastructure, transfer and cost coverage.

### Final rehearsal evidence

Use the [two-page brief](../output/pdf/Playlist-Bridge-Defense-Brief.pdf) and [complete technical report](technical_report.md). The pooled challenger gained 166 position hits on 4,000 development targets. Both policies still missed every exact pair on the 1,171 different-artist queries. The [second-sample screen check](../experiments/results/quality_v1/visible.html) found an uncertain gain of ten playlists per thousand in at least one visible correctly placed song. This distinction is the reason to request a blinded pilot. The prospective sections below preserve the original decision rules. They are closed.

### December 17 · Added evidence for questions

The [artist and discovery analysis](../experiments/results/quality_v1/discovery.html) puts a limit on a common proposal. Even knowing which recording to pick for the artists already shown would fix at most one of 583 different-artist displays. A separate [cold-track demo](sprint_demo.md#optional-cold-song-demonstration) introduced an artist beyond the three retained songs in 832 of 1,000 cases. This increased variety without recovering a cold target or passing the acoustic check. Keep the core defense and listener study unchanged.

## Original decision question

Can a scorer that considers the two middle songs together retain more complete bridges than scoring each position separately? Keep 100 candidates per position and five displayed alternatives. A song in the wrong position is a miss. A bridge must contain four distinct songs. Report how often the recorded pair appears together in the right order. Only a separate consented listener comparison could establish which alternatives people prefer.

The [validation audit](../experiments/results/quality_v1/REPORT.md) explains why this matters. On 1,000 playlists the experimental model found both songs somewhere in its candidate lists 132 times. It kept both at rank 100 on 72 playlists and displayed the exact pair on two. On a separate [internal training check](../experiments/results/quality_v1/context.json), casting a wider net found 14 additional pairs. At the top-100 cut, six of those playlists kept one song and eight lost both. Preserve the original retrieval budget for the next comparison.

## One bounded research question

1. **Focus on recoverable losses.** With the EXP-88 contextual scorer restricted to the original candidates, 195 of 1,322 playlists had both answers available. At the cut, 96 kept both, 64 kept one and 35 lost both. These training counts describe the opportunity. The saved ledger cannot identify the exact competitor that displaced each song. Keep all 1,322 in the comparison, including the 1,127 with at least one missing candidate.
2. **Compare on equal terms.** Only pursue a distinct hypothesis. Before scoring, record the method, split, budget, baselines and stopping rule. Use training-only behavior and chronological supervision. Compare independent scoring with one bounded pair-aware selection rule on identical starting candidates, before cutting to 100. Keep the decoder, artist MMR and exclusions fixed. Count unknowns as misses. No injected answers or required three-edge paths.
3. **Decide once.** Primary outcome is the fraction of all playlists with both true songs retained in their respective top 100. Use paired whole-playlist bootstrap intervals with 2,000 draws and seed 42. Seek a 95% interval wholly above zero for the gain, with no observed drop in position Recall@100 or NDCG@10. Show wins, losses, ties, Precision@10, exact ordered Hit@5, cross-artist recovery, artist diversity, tail exposure, coverage and p95 cost. Disclose trade-offs and uncertainty even if this criterion is met.
4. **Stop responsibly.** An inconclusive result closes this comparison. Keep EXP-84 optional. Even a positive training result only warrants a separately registered evaluation. Preserve unused validation sources, the protected panel, warm-v1 and the signed charter. A release change requires independent evidence.

### Why this comparison is different

[Observed graph paths](../experiments/results/joint_bridge_full_q450/REPORT.md) existed for 447 of 450 development queries but contained the recorded answer only once. [Learned pair ranking](../experiments/results/pair_ranker_robustness_v1_mps/REPORT.md) reduced NDCG@10 by .00956 on average across three seeds. Keep those negative results.

The proposed change acts **before** the top-100 cut. Test whether a song near that boundary deserves a place because it shares training playlists with several highly ranked songs for the other gap. Exclude self-matches, normalize for popularity and let unsupported songs keep their independent scores. Freeze the boundary range, number of partners, weighting and deterministic tie rule in a protocol before running it. Hold the final pair decoder fixed. Report how many previously complete pairs were displaced as well as how many were rescued. This is a proposed training-only test, with no new result claimed.

## What Rayyan should be able to show

| Defense question | Evidence and completion condition |
|---|---|
| How did you avoid leakage? | Trace one example through [identity resolution and chronological boundaries](day11_data_report.md). Explain missing segments, training-only features and retrospective tags. |
| Which stage helped? | Use the [tournament](../experiments/results/sprint6_v1/REPORT.md) to show retrieval, Day 13 ranking on the same 90,000 entries, and Stage 3 diversity costs. Keep later research samples and the [protected result](model_card_warm_v1.md) separate. |
| Can I try it? | Rehearse a warm request, a cold or unsupported input, and service failure with [Studio](studio.md) and the [earlier demo](sprint_demo.md). Show evidence behind one recommendation. Identify which data came from a live service and which came from a snapshot. |
| Does it meet the latency targets? | Preserve the measured misses. Report the 20 ms search target and 150 ms application p95 separately. Live search with a local graph measured 531.06 ms p95. Joint hosting still needs an identified approved host and access route. |
| Can someone reproduce it? | Run the suite and freeze checks after changes. Link protocols, aggregate results, failure analysis and the [Days 1–14 checklist](sprint_readiness.md). Rehearse the [15-minute narrative and eight-minute Q&A](sprint_defense.md). Keep slides deferred. |

The defense can present a well-supported negative result. Record unresolved deployment and listener evidence explicitly. Existing classroom ingestion and parity checks stand. Use scoped read-only demonstrations and an offline fallback. No additional infrastructure, spending, transfers, deletion or publication without explicit approval.

## Decision recorded December 16

The [locked comparison](pair_retention_protocol.md) finished. The [result](../experiments/results/quality_v1/retention.json) was 96 complete pairs out of 1,322 for both methods, three wins and three losses. Retain independent selection. This closes the training question. The defense still needs to distinguish separate service evidence from a joint deployment and historical recovery from perceived quality.
