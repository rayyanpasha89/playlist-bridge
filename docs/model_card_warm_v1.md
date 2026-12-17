# Model card — Playlist Bridge warm v1

Owner: Rayyan Pasha. Evaluation reviewed December 10, 2026. Status: frozen research release candidate, evaluated locally; **not a production approval**. Release configuration: [release_v1.json](../configs/release_v1.json). [Final evidence](https://github.com/rayyanpasha89/playlist-bridge/tree/e853943963833a5bbe407983f2fc00c65bb76dea/experiments/results/protected_evaluation_v1_mps).

## Intended use and architecture
Given two distinct known song endpoints A and D, suggest up to five ordered A-B-C-D alternatives using historical curator patterns. AOTM supplies playlist interactions and order, MSD strict identities and metadata, and retrospective Last.fm tags provide semantic features. No audio playback, real-time listening logs, explicit ratings, or verified subjective preferences. Warm serving supports 85,051 tracks; the separate 913,402 metadata-only catalog is not part of the frozen warm release.

Training: 70,940 playlists before 2004-12-13T14:34:00; 80,161 unique four-track windows. Strict identity resolution, no missing-ID gap bridging, train-only behavior, DF>=3 weighted TF-IDF, 64D collaborative plus 64D tag SVD, normalized 128D features. MLP with two endpoint-conditioned slots, sampled cross-entropy, seed86, 10 epochs, batch512. Adamic–Adar, tag similarity and neural retrieval fused by RRF. K100 per slot, depth100 independent rank product, artist MMR .25, no popularity penalty. K500 is diagnostic, not release default. Frozen candidate chosen for reproducibility, not best observed random seed.

### Serving clarification · 15 December 2026

The learned item layer uses a normalization denominator floor of 1e−12. Exactly 260 of 85,051 output rows have norms below .99999. Preserve these finite nonzero magnitudes and the endpoint-specific queries when exporting the MLP channel. [Development analysis](../experiments/results/day11_stage1_v1/norms.json) found exact inner-product parity on CPU. Cosine changed rankings. ANN remains experimental. No weights, release policy or protected results changed.

### Scope of the editor · 17 December 2026

[Studio](studio.md) reuses some warm-v1 components. Its default local search, blend and optional eight-source ranker have different policies. The [lyrics, playlist and neural trials](../experiments/results/quality_v1/final_checks.md) used training or development evidence only. Neither their scores nor [Studio browser timings](../experiments/results/studio_v1/REPORT.md) update the frozen outcomes or the unmeasured EC2 criterion. No lyrics, playlist walks or newer ranker were added to warm-v1.

## Evidence lineage
- Exact raw-source rebuild: five source checks, three catalog hashes and four sparse fingerprints on same local environment.
- Warm bundle: 14 checks,60 candidate/pair reload parity cases, zero score error; 172.82 MB; no raw source needed by loader.
- Frozen bundle manifest SHA-256: 1d1519ca09532820d672e6e68cf864e8e23aff8dd6c87da46f1582b950db27c3.
- Later panel SHA-256: 2afa08a821f204e4bd32027d1ce1a17e8bb14065ea401f44b17b1526a3692137.
- Final evaluation freeze manifest SHA-256: 0f4d2b3427007569244fa332eca2307af35eb451f23040784cdc0a95cbdce2b4.
- [Freeze audit](../experiments/results/release_freeze_v1/REPORT.md). 1000 reconstructed earlier pilot source IDs excluded; sample1000 of3226 remaining eligible source playlists dated from 2006-08-09T01:30:00. Only17 both-head endpoint queries; 983 broader endpoints. Zero reconstructed pilot and earlier source overlaps. Historical original per-query exposure hash unavailable; undocumented exposure cannot be ruled out. No external independent dataset, retrospective metadata, no post-evaluation parameter tuning.

## Frozen outcomes
| Metric | K100 | K500 (diagnostic) |
|---|---:|---:|
| Position candidate recall | 9.95% | 20.45% |
| Conditional known-target recall | 13.38% | 27.51% |
| Both targets in candidate pools | 33/1000 | 91/1000 |
| Position NDCG@10 | .013184 | .013855 |
| Position MRR@10 | .008486 | .008967 |
| Exact ordered pair in top5 | 0/1000 | 0/1000 |
| Exact ordered pair in top10 | 1/1000 | 1/1000 |
| Artist-set Jaccard ILD@5 | .629433 | .626017 |
| Rank-slot catalog coverage@10 | 7.218% | 6.964% |
| Rank-slot artist exposure Gini | .965871 | .967558 |
| Novelty (training self-information bits) | 13.6906 | 13.6317 |
| Local retrieval/decoding/rerank p95 | 45.558 ms | 46.342 ms |

All 1000 queries returned five alternatives, but none recovered the exact historical pair in those five. Candidate recall counts positions; NDCG and MRR average distinct per-slot ranks derived from the full ordered pair list. Coverage/Gini measure those ranks, not actual UI impressions. Historical exact recovery is a narrow proxy; no listening-quality or user-satisfaction assessment.

At K100: 199/2000 positions hit, 149/906 known head/mid, 50/581 known tail, 0/513 genuinely warm-catalog-unseen. At K500: 409/2000, 312/906 head/mid,97/581 tail,0/513 unseen. 1487/2000 known-target availability ceiling (74.35%); unseen targets are misses by design. Earlier expanded cold experiments did not justify promotion. Do not describe 998,453 as serving universe.

Paired query bootstrap 95% intervals: K100 recall gain vs opener +6.90pp [5.45,8.30]; vs AA+tags +.85pp [.15,1.60]; K500 +2.25pp [1.25,3.30] vs AA+tags. K100 NDCG vs opener +.007875 [.003729,.012145]; vs AA+tags +.002073 [-.000760,.005041]. MMR vs no MMR ILD +.171383 [.162133,.180617]; NDCG -.000174 [-.000496,.000131]; rank-slot Gini unchanged. Intervals conditional on this cohort, not external evidence or multiple-comparison-adjusted claims.

## Acceptance ledger
4 of 6 measured signed relative targets met: recall +.069 vs .05; coverage .07218 vs .05 over1000; ILD +.17138 vs .05; NDCG loss .000174 <=.01. Missed: NDCG improvement vs stronger simple (opener) .007875 <.01; Gini reduction0 <.02. Deployed 200-request EC2 p95 <150ms not measured. Aspirational absolute recall/NDCG/exposure goals from earlier email are not met; reconcile separately with instructor, not silently replaced. Local performance is not deployed latency. Stronger AA+tags comparator remains separate from charter simple baseline.

## Limits and release conditions
Very low absolute ordered recovery, weak long-tail/cold performance, concentrated exposure, limited historical identity matching, retrospective tags, possible preference drift, no external/music-coherence validation, no real interaction propensities. Unobserved recommendations are not necessarily bad or dislikes. No causal fairness, IPS, novelty-of-method, or state-of-the-art claim. Research prototype only, not a production recommender.

Do not use final outcomes to retune this release. For future improvements, version a new protocol and use a new independent cohort. Deployment week: confirm licenses, cloud access, educational credits and explicit bounded approval; validate remote data/feature/ranking parity, benchmark actual network/compute, log aggregate operational metrics, preserve rollback and cleanup evidence. No AWS changes authorized by this card.
