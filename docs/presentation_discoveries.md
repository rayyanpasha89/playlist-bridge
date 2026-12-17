# Presentation discovery register

Owner: Rayyan Pasha. Initial register: December 9, 2026. This living register is the curated narrative for the final defense; it complements the full reports and chronological timeline. All findings below are measured, exploratory unless noted. Do not call a candidate metric final recommendation accuracy.

## F01 — A clean join can hide missing data
84,758/85,051 known training IDs agree across MSD sources (99.66%), but just 613,454/1,393,651 raw positions strictly map. Unique name rescue offers at most 10,852 additional positions and 95.97% agreement on known unique-name matches.
Visual: two-denominator funnel. Caveat: common source provenance, conditional agreement; no automatic identity repair.
[Evidence](https://github.com/rayyanpasha89/playlist-bridge/tree/main/experiments/results/metadata_join_training)

## F02 — Catalog size is not retrieval quality
Availability rose 73.00%→92.89% from 10k to full 85,051 tracks; legacy graph+BM25 recall@100 fell 11.67%→9.89% on the same 450 queries. Larger catalog improves availability, but increases competition at fixed K.
Visual: aligned availability and recall panels. Decision: keep full universe and separate availability from prediction.
[Catalog evidence](https://github.com/rayyanpasha89/playlist-bridge/tree/main/experiments/results/data_quality_q450) · [Retrieval evidence](https://github.com/rayyanpasha89/playlist-bridge/tree/main/experiments/results/modality_ablation_full_q450)

## F03 — Feature availability is not predictive utility
15,366 transition-isolated tracks, 99.71% with core acoustic features. Acoustic-only recall@500 just 14/900; every T14 method missed eight isolated validation targets. Visual: coverage versus retrieval. Caveat: eight targets cannot establish cold-start generalization; reject current acoustic retrieval, not all audio models.
[Evidence](https://github.com/rayyanpasha89/playlist-bridge/tree/main/experiments/results/modality_ablation_full_q450)

## F04 — Stronger controls change the conclusion
Graph+tags vs popularity+tags at K500: 231 vs 227 of 900 positions; +0.44 pp, paired interval [-1.00,+2.00] pp. Graph necessity not established.
Visual: paired difference interval centered at zero. Decision: preserve strong popularity control.
[Evidence](https://github.com/rayyanpasha89/playlist-bridge/tree/main/experiments/results/retrieval_controls_full_q450)

## F05 — Prune 70% of tag dimensions without observed quality loss
DF>=3 cuts 221,438 tags to 65,629 (70.36%); retains 67,083/67,606 tagged tracks. Graph fusion recall@500 25.67→26.22%, paired interval includes zero. Rejected associations: 292,127 zero weights, two empty tags.
Visual: vocabulary reduction versus retained tracks. Caveat: not measured RAM savings or proven accuracy improvement.
[Evidence](https://github.com/rayyanpasha89/playlist-bridge/tree/main/experiments/results/retrieval_controls_full_q450)

## F06 — Accuracy versus discovery
AA K500 266/900 (29.56%), zero of 179 tail positions, 7.36% candidate coverage. Direct+DF3 tags 236/900, 12/179 tail, 39.98% coverage; both retrieve 51/450 pairs. Same-artist graph+DF3 recall 56/64 vs different-artist 160/722.
Visual: multi-metric comparison with denominators. Caveat: candidate coverage is not displayed exposure.
[Graph evidence](https://github.com/rayyanpasha89/playlist-bridge/tree/main/experiments/results/day8_graph_c85051_q450_k500_multimodal) · [Artist evidence](https://github.com/rayyanpasha89/playlist-bridge/tree/main/experiments/results/retrieval_controls_full_q450)

## F07 — Cost of graph traversal
PPR+tags retrieves 56/450 pairs vs direct+tags 51/450; difference +1.11 pp [-0.44,+2.67]. Local p95 106.74 vs 28.08 ms. Visual: latency versus joint recall. Caveat: implementation-specific local timing, not cloud performance. Do not adopt PPR solely for five more queries.
[Evidence](https://github.com/rayyanpasha89/playlist-bridge/tree/main/experiments/results/day8_graph_c85051_q450_k500_multimodal)

## F08 — Path existence does not imply exact recovery
447/450 queries have an observed three-hop path (median 21); only one contains the true pair. Path augmentation adds no K500 net hits. Tag-only independent ranker recovers 2/450 exact top5 vs Markov graph+DF3 1/450.
Visual: observed-path funnel. Historical reconstruction is not listener coherence.
[Evidence](https://github.com/rayyanpasha89/playlist-bridge/tree/main/experiments/results/joint_bridge_full_q450)

## F09 — Retrieval limits supervised training
Only 806/3,000 training target positions naturally retrieved. Both targets in depth100: baseline 25, logistic 13, boosting 12; all exact top10 zero. Visual: training-support funnel and ranker comparison. Selection bias is a plausible limitation, not demonstrated sole cause.
[Evidence](https://github.com/rayyanpasha89/playlist-bridge/tree/main/experiments/results/supervised_bridge_full_q450)

## F10 — Playlist context versus sequence order
Tag cosine adjacent .09412 vs same-segment nonadjacent .08758 (30,025 common-support playlists; delta .00654 [.00537,.00772]); adjacent .09375 vs rank-band random .03684 (29,793). Adjacent loudness difference improves by just .075 dB over nonadjacent; tempo and key differences inconclusive. Top 1% named curators account for 21.05% playlists. Visual: paired contrast intervals and curator concentration. Not causal or proof that order is irrelevant.
[Evidence](https://github.com/rayyanpasha89/playlist-bridge/tree/main/experiments/results/behavioral_validity_training)

## F11 — Sequence coverage and training loss are not generalization
42,901/85,051 tracks participate in four-track windows; bottom rank band 7,498/35,051. Endpoint MLP hybrid K500 25.67% vs ID 14.89%, but AA 29.56%; both neural exact top5 zero despite falling training loss.
Visual: window-support-by-rank and training loss alongside held-out results; avoid comparing losses across different objectives.
[Evidence](https://github.com/rayyanpasha89/playlist-bridge/tree/main/experiments/results/neural_bridge_full_q450_e5_s82)

## F12 — More context training support did not rescue Item2Vec
446,882 matched positive pairs per model, 10,886,528 trainable parameters each. Local support 69,670 tracks; broad playlist 75,896; K500 recall 17.67% vs 16.00%; broad-local delta -1.67 pp [-4.33,+0.89]. Context and induced negative distributions both change. Visual: support and recall side by side. No neural winner; do not confuse capacity with quality.
[Evidence](https://github.com/rayyanpasha89/playlist-bridge/tree/31abe2d6d6bcc7c8760426cdf82329b06fdccf97/experiments/results/playlist_context_full_q450_e5_s83)

## F13 — Different objectives select different candidates
At K500 curator AA+tags 30.67% position recall, 59 pairs; playlist common neighbors 29.11%, 60 pairs; playlist AA+tags 29.00%, 59 pairs, 42.06% candidate coverage. At K100 playlist AA+tags 16.11%, 33 pairs. Curator AA+tags vs AA +1.11 pp [-1.11,+3.44] at K500. All exact recovery remains very low (filtered tags alone two exact top5, playlist AA+tags one). Visual: Pareto comparison, not one winner. 
[Evidence](https://github.com/rayyanpasha89/playlist-bridge/tree/31abe2d6d6bcc7c8760426cdf82329b06fdccf97/experiments/results/playlist_context_full_q450_e5_s83)

## F14 — Reproducible engineering artifact
175,722 vertices, 2,868,316 edges, 293,336,165 CSV bytes, six private parity fixtures. Local integrity only, not deployed Neptune. Visual: schema and edge composition. No cloud claim before load/parity.
[Evidence](https://github.com/rayyanpasha89/playlist-bridge/tree/main/experiments/results/graph_export_v1)

## F15 — Endpoint selection changes the difficulty of evaluation
Original head cohort: 836/900 catalog-known targets, 390/450 jointly available; additional head: 1096/1200 and 507/600; additional broad: 990/1200 and 410/600. Long-tail share rises 19.89%→31.33% and unseen share 7.11%→17.50% (original vs broad). The broad cohort has a 68.33% exact-pair availability ceiling, before any model scoring.
Visual: three aligned composition bars and availability ceilings. Caveat: differently selected cohorts, same validation period; not a randomized causal contrast or representative population sample. No performance conclusion yet.
[Evidence](https://github.com/rayyanpasha89/playlist-bridge/tree/d8556874678656f2e3585dfc198dd95565d001a6/experiments/results/cohort_design_v1)

## F16 — Collaborative signal survives a predefined harder comparison
Primary broad cohort joint@500: 47/600 curator AA+tags vs 33/600 popularity+tags, +2.33 pp [1.00,3.67]; secondary additional head 85 vs 63/600, +3.67 pp [2.00,5.50]. Broad playlist AA+tags 49 joint and 68.54% candidate coverage; curator hybrid 22% individual recall. Exact top5 for both hybrids zero. Visual: paired intervals and cohort-specific joint recall. Predeclared validation contrast, not final test or superiority among hybrids.
[Evidence](https://github.com/rayyanpasha89/playlist-bridge/tree/d09faa76e86fb0a0062b18151041872117627b3f/experiments/results/cross_cohort_v1)

## F17 — Tail and isolated retrieval benefit from semantic evidence
On broad cohort, tags alone recover 68/376 tail and 5/24 graph-isolated known positions; playlist AA+tags 70/376 tail, curator AA alone 15/376. On original cohort all methods missed 8 isolated positions. Visual: subgroup counts with denominators. Graph isolation is not catalog-unseen cold start; small support and secondary comparison.
[Evidence](https://github.com/rayyanpasha89/playlist-bridge/tree/d09faa76e86fb0a0062b18151041872117627b3f/experiments/results/cross_cohort_v1)

## F18 — GPU acceleration is workload-dependent
Synthetic same dense Adam CPU/MPS training throughput 182,613 vs 196,001 examples/s (+7.33%); batch64 full-catalog score p95 .692 vs .958 ms, max recorded absolute scoring error zero. Driver allocation after workload 1.087 GB, not peak. Visual: training throughput vs score latency. Short synthetic benchmark, not real end-to-end performance or full GPU utilization.
[Evidence](https://github.com/rayyanpasha89/playlist-bridge/tree/d09faa76e86fb0a0062b18151041872117627b3f/experiments/results/compute_backend_v1)

## F19 — Neural learning complements classical retrieval, but attention does not win
Original development K500: MLP+AA+tags 302/900 positions, 74/450 joint vs AA+tags 276/900 and59/450; paired joint +3.33 pp [1.33,5.56]. Transformer hybrid 298/900, 71 joint. Standalone MLP 25.89% vs transformer25.00%, interval for transformer-minus-MLP [-2.67,+.89] pp. MLP164,352 vs transformer298,752 parameters; final sampled losses5.6334 vs5.4497, final epoch throughput106,017 vs50,736 windows/s on MPS. Visual: architecture comparison, training loss vs held-out recall, paired interval. Single seed reused development, no independent confirmation. MLP hybrid exact top10 zero, tail12/179 unchanged vs AA+tags; do not claim solved sequence reconstruction.
[Evidence](https://github.com/rayyanpasha89/playlist-bridge/tree/54ec357a7f99597b9e58ed2651b4b8cdd9189ff2/experiments/results/masked_bridge_full_q450_e10_s86_mps_b512)

## F20 — An independent metadata catalog nearly removes the eligibility bottleneck
998,453 combined songs versus85,051 (913,402 added); 63/64 original unseen positions strictly identifiable, 55 positive-tag supported. Availability 836/900→899/900, joint ceiling390/450→449/450. Visual: availability funnel and 11.74x catalog expansion. Independently defined candidate universe, not target-specific repair. Retrospective metadata; no cold retrieval measured yet, and more competition may reduce recall.
[Evidence](https://github.com/rayyanpasha89/playlist-bridge/tree/ee59e6b5a06969e6f188ca53d16f48127dc37598/experiments/results/unseen_catalog_v1)

## F21 — More eligible songs create retrieval competition
Expanded exact tags K500 recover6/64 unseen positions; AA+tags recover4/64 but warm hits276→242 and total276→246 (delta -3.33 pp [-4.78,-2.00]). Joint59→58, interval includes zero. Cold feature support416,252/913,402 metadata-only songs; local hybrid p95 31.64→100.72ms. Visual: warm/cold displacement waterfall and latency versus eligibility. Genuine catalog-unseen under retrospective metadata, not historical availability; development only. Decision: evaluate separate allocations rather than unrestricted fusion.
[Evidence](https://github.com/rayyanpasha89/playlist-bridge/tree/2a55c9caeb2e29b3eee49da036a4b92079574198/experiments/results/cold_retrieval_v1)

## F22 — Separate candidate budgets mitigate warm displacement, but do not solve cold start
K500 warm AA+tags 276/900, unrestricted expanded246/900; fixed5% quota274/900 (1/64 unseen),10%268/900 (2/64),20%257/900 (3/64). Joint counts59,58,57,58,57 respectively. Five-percent delta -.22 pp [-.67,+.22] vs warm, not proof of equivalence. Exact top10 zero for all hybrids; exact cold scan p95 ~105ms including shared work. Visual: quota versus warm/unseen recovery. Keep controlled allocation as challenger, no final adoption.
[Evidence](https://github.com/rayyanpasha89/playlist-bridge/tree/03ae99cf323a58ce5118397bf1d1b79fc4a45899/experiments/results/cold_quota_v1)

## F23 — Better candidate availability does not rescue final ranking
T17b seed86 MLP replay302/900,74/450 joint and snapshot round-trip. Decoder depth100→500 raises joint pool support36→74 but exact top10 stays0/450 across independent, directed middle and MMR. Middle discounted slot-match .007662 vs .007332, paired interval [-.000452,.001132] for delta. Latent ILD middle+MMR .27910 vs independent .28074. Visual: retrieval-to-ranking funnel and negative result. Metrics are not charter NDCG/artist diversity; no musical-coherence claim or proof of equivalence from zero hits.
[Evidence](https://github.com/rayyanpasha89/playlist-bridge/tree/f5ed028e9fb0b74bc0add947fdee77aac4f83af6/experiments/results/serving_rank_e10_s86_mps_b512)

## F24 — The destination contributes predictive information
Matched substituted destination: neural hybrid K100 17.56→10.56%, paired true-minus-substitute +7.00pp [5.00,9.33]; classical hybrid15.44→11.33%, +4.11pp [2.44,5.89]. All450 matched, zero incidental target exclusions. Visual: paired correct/substituted bars and intervals. Original development diagnostic with same exclusions and rank/tag-support matching; no causal or listening claim.
[Evidence](https://github.com/rayyanpasha89/playlist-bridge/tree/5410f7c05c949bc26eb95bb27ecdd2aa799a0fb3/experiments/results/charter_eval_v1_mps)

## F25 — Within-list diversity does not guarantee exposure fairness
MLP hybrid K100 artist ILD .40659→.58270 with MMR .25 (+.17611); NDCG .025252→.024850 (loss .000402); rank-slot coverage2.53% and artist Gini .98837 unchanged. Local p95 44.63→45.27ms. Visual: relevance-diversity-exposure trade-off. Gini over fixed training fallback artist universe including zeros, rank-slot exposure differs from five displayed pairs. Development only, not final KPI pass.
[Evidence](https://github.com/rayyanpasha89/playlist-bridge/tree/5410f7c05c949bc26eb95bb27ecdd2aa799a0fb3/experiments/results/charter_eval_v1_mps)

## F26 — Retrieval dominates actual local request latency
Actual checksum-verified local app: 10/10 AppTest functional cases, 84/84 backend policy parity cases with five valid alternatives, 200 warm requests. Total p50/p95/p99 42.78/46.70/47.85ms, retrieval median41.30ms (~96.5% of total median), ranking .95ms, explanation .18ms, initial load8.50s. Visual: latency stage breakdown and parity gate. Stage medians are not additive; excludes browser/network and AWS, and no independent recommendation quality claim. Prioritize retrieval/index performance and startup over ranking micro-optimization.
[Backend evidence](https://github.com/rayyanpasha89/playlist-bridge/tree/e8cfaea4d1c8bf7042f6a20957e3fa3698f75e68/experiments/results/app_integration_v1_mps) · [UI evidence](https://github.com/rayyanpasha89/playlist-bridge/tree/e8cfaea4d1c8bf7042f6a20957e3fa3698f75e68/experiments/results/app_ui_regression_real_mps_66aef81e)

## F27 — Temporal drift does not automatically justify recency weighting
Internal chronological training split, 1,000 queries. Primary graph decay both K100 6.75% vs static7.05%, difference -.30pp [-.75,+.15]; retain static. Recent365 reduces track support74,520→44,740 and directed edge support230,051→86,284. Secondary K500 decayed prior22.20% vs static21.15%, not primary confirmation. Annual transition divergence near1 bit can reflect sparse support and observation volume, not preference change alone. Visual: support versus predictive recall. No original validation/test scoring.
[Evidence](https://github.com/rayyanpasha89/playlist-bridge/tree/676b309083763bb5aba3bf3cba8cf76c10ec2630/experiments/results/temporal_drift_v1)

## F28 — Standalone model artifacts remove the need to rebuild training features at inference initialization
P3b: 14/14 checks,60/60 candidate and pair parity, maximum neural score error0; 2.208GB input artifacts audited,172.818MB warm bundle. Feature reconstruction7.376s vs standalone bundle loading0.291s, ~25.3x ratio of different measured stages, not controlled total startup acceleration. Visual: source→feature→bundle lineage and reload checks. Bundle excludes cold catalog/graph export; not compression ratio, full raw rebuild, retraining or cloud portability proof.
[Evidence](https://github.com/rayyanpasha89/playlist-bridge/tree/5efa2fd604917f7f3d56ac765d7817e098c68997/experiments/results/pipeline_bundle_v1_772dbdc9_mps)

## F29 — Raw preprocessing reproduces the exact catalog and sparse feature state
Isolated P3c replay: five raw sources verified, three byte-exact catalog hashes and four semantic sparse fingerprints, six stages passed in53.275s (strict join19.688s, multimodal21.460s, cold catalog4.407s, fingerprint replay1.737s; wall includes extra stages). 85,051 behavioral and913,402 metadata-only tracks. Visual: raw-to-feature lineage and stage timing. Same observed platform/dependencies; not cross-platform determinism or independent model retraining.
[Evidence](https://github.com/rayyanpasha89/playlist-bridge/tree/16e488cdee9db0547dab81331f512f3098dbd36b/experiments/results/raw_rebuild_v1_d43f516a)

## F30 — More difficult negatives and swapped-order loss do not improve the current retrieval objective
Matched hard256 vs uniform256 K100 delta -.56pp [-1.44,+.33], swap vs hard NDCG +.000350 [-.001169,.001948]. Original full reference17.56% K100/33.56% K500 remains provisional; all exact top10 zero. At K500 hard tail15/179 vs reference12/179, secondary descriptive, isolated0/8. Visual: controlled negative objective table and retrieval-to-ranking funnel. Losses across negative sampling objectives not comparable. Single seed, original development only; no equivalence or listening-quality claim.
[Evidence](https://github.com/rayyanpasha89/playlist-bridge/tree/6e6d716954bd8f2699c098285e9f1d397cbf17ca/experiments/results/objective_tournament_v1_mps)

## F31 — Learned pair ranking consistently underperforms the simple reference
Three seeds86/87/88, same450 dev queries. Independent K100 recall17.11% ±.51pp SD, NDCG .025745 ±.000833; HGB natural .016187, paired seed-average delta -.009558 [-.016515,-.002705], 0/3 improve. Natural exact positives117 vs injected1341, injected NDCG .013020. K500 jointly retrieved74/73/72, decoder depth100 retains36/35/37. One exact hit each for injected seed88 K100 and lift seed87 K500, not robust. MMR mean ILD .4070→.5834 with NDCG .025745→.025139 and unchanged coverage/Gini. Visual: seed variation, failure funnel, ranker comparison. Same queries, conditional paired bootstrap, not independent external validation; latency excludes MMR. Retain independent reference.
[Evidence](https://github.com/rayyanpasha89/playlist-bridge/tree/7e6aec9fea387ebb8f8986f5cfa81a418f9d7d12/experiments/results/pair_ranker_robustness_v1_mps)

## F32 — Cold latent reconstruction does not imply better retrieval
Warm mapping-only holdout cosine .38857 vs .28170 mean baseline, but genuine unseen K500 fixed 5% quota fused projection1/64 = sparse tag1/64, projected alone0; warm296/836 vs302 reference. 10% tag2/64 and warm293. No promotion, not equivalence, retrospective tags, small cold denominator. Visual: representation metric versus actual target recovery.
[Evidence](https://github.com/rayyanpasha89/playlist-bridge/tree/c607ffe95881baa35a990d492e574698fbb37d22/experiments/results/cold_transfer_exposure_v1_mps)

## F33 — Popularity penalties alter global exposure, unlike MMR alone
K100 MMR-only NDCG .024850, coverage .025302, Gini .988372, displayed head share .92333. Alpha .35+MMR NDCG .021667, coverage .034615, Gini .981927. Alpha .7+MMR NDCG .014535, coverage .047313, Gini .962782, displayed head share .51756. Strong penalty sacrifices relevance; no automatic promotion, no causal IPS or fairness claim, 450 development queries, charter coverage at1000 not established. Visual: Pareto trade-off and actual display exposure.
[Evidence](https://github.com/rayyanpasha89/playlist-bridge/tree/c607ffe95881baa35a990d492e574698fbb37d22/experiments/results/cold_transfer_exposure_v1_mps)

## F34 — Missing identity is the main sequence bottleneck; extra edge supervision does not establish a gain
Training raw1,393,651 positions, matched622,152, strict613,454, tagged540,366; supplied segments exactly equal raw matched runs in70,940 playlists. 1,100,038 raw windows missing ID vs272 repeated;81,330 valid/80,161 unique. Window tracks42,901 vs69,670 adjacent tracks,26,769 extra tracks; prefix auxiliary edge count117,453→229,904, primary K100 -.033pp [-.267,+.200], edge-only8/147 both. Curator weighting reduces effective windows62,796→25,420. No reliable retrieval gain; retain unique objective. Visual: missingness funnel and long-tail support. Internal training split only.
[Evidence](https://github.com/rayyanpasha89/playlist-bridge/tree/38e78ead5b433db08d6cbae91f0e003b2bc05e6b/experiments/results/data_utilization_v1_mps)

## F35 — Historical exposure audit creates a substantially broader evaluation population
Freeze audit replays1000 historical Day6 pilot queries, excludes1000 distinct source playlists and exposed windows; eligible3226, fixed sample1000, zero replayed-pilot source/window and earlier-source overlap. Only17 have both endpoints in top2500;983 have at least one broader endpoint. This is not a matched repeat of the development cohort. Historical replay verified source/notebook hashes and aggregate counts, not an original per-query ID hash; undocumented exposures cannot be ruled out. Visual: exposure exclusion and cohort composition. No recommendations scored in P6.
[Evidence](https://github.com/rayyanpasha89/playlist-bridge/tree/8428defcd87152752afa8c6d6734336fee1b7a8c/experiments/results/release_freeze_v1)

## F36 — Frozen later-period retrieval gain survives broader endpoints, but exact ordered recovery remains weak
1000 pilot-disjoint later queries, 983 broad endpoint; K100 release9.95% recall vs opener3.05%, +6.90pp [5.45,8.30]; AA+tags9.10%, +.85pp [.15,1.60]. K50020.45% vs AA+tags18.20%, +2.25pp [1.25,3.30]. NDCG .013184, vs opener +.007875 [.003729,.012145], vs AA+tags +.002073 [-.000760,.005041]. Joint33/1000 (K100) and91/1000 (K500); exact top5 zero, top10 one at both budgets. 513/2000 targets unseen in warm universe, all misses; tail50/581 at K100,97/581 K500. Visual: retrieval funnel, subgroup support and paired effects. Not comparable as matched repeat of earlier head-only development; historical replay caveats, no independent external or coherence evidence. No post-test tuning.
[Evidence](https://github.com/rayyanpasha89/playlist-bridge/tree/e853943963833a5bbe407983f2fc00c65bb76dea/experiments/results/protected_evaluation_v1_mps)

## F37 — Frozen MMR improves diversity and coverage target is met, but exposure inequality persists
K100 coverage7.218% across1000 queries meets5%; ILD .45805→.629433, delta .171383 [.162133,.180617]; NDCG .013357→.013184, loss .000174 meets guardrail. Rank-slot artist Gini .965871 unchanged; .02 reduction missed. Four of six measured signed targets met, two missed (NDCG gain .007875 <.01; Gini), deployed p95 unmeasured. Local p95 45.558ms; not cloud. Rank-slot exposure is not actual impressions. Visual: target ledger and MMR relevance-diversity plot. No automatic production promotion.
[Evidence](https://github.com/rayyanpasha89/playlist-bridge/tree/e853943963833a5bbe407983f2fc00c65bb76dea/experiments/results/protected_evaluation_v1_mps)

## F38 — Agreement across devices does not guarantee low latency under contention
Across 200 label-free endpoint pairs the CPU and MPS returned identical candidate and display orders. Sequential HTTP p95 of 44.84 and 49.97 ms rose to 165.05 and 187.91 ms with four clients on the serial loopback server. Show paired bars and the 150 ms application objective. Only 40 contended requests per device, no deployment measurement. [Rehearsal](../experiments/results/deployment_rehearsal_v1/REPORT.md)

## F39 — Normalization leaves a measurable exception
All 260 subunit learned vectors lacked DF3 features. The projection norm floor explained every exception. Cosine amplified the median magnitude 18.67× and changed 51/900 K500 orders. Inner product matched all 76,545,900 CPU scores. Equal hit totals cannot validate the affected subgroup because it had zero targets. Show the log-norm distribution and rank shifts. [Vector diagnostic](../experiments/results/day11_stage1_v1/norms.json)

## F40 — ANN fidelity and channel utility answer different questions
At depth 500, single-thread local FAISS matched 99.811% of exact neighbours with warm p95 3.46 versus 14.38 ms. Both found 233/900 development targets. BM25, exact and directed channels added 16, 163 and 13 exclusive hits but three-way RRF retained only 208 against frozen diagnostic 302. At 100, three-way recall was 12.22% [9.78, 14.78] and native frozen 17.56% [14.89, 20.56]. Show recall against latency. Marginal query bootstrap intervals on the shared panel do not demonstrate superiority. [Tournament](day11_data_report.md)

## F41 — A count discrepancy can reflect edge semantics
Reconciliation of 290,087 exported NEXT_TRACK edges against 289,909 distinct non-self links found 178 self-links. Every exported weight and endpoint matched the training-derived source. The gap check found zero mismatches across 101,343 playlists. Show how an unknown position cuts a run while a known repeat retains an observed transition. This deterministic lineage check says nothing about listener preferences. [Schema](../SCHEMA.md) · [Audit](day11_data_report.md)

## F42 — Service availability has separate checks
The instructor OpenSearch endpoint returned HTTP 200 with version 2.19.0. Reading the authenticated role definition returned 403. The Neptune writer was available while its Workbench was stopped. Show separate indicators for authentication, execution access, scoped ingestion and retrieval proof. This point-in-time observation cannot establish query latency or uptime. [Read-only preflight](../experiments/results/day11_stage1_v1/classroom_preflight.json)

## F43 — Neighbour recall and playlist recovery diverge
The live warm index reproduced 99.90% of exact K100 membership, but ANN recovered 112/900 historical targets. Three-way RRF recovered 107/900 with a 95% query bootstrap interval of 9.44–14.33%. The frozen hybrid had 158/900. Show separate engineering and utility axes. The cohort is reused. [Retrieval](../experiments/results/sprint6_v1/retrieval.csv)

## F44 — Graph parity needs direction and weights
All 900 scoped transition lists matched including weights. The direct route had 41 hits and 723 underfilled slots at K100. Show a directed path and its opposite lookup. A matching graph proves a transfer, while the sparse channel still needs support. The single-lookup warm p95 was 44.43 ms. [Graph evidence](../experiments/results/sprint6_v1/evidence.json)

## F45 — Rank gains are sensitive to the denominator
Raw RRF had 31 top-ten hits, pair decoding 29, the training-prefix stack 40 and the blend 41. The stack gained .001 P@10 [.000111, .002] over raw RRF. Both NDCG lift intervals span zero. Show paired intervals for 450 queries. No configuration produced an exact top-five pair. [Ranking](../experiments/results/sprint6_v1/ranking.csv)

## F46 — Variety can coexist with concentration
The blend moved from artist-set diversity .464 to .640 under MMR and retained 41/900 top-ten hits. Artist Gini remained .9872. The popularity floor clipped 85,018 shares. Show within-slate and cross-slate measures together. True impression propensities are unknown. [Policy diagnostics](../experiments/results/sprint6_v1/REPORT.md)

## F47 — The deployment boundary changes latency
Across two 201-request backend profiles, local p95 was 37.07 ms and live search with local directed retrieval was 531.06 ms. Show retrieval separately from feature and display costs. The channels also changed, so this is not a causal network comparison. [App checks](../experiments/results/sprint6_v1/REPORT.md)

## Maintenance rule
After every reviewed run append a finding only if it changes a hypothesis, exposes a limitation, demonstrates a trade-off, or supports an engineering decision. Record absolute numbers, denominators, budget, cohort, measured uncertainty, source artifact/commit, visual idea, and caveat. Retain negative results. Do not upgrade exploratory results to confirmation. Use a compact selection of findings in the main defense and move full tables to appendix. No final slides created here.

## F48 · Recovering one song is easier than reconstructing a bridge

On the first 1,000 new validation playlists, warm-v1 found 220/2,000 positions at K100 and the prefix-trained challenger found 317. The paired gain was 4.85 points [3.40, 6.20]. On the next 1,000 it was 3.45 [2.15, 4.70]. Each produced two exact top-five pairs for the challenger. Show [the paired bars](../experiments/results/quality_v1/comparison.html) and a funnel of 575 union hits, 317 retained and 105 top-ten hits. The two samples share a validation period. The original protected score remains unchanged.

## F49 · Less exposure can coexist with better long-tail recovery

First sample tail hits at ten rose from 7 to 28 of 660 while tail share among ranked slots fell from 16.94% to 9.475%. On the second sample a fifth-pair intervention raised slates showing a tail song from 225 to 621 of 1,000, +39.6 points [36.70, 42.50]. Show the unchanged first four bridges. The artist diversity loss was .00533 and NDCG uncertainty includes both signs. Separate display slots from distinct top-ten positions. [Metrics and caveats](../experiments/results/quality_v1/REPORT.md)

## F50 · A song hit is not a complete bridge

Use 1,000 → 707 → 132 → 72 → 2 to explain catalog eligibility, union retrieval, K100 and exact top-five display. Each number counts complete pairs. The second validation sample retained 69/1,000 and displayed two. A hard three-edge test would exclude every correct warm answer on both samples. The exact-five binomial interval per sample is roughly .02% to .72% under independence. Historical sequence recovery and listening quality remain separate questions. [Pair evidence](../experiments/results/quality_v1/pair_audit.json)

## F51 · Equal totals can hide a different recommendation

When truncating saved lexical and ANN inputs from 1,000 to 200, hits at 100 remained 107/900, but 899 ordered lists changed. Recall difference interval −.44 to +.44 points. Show the position hash alongside recall. Offline truncation cannot establish live ANN behavior. [Comparison](../experiments/results/quality_v1/depth_audit.json)

## F52 · More retrievable pairs can still leave fewer pairs at rank 100

In the [training-only experiment](../experiments/results/quality_v1/REPORT.md), letting the same trained scorer choose from 1,086 instead of 925 candidates per slot raised the number of reachable pairs from 195 to 209. After ranking it retained 94 instead of 96. Zero joint wins and two losses. Separate the top-ten ranking improvement over the simpler control from the effect of admitting more candidates. Exact recovery remained rare. No independent validation claim.

## F53 · Three recovered pairs cost three previously recovered pairs

[EXP-89](../experiments/results/quality_v1/REPORT.md) changed 8,651 candidate places without increasing complete-pair recovery. Seven individual songs entered and five left. Three playlists gained both-song retention while three lost it. Explain why individual recall and complete bridges answer different questions. Internal training comparison only.

## F54 · A complete pair can still vanish before diversity

[EXP-92](../experiments/results/quality_v1/stage_losses.json) enumerated all 72 eligible K100 answers. Only 13 reached the MMR shortlist. [Every one](../experiments/results/quality_v1/assignment.json) had both artists among those of the endpoints. Of 588 queries with both target artists different from the endpoints, 22 survived K100 and none reached that shortlist.

## F55 · A matched sample changes the interpretation

The [directional intervention](../experiments/results/quality_v1/directional.json) lost .00421 NDCG against the archived control. Holding the candidate set and negative draws fixed across [three pairs of fits](../experiments/results/quality_v1/sampling.json) produced differences in both directions. Avoid attributing the entire drop to a single feature.

## F56 · More songs can mean fewer correct pairs

[Display assignment](../experiments/results/quality_v1/assignment.json) raised visible correct positions from 42 to 59 and distinct tracks from 5.12 to 7.74. The compatibility term lost both exact pairs. Ask listeners which bridge they prefer before treating variety as product value.

## F57 · Fast scoring can change ordering

[CPU shortlist computation](../experiments/results/sprint6_v1/compact_cpu.json) preserved 128 slates and cut local p95 by 16.18 ms. Batching retained all top-1,000 sets and changed 110/256 orders. [Forced cache hits](../experiments/results/sprint6_v1/transport.json) bypass search. Live server medians alone exceeded 150 ms at full depth.

## F58 · A better median rank can leave shortlist recovery unchanged

The [full ordered matrix](../experiments/results/quality_v1/coupling.json) moved the median reachable answer from rank 1,104.5 to 883 with an unconstrained compatibility term. Sixteen still reached the top 100. Fixing the original slot weights retained 15. A useful rank change must cross a decision boundary.

## F59 · The CPU demonstration can leave the archive behind

[EXP-99](../experiments/results/quality_v1/cpu_portability.json) kept 621,027 training memberships in their audited format. On this Mac all 129 paths, rankings and explanations agreed with archive-backed CPU inference. The extra 5.71 MB remains sensitive. Removing raw histories does not make the artifacts public.

## F60 · Retrieval gains survive a harder artist comparison

In [588 different-artist cases](../experiments/results/quality_v1/artist_audit.json), the challenger recovered 148/1,176 hidden positions against 106 for warm-v1. The exploratory gain was 3.57 points [2.04, 5.10]. Both recovered zero exact top-five pairs. The 52 cases where both hidden artists matched an endpoint still accounted for 23 of 31 net joint gains.

## F61 · Complementary retrieval and useful display are different outcomes

Of 65 reachable different-artist pairs, 24 needed different channels for the two slots. Across all 1,433 individual different-artist positions, one channel alone supplied 202 of the 405 targets found. None of those 202 reached ten. All 14 visible correct positions came from the 864 targets in the top 10,000 by training popularity. [Availability bounds and caveats](../experiments/results/quality_v1/REPORT.md#exp-100--does-the-improvement-extend-beyond-familiar-artists)

## F62 · Balance depends on which comparison you inspect

The [blinded design](listener_study.md) has 100 challenger placements per side. Against warm-v1 alone the split is 46/34. A first-side preference could bias a small sample. Keep the planned comparisons, show counts by side and disclose zero listener observations until actual responses exist.

## F63 · Conditional artist relationships did not improve retrieval

[EXP-101](../experiments/results/quality_v1/conditional.json) reduced different-artist hits from 294 to 288 of 1,968 at fixed admission. The expanded route added 72 reachable positions but retained only four. Multiple sources remained associated with higher target rates after matching. This cannot identify the benefit of promoting an individual candidate.

## F64 · A cold endpoint and a cold recommendation are different

[EXP-102](../experiments/results/quality_v1/cold_endpoint.json) returned five valid bridges on all 252 cases with one or two new endpoints. Metadata improved top-ten hits from three to eleven, yet the only joint hit was lost. The intermediate songs come from the training catalog.

## F65 · A different playlist can have the same author

The two samples shared 239 curator names. [EXP-103](../experiments/results/quality_v1/curator_sensitivity.json) found a +4.15 point pooled recall gain [3.17, 5.24] after grouping by name. On 1,171 playlists with different target artists the gain was +3.84 points [2.78, 4.90]. Exact answers stayed at zero in that group.

## F66 · Zero network cost would still leave slow queries

[EXP-104](../experiments/results/sprint6_v1/scheduling.json) took the slowest of four server times per query. Even with hypothetical perfect overlap, 164/450 queries reached 150 ms and p95 was 264.65 ms. No change to real service latency was measured.

## F67 · Missing identities still carried text

[EXP-105](../experiments/results/quality_v1/unresolved.json) used 605,728 artist descriptions on unresolved prefix positions without bridging gaps. Sixty-nine new target positions entered the union. Eight survived and none of 13 newly reachable pairs survived together. NDCG fell .00355. The ten context features helped versus a matched ablation but failed the primary comparison.

## F68 · The top ten and the five visible bridges tell different stories

Show the [interactive figures](../experiments/results/quality_v1/visible.html). Of 110 correct top-ten positions, only 38 appeared in the five alternatives, across 36 of 1,000 second-sample playlists. The reference reached 26. The interval for the ten extra playlists includes zero. Only three displays contained both answers anywhere. Reordering could fix just one.

## F69 · Caching the model saved time but left costly reruns

[EXP-107](../experiments/results/sprint6_v1/resource_cache.json) held the same 20 requests and outputs fixed. Median paired speedup was 7.81×, cached AppTest p95 132.15 ms and backend p95 47.91 ms. Report the missed 20× and 25 ms goals. The 16.82 ms compact CPU Sprint result used a different policy and measurement boundary.

## F70 · The fallback can run from a fresh Python environment

[EXP-108](../experiments/results/sprint6_v1/clean_host.json) used a second Python installation on the same Mac. All 17 cases matched with 14 private runtime files and no raw playlists. The environment alone used 1.41 GB. Budget for dependencies as well as the 184 MB of private data. A Linux host still needs its own check.

## F71 · A better recording by the same artist would rarely fix a pair

Use [Cross-artist recovery](../experiments/results/quality_v1/discovery.html). For 583 playlists where neither target artist matched either endpoint, the challenger displayed ten exact historical positions and 27 more by the right artist. It missed the artist entirely in 1,129 positions. Only one row contained the right two artists in order. An oracle choosing songs within those rows could add at most one exact answer.

## F72 · A discovery slot changes what people can see

[Cold discovery](../experiments/results/quality_v1/cold_discovery.json) changed the fifth bridge on 832 of 1,000 playlists. Show example 3 and example 1 in the [demo guide](sprint_demo.md#optional-cold-song-demonstration). We kept 38 visible warm hits and two exact pairs. Artist diversity increased but cold recovery was zero. Loudness continuity did not improve in the comparison with a one-sided score. This is a feature for exploring the catalog. Preference still requires listener data.

## F73 · Ten extra top-ten hits translated into one extra successful display

In the [original classroom audit](../experiments/results/sprint6_v1/walkthrough.html), raw fusion had 31 top-ten hits, pair decoding 29 and the diversified blend 41. Visible success must compare two five-row policies. The decoder had 17 playlists with a correct position and the diversified blend had 18. Ten gained, nine lost. The confidence interval includes zero. Among 450 requests, only five complete answers reached the final shortlist.

## F74 · Adding lexical matches can displace cross-artist discoveries

All 38 historical songs lost from HNSW at the three-way cutoff appeared in the vector list alone. Among 654 strict cross-artist positions, HNSW kept 67, adding BM25 kept 45 and adding graph instead kept 64. The remaining 246 positions showed a different trade-off. This answer-defined distinction is for diagnosis only. Use the [short presentation](professor_walkthrough.md) and keep the subgroup details for questions.

## F75 · A browser timing and a remote request answer different questions

Show [Day 14 timing](../output/pdf/Playlist-Bridge-Day14-Timing.pdf). Known songs reached 61.3 ms P95 locally and tags reached 48.8 ms. Each figure covers 30 follow-ups to a single preset. The older 531.06 ms profile used remote OpenSearch and local graph retrieval. It missed the target. Never divide these numbers to claim a speedup.

## F76 · A graph demo can hide entire kinds of relationships

Limiting all outgoing links to eight returned tags alone. A separate limit for each relationship returned three next songs, one artist and three tags for the same demonstration. Use the [read-only Graph result](deployment_window_runbook.md#december-17-morning-check) to explain direction. The seven connections illustrate the data model. They do not measure ranking quality.

## F77 · Lyrics can change which songs surface early

Among 74,520 songs in the earlier training catalog, 35,102 had academic word counts. Adding the [lyric representation](../experiments/results/quality_v1/final_checks.md) moved top-ten hits from 111 to 117 but lost one of 437 hits at 100. The NDCG interval crossed zero. Adding both lyrics and playlist walks gained 18 positions at 100 and lost eight at ten. Keep these features experimental.

## F78 · A larger training objective left the first page unresolved

The [three-seed model](../experiments/results/quality_v1/listwise.json) learned from over 2.37 million candidate entries, but only 2,592 gaps had a retrievable positive. On the internal screen it recovered seven more of 2,644 positions at 100 than the restricted context tree. NDCG@10 fell from .02518 to .02487 with uncertainty spanning zero. One additional exact pair was insufficient evidence to switch.

## F79 · A familiar pair of endpoints changes the difficulty of the task

Deep search found 35.91% of hidden songs where the chosen endpoints shared a training playlist, versus 13.48% elsewhere. [Only 220/2,000 requests](../experiments/results/quality_v1/endpoint_support.json) belonged to the first group, and those endpoints were more popular. Using only familiar pairs in a demo can hide this difference. Studio shows the shared count without predicting personal taste.

## F80 · Ten different suggestions can cost an exact pair

[No repeats](../experiments/results/quality_v1/distinct.json) held the first pair fixed and showed ten different songs on all 1,000 first-block cases. Forty playlists had a historical match in the correct position before, 55 after. The two old exact pairs disappeared and a different one appeared. A creator can choose variety and still edit the result.

## F81 · The server can finish well before the screen updates

In [30 uncached Balanced builds](../experiments/results/studio_v1/REPORT.md#exp-121--where-does-the-time-go), the timed handler took 33.635 ms p95 and the browser took 66.0 ms p95. Compute the difference on each request before sorting to get the outside-handler p95 of 36.011 ms. HTTP, browser automation and frame scheduling all contribute. The local browser met the Day 14 budget while retrieval at 28.900 ms missed Day 12's 20 ms goal.

## F82 · Finding the cutoff avoids sorting the entire catalog

[EXP-122](../experiments/results/studio_v1/selection.md) kept the same 85,051 songs, ordered pools and displayed explanations for all 200 requests. Choosing the first 1,000 by score and sorting only those survivors, then fusing just the candidate union, reduced local retrieval p95 from 17.47 to 3.58 ms. The paired baseline also cleared 20 ms in this run. The earlier 28.90 ms browser-stage measurement used different requests. No accuracy improvement follows from a faster search.

## 18 December · EXP-123–125 · The top-100 cut

[Training comparison](../experiments/results/v2_123/REPORT.md) · [Locked design](v2_protocol.md). Wider search reached 1,451 of 2,644 positions before the budget. Multimodal ordering kept 461 at 100, compared with 443 for matched context. The paired difference was +0.68 points [−0.22, +1.54]. Of 1,322 playlists, 91 retained both, 11 reached the pair shortlist and zero survived exactly on five rows. Joint decoding moved visible hits from 45 to 49 with uncertain gain. Both gates failed. Keep the serving policy and all protected data unchanged. Future release work needs new independent data and preregistration.
