# Playlist Bridge — chronological research timeline

Owner: Rayyan Pasha. This is the presentation narrative, not a replacement for the detailed [research journal](research_journal.md), experiment reports or source code.

## Logging protocol

For each significant event record the sequence/date when known, research question, hypothesis, experimental setup, measured outcome, limitations, decision, next action and evidence commit. Append rather than rewrite history. Distinguish measured, proposed, implemented-but-unexecuted and blocked. Course Day numbers are topics, not execution timestamps. Historical ordering below follows repository commits; exact execution timestamps are not inferred. The same 450-query validation panel has been reused for development, and its results are not independent confirmation. Retain unsuccessful experiments. Do not publish private data or AWS account identifiers.

## Phase 1 — Problem definition and preliminary research

| Event | Question and work | Measured result / limitation | Decision and evidence |
|---|---|---|---|
| T01 · Day 5 charter, Dec 4 | Can two known endpoints improve ordered two-track bridge recovery? Approved individual capstone; AOTM, MSD, Last.fm, OpenSearch, Neptune, Cornac, reranking and Streamlit planned. | Initial hypotheses and absolute targets, not achieved results. | Preserve original commitments and later relative targets separately. [Charter](../notebooks/Playlist_Bridge_Day5_Charter.ipynb) |
| T02 · Initial pilot | Random/popularity, opener-only, dual-endpoint and collaborative rankers. | 2,500 tracks; 99.28% sparse interaction matrix; graph recall@100 .077 vs opener .069 on historical test; ItemKNN NDCG .01921 vs ALS .01913. | Establish simple references; no superiority claim from tiny differences. [Measured results](https://github.com/rayyanpasha89/playlist-bridge/commit/ac587430b4703c5e5e5f030729be72906bb5a5fd) |
| T03 · Day 6 trade-offs | Does factorization offer better storage/quality? | ALS arrays 1.70 MB vs dense ItemKNN 25 MB; 100x figures analytical/synthetic, not trained scale. | Preserve both rankers; separate local timings from cloud SLA. [Day 6 report](../experiments/results/day6_tradeoffs/REPORT.md) |
| T04 · Day 5 reranking | Can diversity improve with little relevance loss? | Pilot validation ILD .68063→.79126; NDCG .01865→.01831; position Gini .85851→.83351. | Candidate policy only; audit actual displayed exposure. [Day 6 report](../experiments/results/day6_tradeoffs/REPORT.md) |
| T05 · Retrieval fusion | Does a larger catalog or an extra channel help? Fixed 450-query cohort. | 10k Graph+BM25 recall .11667 vs opener .07333; all three .09222; TF-IDF/BM25 Jaccard .7548. | Graph + one lexical channel retained; redundancy hypothesis, not causal proof. [Catalog fusion evidence](https://github.com/rayyanpasha89/playlist-bridge/commit/591abefe7bdd27665789daa887def24eb0801f62) |
| T06 · Expanded Days 1–7 | Candidate budget, shared-pool KNN/factors, normalization and MMR comparisons; synthetic bandits. | At K500 graph .22 vs graph+BM25 .21889; best validation NDCG .02413; zero exact top-five bridges in best configuration. | Diagnose failures before new models; simulation not live feedback. [Day 1–7 report](../experiments/results/sprint_journey_c10000_q450/REPORT.md) |

## Phase 2 — Data foundation and failure analysis (Dec 9)

| Event | Question and work | Measured result / limitation | Decision and evidence |
|---|---|---|---|
| T07 · Plan revision | User requested data-first research, not notebook repetition. | Preliminary model results insufficient for ordered bridge recovery. | Prioritize preprocessing and evidence gates; defer AWS. [Execution plan](execution_plan.md) |
| T08 · MSD acquisition and identity | Original HTTPS host failed; Columbia mirror succeeded. SQLite integrity OK; 1M records scanned per MSD source. | 84,758/85,051 known IDs exact agreement; 293 one-to-many; only 613,454/1,393,651 raw positions strictly matched. | Retain behavior IDs; quarantine ambiguous track metadata. [Metadata audit](https://github.com/rayyanpasha89/playlist-bridge/commit/b0b818d780d57b45a4258bce7f0f0f489669984e) |
| T09 · Name recovery | Can exact normalized artist/title recover unmatched tracks? | 10,852/771,499 unique candidates, 95.97% agreement on known unique matches; not independent labels. | Reject automatic name rescue; gain at most .78 pp of raw positions. [Metadata report](../experiments/results/metadata_join_training/REPORT.md) |
| T10 · Sequence integrity and oracle | Verify gaps and isolate retrieval/decoder failures. | 81,330 windows in both reconstructions; no segment mismatches reported. Of 450 queries: both available 245, retrieved 25, decoder depth20 5, exact top5 zero. First-rank oracle 245/245. | Preserve sequence breaks; prioritize candidate generation and joint ranking. [Foundation audit](https://github.com/rayyanpasha89/playlist-bridge/commit/ecea54a780c65ef8a938df5510401361397a42c9) |
| T11 · Full catalog ceiling | Is exclusion due to truncation or unseen tracks? | Full 85,051 catalog: 836/900 hidden positions and 390/450 pairs available; 179 positions outside 10k but seen in training; 64 unseen. | Full behavioral universe is reference; small catalogs profiling only. [Data quality audit](https://github.com/rayyanpasha89/playlist-bridge/commit/3c3aab1e37d358b0625c8196f707128746e65e9d) |
| T12 · Selection bias and graph | Does data quality vary with frequency? Can all songs be reached? | Raw artist-name missingness 90.49% once vs 45.01% >1000; only 28,417/70,940 playlists have valid windows. 15,366 isolated tracks; largest strong component 47.54%. | Need metadata channels; evaluate head/tail separately. [Data quality report](../experiments/results/data_quality_q450/REPORT.md) |
| T13 · Multi-modal integration | Validate acoustic descriptors and Last.fm tags without guessing identities. | 84,758 HDF5 matches; 99.52% core acoustic coverage; 79.49% tags. Isolated tracks 99.71% acoustic, 72.24% tags. Energy/danceability unusable. Head/tail median tags 76/9. | Preserve missingness and exclude unsupported features; test actual incremental utility. [Multi-modal evidence](https://github.com/rayyanpasha89/playlist-bridge/commit/f0aa001341fef30a89a900e3e48de3a27cf5438b) |

## Phase 3 — Next evidence gates (planned, not results)

- T14: compare full-catalog graph and content retrieval with fixed budgets/cohort; report incremental recovery, head/tail/isolated target results and latency.
- T15: evaluate Day 8 PPR/structural graph challengers; explain graph connectivity constraints and degree bias.
- T16: freeze data contract and validation configuration after reviewing feature utility; design fresh confirmation and cold-start cohorts.
- T17: prepare approved private AWS ingestion and parity checks; no resources provisioned yet.
- T18: compare joint Markov bridge scoring and stronger learning-based rankers, select via validation, evaluate independent confirmation and deploy.
- T19: final evidence narrative, limitations and live demo.

## Presentation structure

Problem → preliminary assumptions → initial baselines → surprising failures → diagnosis → improved data → modality and algorithm ablations → selected architecture → deployment evidence → limitations. Every claimed result must link to a measured artifact. Advanced methods remain challengers, not presumed winners.

## T14 — Full-catalog modality ablation: implementation checkpoint

Status: code ready; local execution pending. Hypothesis: independently keyed content features can recover targets that transition retrieval misses, particularly tail tracks. Freeze existing catalog hash and 450-query panel; compare legacy graph/BM25 and positive-evidence graph/text/tag/acoustic channels with equal candidate budgets of 100 and 500 per slot. Record unconditional and conditional recall, joint availability, isolated/tail support, overlap, paired bootstrap intervals and local timing. Tags and acoustic similarity are hypotheses, not established musical compatibility. No final test or AWS use. Append measured outcomes after student push.

### T14 — measured outcome (928afd3)

Graph+Tags K500 recall 25.67% vs legacy 19.11%, graph 21.44%, MostPop 19.44%; graph+metadata+tags joint retrieval 52/450 vs graph+tags 50/450. Acoustic retrieval failed; all methods 0/8 isolated targets. Smoothed graph advantage may reflect prior backfill. [Detailed review](html_evidence_review.md). [Actual results](https://github.com/rayyanpasha89/playlist-bridge/tree/928afd3e2a54af29b129d26d200ddf76fc7dd2c6/experiments/results/modality_ablation_full_q450).

## T14b — confound audit and retrieval decision gate

Code ready, measured outcomes pending. Before new graph models or AWS: compare popularity+tags to graph+tags, evidence-ranked graph with explicit popularity fill, rare-tag filtering and binary tag weighting, using same catalog/panel and K100/500. Audit raw rejected Last.fm weight reasons, report conditional same/different-artist performance, paired effects against strong controls, and retrieval-only exact top-five bridge at depth 20. Retain results even if no improvement. Do not tune many thresholds on reused validation. After this gate, prioritize joint retrieval/ranking and freeze a candidate configuration before fresh confirmation; do not perpetually expand EDA.

### T14b — measured outcome (a61619d)

Graph+Tags vs Pop+Tags at K500: 231 vs 227 hits, interval includes zero; joint 50 vs 48. DF>=3 reduces vocabulary by 70.36%, retains 99.23% tagged tracks; 236/900 hits with graph fusion, accuracy gain uncertain. 292,127 zero weights and 2 empty tags explain rejected associations. Different-artist recovery far below same-artist; no isolated recovery. All hybrid retrieval-order decoders zero exact top5, tags alone two. [Evidence](https://github.com/rayyanpasha89/playlist-bridge/tree/a61619d3cec5f36e237a46710fdd989b36fe1418/experiments/results/retrieval_controls_full_q450). Stop superficial channel tuning.

## T15a — joint bridge retrieval and decoding (implementation checkpoint)

Fixed full catalog, same development queries; compare tags, popularity+tags and graph+filtered tags; enumerate observed directed three-hop paths using training transitions only and augment fixed K=500 slot pools with up to 100 distinct path-derived candidates. Compare independent rank product, legacy decoder, smoothed Markov conditional path likelihood and rank-product plus middle-edge lift on shared candidate pools at depths 100 and 500. Report joint recall, exact ordered hit@5/10, MRR@10, observed path support and local latency; no hidden labels supplied to candidate generation. Code ready, results pending. Exact recovery is historical reconstruction, not proof of listener satisfaction. Day 8 structural/PPR experiment remains separately pending. No final test or cloud provisioning.

### T15a — implementation correction

First local test gate: 21 passed, 1 failed (Python lists indexed by NumPy array in rank_scores); SciPy broadcast-array FutureWarning also reported. Experiment correctly not started. Normalize pair IDs to arrays, validate aligned inputs, handle zero budget, copy broadcast indices before sparse indexing. Retain original failing regression and add stable-sort/nonfinite checks. Targeted equivalent ranking and sparse-index checks passed in assistant environment, including 250,000 scores; full Mac test and experiment pending. No metrics or model-policy changes.

### T15a — measured outcome (168171b)

447/450 queries have observed three-hop paths, only one contains the true pair. Path augmentation gives no additional K500 candidate hits. Markov recovers 1/450 exact top5 vs tags-only independent 2/450; no demonstrated improvement. [Measured results](https://github.com/rayyanpasha89/playlist-bridge/tree/168171bd35b2004872624f9b1baeb7b221b92932/experiments/results/joint_bridge_full_q450). Reject fixed Markov/path augmentation as default.

## T15b — supervised ranking checkpoint

Code ready; results pending. Split original training period internally: early 80% of training playlists build fixed transition and popularity features; late 20% generate deduplicated historical query examples, excluding early windows. Use the same early behavioral snapshot at validation to avoid feature leakage or train/serve mismatch. Full training song universe and retrospective metadata are held fixed (transductive, not strict as-of metadata). Compare original pool rank, logistic regression and histogram gradient boosting on the same graph+filtered-tag K500 pool. Sample negatives only from retrieved non-targets; no injection of labels. Report training support, position ranking, joint depth and exact top-five, including paired effects; test simple learned slot product and middle-edge feature as separate challenger. No independent test accessed, no AWS. Day 8 PPR remains pending.

### T15b — measured outcome (89d523d)

806/3,000 training hidden positions naturally retrieved, 40,300 sampled non-targets. On shared prefix pools, baseline/logistic/boosting recall@10 3.11/2.89/2.00%, joint depth100 25/13/12; zero exact top5 or top10 for every tested decoder. Reject current learned rankers as defaults. [Measured results](https://github.com/rayyanpasha89/playlist-bridge/tree/89d523dcf6c241263fe01f9f9faaa753b047216a/experiments/results/supervised_bridge_full_q450). Candidate-conditioned training selection is a plausible limitation, not experimentally established causality.

## T15c — Day 8 graph candidate generation gate

Code ready; local results pending. Run existing structural (common neighbors, Jaccard, Adamic–Adar), directed walks and PPR at full 85,051 catalog and K500, with full-history graph+filtered tags and popularity+filtered tags controls, fixed PPR restart .2 fusion challenger and matched-fill diagnostic. Measure joint retrieval, tail/isolated targets, coverage and local p95. Same reused validation cohort; no final test. Do not assume graph utility. After reviewing these results, prepare versioned graph node/edge exports and parity workload for the course ingestion milestone. Neptune provisioning deferred pending explicit cost-controlled deployment decision. No AWS changes.

### T15c — measured outcome (814ed0a)

AA 29.56% individual recall@500, 51/450 joint, zero tail hits; PPR+DF3 27%, 56/450 joint, no reliable joint improvement vs direct+DF3 and 3.8x local p95. [Results](https://github.com/rayyanpasha89/playlist-bridge/tree/814ed0a4ec8c7fa3396411dbfe6adafbc4c2e030/experiments/results/day8_graph_c85051_q450_k500_multimodal). Retain AA as challenger and PPR for demonstration only. No final test.

## T16a — graph export and parity preparation

Code ready, local validation pending. Freeze exact catalog checksum for ingestion snapshot; export Track, snapshot-local Curator, Artist and DF>=3 Tag nodes, directed NEXT_TRACK and SKIP_TRACK, SELECTED, PERFORMED_BY, HAS_TAG edges with numeric weights. Local-only CSVs, checksums, endpoint referential validation, deterministic parity fixtures for direct transitions and single-anchor AA. No real user names, raw tag text or title text in graph CSV. Playlist/position layer deferred because benchmark uses aggregated graphs; this export is not a full raw playlist archive. No AWS resources or uploads yet. Review export counts, costs, permissions and dataset terms before provisioning.

### T16a — measured outcome (5fb4b1a)

Local pb1 validated: 175,722 vertices, 2,868,316 edges, 293,336,165 CSV bytes, six private fixtures. [Manifest](../experiments/results/graph_export_v1/manifest.json). No cloud load yet.

## T16b — AWS preflight checkpoint

Status: read-only preflight requested; no provisioning. Intended profile default, Mumbai ap-south-1; use dedicated resources, never other projects' buckets or security groups. Confirm available subnets/AZs, S3 gateway endpoint and orderable instance versions; verify credits and permission for source-derived data before private upload. Proposed single writer, IAM authentication, TLS, private endpoint, scoped loader role, controlled in-VPC access. Cost estimate is not a hard cap; no out-of-pocket guarantee. Neptune stop automatically restarts after seven days. Deletion/cleanup plan before creation.

### T16b — observed read-only preflight (Dec 9)

User terminal reports default subnets in ap-south-1a/b/c, each with 4,091 available IPv4 addresses; S3 VPC endpoint and Neptune cluster list commands return no rows. This establishes read access and available default subnets, not write permissions, available quotas or authorization. Prefer dedicated project VPC and route tables rather than modify shared defaults. Propose isolated single-writer stack, no NAT gateway, S3 gateway endpoint, controlled EC2 client with no inbound access. Await explicit approval of first-session credit target; actual charges and credit eligibility must be checked. Synthetic fixture smoke test first; full source-derived upload only after permission confirmed. No resources created.

## T16c/T16d — research reset and neural retrieval (Dec 9)

User requested stronger evidence across EDA, preprocessing, feature engineering, statistics, retrieval, model development and cold start. Retire subjective completion percentages. [Measurable research gates and literature](research_quality_gates.md). Local graph export remains a versioned engineering artifact; AWS paused. T16c code ready: training-only order/feature contrasts, curator/playlist support, endpoint ambiguity. T16d code ready: sampled neural endpoint retrieval, ID-only vs tag-content hybrid, full-catalog exact evaluation and strong controls. No results yet. First run T16c; inspect evidence before interpreting T16d. New cold-start cohorts and final confirmation remain pending. Record failures as well as improvements.

### T16c/d — measured outcomes (26af0cf)

[Behavioral contrasts](https://github.com/rayyanpasha89/playlist-bridge/tree/26af0cf6b2b8a233fc898fe6121bed6903568ecb/experiments/results/behavioral_validity_training): 44,997 matched playlist contrasts; within-playlist adjacency adds small tag/artist/loudness differences, no clear tempo/key distance difference. 42,901 tracks in four-track windows, 42,150 outside. [Neural retrieval](https://github.com/rayyanpasha89/playlist-bridge/tree/26af0cf6b2b8a233fc898fe6121bed6903568ecb/experiments/results/neural_bridge_full_q450_e5_s82): ID 14.89%, hybrid 25.67%, AA 29.56% K500; zero neural exact top-five. Initial neural architecture not adopted. Training loss alone not evidence of generalization.

## T16e — playlist context and Item2Vec comparison

Code ready, execution pending. Use full training playlist membership matrix (distinct songs, no user identifiers exported) and compare playlist-level common neighbors/AA to curator AA. Train two skip-gram negative-sampling representations using the same anchor occurrences and equal positive-pair counts: adjacent in intact segment vs random distinct track in same playlist (co-membership, not fabricated adjacency). Shared fixed hyperparameters; normalized input+context embeddings; compare exact cosine retrieval and fixed AA+tags/embedding+tags fusion, K100/500, same reused validation panel. Report support, parameters, losses, timing, tail, window-unsupported, joint and exact recovery; no claim that this is a full transformer. Test gates, separate fresh cohort design before tuning further, no final test and no AWS.

### T16e — measured outcome (31abe2d)

446,882 matched positives per Item2Vec model; local/broad 17.67/16.00% K500 despite wider support. Curator AA+tags 30.67% K500, 59 joint; playlist common 29.11%, 60 joint; playlist AA+tags 16.11% K100 and 33 joint. No reliable AA+tags gain vs AA at K500; exact bridges remain rare. [Measured results](https://github.com/rayyanpasha89/playlist-bridge/tree/31abe2d6d6bcc7c8760426cdf82329b06fdccf97/experiments/results/playlist_context_full_q450_e5_s83). Preserve negative neural results. [Presentation discovery register](presentation_discoveries.md) curates slide-ready claims, visual concepts, caveats and evidence.

## T16f — validation cohort design

Code ready; no scores yet. Reconstruct original fixed 450-query panel from raw validation playlists and verify exact hash; exclude its source playlists from new cohorts. Sample up to 600 additional head-endpoint queries and up to 600 queries with at least one endpoint outside top2500, disjoint by playlist and raw window. Report availability, tail, artist, isolated and window support; store private encoded panels locally. No test period scoring or labels used for model fitting. Same validation time range, not independent external confirmation; unknown earlier panel usage remains a limitation. Freeze cohort definitions and primary comparisons before further model tuning.

### T16f — measured outcome (d855687)

Original panel hash replay verified; 600 additional head and 600 broad queries. Availability 92.89/91.33/82.50%; pair ceilings 86.67/84.50/68.33%; broad tail share 31.33% vs original 19.89%. [Evidence](https://github.com/rayyanpasha89/playlist-bridge/tree/d8556874678656f2e3585dfc198dd95565d001a6/experiments/results/cohort_design_v1). Disjoint playlist/window design, same validation period; not untouched final test.

## T16g — frozen cross-cohort classical benchmark

Code ready, no scores yet. Primary comparison curator AA+DF3 tags vs popularity+DF3 tags on broad joint recall@500; fixed RRF constant60, per-channel 2K pools, endpoint weights 2:1, no tuning. Secondary playlist common, playlist AA+DF3, curator AA, tags, MostPop. Same rank-product depth100 decoder; K100/500, conditional and unconditional recall, exact hit5/10, paired intervals, tail/isolated and local timing. Report original and new cohorts separately. Do not use new cohorts as repeatedly tuned development panels. [Frozen protocol](cross_cohort_protocol.md). No final test or AWS.

## T16h — compute acceleration checkpoint (Dec 9)

User reports 20 GPU cores on Mac. Add explicit auto/cpu/mps/cuda device selection, dense Adam on GPU (not equivalent to CPU SparseAdam), batch-size and CPU-thread controls; keep original results and frozen cross-cohort code unchanged. Synthetic identical dense workload and batched full-catalog scoring benchmark with numerical parity and synchronized GPU timings. No measured GPU speedup yet; sparse CPU operations remain CPU. Record backend, optimizer, batch, parameter counts, throughput and driver allocation (not peak). Compare actual device variants separately; no automatic CPU fallback for explicitly requested MPS. Code ready, Mac test pending. No AWS.

### T16g/h — measured outcomes (d09faa7)

[Cross-cohort benchmark](https://github.com/rayyanpasha89/playlist-bridge/tree/d09faa76e86fb0a0062b18151041872117627b3f/experiments/results/cross_cohort_v1): preregistered broad joint delta curator AA+tags vs popularity+tags +2.33 pp [1.00,3.67], 47 vs 33/600; additional head +3.67 pp [2.00,5.50]. Broad playlist AA+tags 49 joint, 70/376 tail; tags 5/24 isolated. Exact bridge recovery still rare. [Compute](https://github.com/rayyanpasha89/playlist-bridge/tree/d09faa76e86fb0a0062b18151041872117627b3f/experiments/results/compute_backend_v1): MPS +7.33% synthetic dense training throughput, slower batch64 score p95, numerical parity. Further neural tuning restricted to original development panel; new cohorts already exposed.

## T16i — latent features and masked transformer architecture control

Code ready, execution pending. Fit 64D playlist-membership SVD and 64D weighted tag SVD on training catalog only; compare fixed cosine, endpoint MLP and two-block four-head bidirectional masked transformer using identical frozen features, sampled classification positives/negatives and training windows. Both heads predict hidden slots; no claim of fully joint likelihood. Dense MPS training and full-catalog scan; stable CPU sorting and common rank-product decoder. Fixed fusion with AA+tags challenger, report K100/500, conditional recall, joint hits, exact hits, support, training curves, latency and parameter counts. No new cohort tuning, no test, no AWS. Real unseen-item catalog and joint decoding remain pending.

### T16i — measured outcome (54ec357)

[Results](https://github.com/rayyanpasha89/playlist-bridge/tree/54ec357a7f99597b9e58ed2651b4b8cdd9189ff2/experiments/results/masked_bridge_full_q450_e10_s86_mps_b512). MLP+AA+tags K500 33.56%, 74/450 joint; AA+tags 30.67%, 59 joint. Paired joint gain +3.33 pp [1.33,5.56]. Transformer hybrid 33.11%, 71 joint; lower training loss, no reliable standalone gain over MLP. Exact top10 zero for both neural hybrids. Single seed original development only. Retain MLP hybrid for subsequent confirmation, no production selection.

## T16j — genuine unseen-item catalog audit

Code ready, no results. Build strict full-MSD catalog from independent source mapping and SQLite agreement, not from validation targets; keep original behavioral universe, append eligible metadata-only songs. Store local candidate catalog, hash it; replay raw original panel against existing checksum, audit newly available target positions and pair ceilings, positive tag support on original unseen IDs. No validation labels used for catalog admission, no new cohort or test scoring, no AWS. Retrospective metadata availability only, not proof of historical release-time availability. This is an eligibility audit, not cold-start retrieval performance.

### T16j — measured outcome (ee59e6b)

[Independent catalog audit](https://github.com/rayyanpasha89/playlist-bridge/tree/ee59e6b5a06969e6f188ca53d16f48127dc37598/experiments/results/unseen_catalog_v1): 998,453 combined candidates, 913,402 new metadata-only tracks. 63/64 unseen positions eligible, 55 positive-tag support, pair ceiling 449/450 vs390/450. No retrieval claim.

## T16k — expanded-universe retrieval and sandbox preflight

Code ready, execution pending. Train-only tag DF3 vocabulary/IDF, exact sparse cold scores over independently admitted metadata-only songs, original development only. Compare warm-only tags and AA+tags with expanded tags and same hybrid, fixed K and fusion; audit old baseline replay and genuine unseen hits/warm displacement. No test. Read-only optional OpenSearch root information API, interactive credentials, HTTPS validation, no endpoint/secret in logs or repo. Shared sandbox namespace/permission and data terms must be confirmed before synthetic or real indexing. No new AWS resources.

### T16k — measured outcome (2a55c9c)

[Results](https://github.com/rayyanpasha89/playlist-bridge/tree/2a55c9caeb2e29b3eee49da036a4b92079574198/experiments/results/cold_retrieval_v1): expanded tags recover6/64 genuine unseen; expanded AA+tags4/64 but total K500276→246 and joint59→58. Warm displacement and ~3.18x local hybrid p95. Retrospective metadata only. Reject unrestricted expansion as default.

## T16l — warm/cold allocation control

Code ready; execution pending. Fixed quotas5/10/20%, exact cold-only tag rank and existing warm AA+tags, stable interleave, same K100/500, fill shortfalls where possible. Replay original expanded controls; report realized cold-slot fraction, unseen/known/tail hits and paired intervals vs warm hybrid. No additional cohort or test tuning, no AWS writes. OpenSearch sanitized preflight result still outstanding.

### T16l — measured outcome (03ae99c)

[Quota results](https://github.com/rayyanpasha89/playlist-bridge/tree/03ae99cf323a58ce5118397bf1d1b79fc4a45899/experiments/results/cold_quota_v1): K500 warm/5%/10%/20% recall30.67/30.44/29.78/28.56%, joint59/57/58/57, genuine unseen0/1/2/3 of64. Unrestricted hybrid27.33%,58 joint,4 unseen. Five-percent allocation limits warm displacement but not proof of equivalence; all hybrid exact top10 zero. Local exact scan remains ~105ms p95.

## T17a — defense readiness and connected local baseline prototype

[Readiness checkpoint](defense_readiness.md) as of measured commit 03ae99c: 61.2% weighted planning readiness, 74.7% research subtotal. Code ready: local Streamlit track search and verified classical AA+DF3 tags policy, independent rank-product pair selection and observed transition counts. No claims of musical coherence or final model, no cloud/feedback writes. Test locally and capture real examples; freeze independent evaluation and improve decoder next. No final slides yet. Ingestion permission and sandbox status outstanding.

## T17b — reproducible neural serving and ordered ranking

Code ready, execution pending. User screenshot confirms UI startup only. Train fixed MLP configuration on MPS, export private checksummed features/model weights, reload and verify scores. Compare independent rank product with learned directed middle compatibility and fixed MMR at equal K500, decoder depths100/500, original development only. Report actual pair metrics and beyond-accuracy results, deterministic smoke cases, local timing. No final-test access or cloud writes. Readiness unchanged until measured results.

### T17b — measured outcome (f5ed028)

[Results](https://github.com/rayyanpasha89/playlist-bridge/tree/f5ed028e9fb0b74bc0add947fdee77aac4f83af6/experiments/results/serving_rank_e10_s86_mps_b512): seed86 MLP snapshot reload parity, four backend smoke cases, K500 302/900 and74 joint replay. All pair rankers zero exact top10; learned middle and MMR no clear partial-match gain. Latent ILD/track Gini not original charter artist metrics. Reject middle default. Readiness remains61.2%.

## T17c — master completion plan (planning only)

[End-to-end plan](master_completion_plan.md) reconciles charter, actual evidence, P0–P10 task dependencies, metric definitions, scope/stop rules, dates, security and final defense. No new experiment in this checkpoint. P1 shared charter metrics/evaluator next; P4 access confirmation parallel. 

## P1 / T17d — Charter-aligned quality and destination-awareness audit

Code ready, execution pending. Use existing private seed86 snapshot (no retraining), restore distinct-slot NDCG/MRR/Hit@10, exact Hit@1/5/10, artist Jaccard ILD@5, artist Gini and novelty, coverage, p50/95/99. Matched alternate-destination diagnostic compares true vs substituted D with identical exclusions and fixed K100; controls match rank band and tag presence, no target-label selection. Test same-catalog opener and hybrid controls, fixed rank-based artist MMR penalties, verify original AA and MLP retrieval replay. Original development only, no final test. The shared policy will be used for UI in P2 after review. No cloud writes or readiness increase.

### P1 / T17d — measured outcome (5410f7c)

[Results](https://github.com/rayyanpasha89/playlist-bridge/tree/5410f7c05c949bc26eb95bb27ecdd2aa799a0fb3/experiments/results/charter_eval_v1_mps): destination substitution reduces neural Recall@100 17.56→10.56%, paired delta7pp [5.00,9.33]; AA delta4.11pp [2.44,5.89]. All450 matched, zero incidental exclusions. MMR .25 ILD .4066→.5827, NDCG loss .000402, unchanged coverage2.53%/Gini .98837. Exact neural top10 zero. Development only.

## P2 — Shared local application and serving parity

Code ready, execution pending. Use the verified seed86 snapshot, P1 retrieval/decoder/MMR, actual channel rank and RRF evidence, explicit classical fallback, user controls, search and latency breakdown. Backend smoke across six deterministic cases and all supported modes plus 200 warm requests; manual browser check remains required. No cloud or cold serving claims. P3 temporal/data freeze follows after review.

## P2b — automated Streamlit regression

Code ready, not executed. Nine fixture UI tests, one opt-in actual-catalog UI test (seven configurations), stable widget keys, stale-result invalidation, sanitized aggregate evidence. AppTest simulates widgets; does not render browser pixels. Assistant dependency installation blocked; student runs one regression command plus pending backend benchmark. No readiness credit until verified.

### P2/P2b — measured outcome (e8cfaea)

[UI regression](https://github.com/rayyanpasha89/playlist-bridge/tree/e8cfaea4d1c8bf7042f6a20957e3fa3698f75e68/experiments/results/app_ui_regression_real_mps_66aef81e) 10/10 passed, actual snapshot; [backend benchmark](https://github.com/rayyanpasha89/playlist-bridge/tree/e8cfaea4d1c8bf7042f6a20957e3fa3698f75e68/experiments/results/app_integration_v1_mps) 84/84 parity and five valid alternatives, 200 warm requests p95 46.70ms, initial load8.50s. Functional UI verified, browser pixels/cloud not tested. G9 local smoke checkpoint closed; readiness63.6%.

## P3a — Temporal drift and recency ablation

Code ready, execution pending. Annual playlist/track/artist/curator/edge support, adjacent-year Jensen-Shannon drift and top1000 Jaccard. Original training only; earlier 80% prefix fit and later internal panel up to1000 known-head endpoint queries, prefix-only catalog, raw window dedup. Static, recent365 and half-life365 weighting separated into graph/prior components, same budget100/500, fixed smoothing, paired intervals. Primary exploratory contrast graph decay both vs static recall@100; no automatic temporal adoption, no original validation/test scoring, no cloud.

### P3a — measured outcome (676b309)

[Results](https://github.com/rayyanpasha89/playlist-bridge/tree/676b309083763bb5aba3bf3cba8cf76c10ec2630/experiments/results/temporal_drift_v1): 1,000 later internal queries; primary graph decay K100 6.75 vs7.05% static, delta -.30pp [-.75,+.15]. Keep static. Recent window reduces track support74,520→44,740 and edge support230,051→86,284. No original validation/test scoring.

## P3b — immutable candidate bundle and data lineage

Code ready, execution pending. Raw/derived hash and graph integrity checks; reconstruct warm behavior and DF3 tag features, numeric/identity contracts, private immutable bundle, 60 candidate/rank parity cases without raw rebuild at reload. Environment inventory, no final promotion, model retraining or cloud. User prioritizes ML quality and MLOps; defer UI.

## A0 — AWS MLOps planning and read-only probes

Code ready, execution pending. User accepts AWS MLOps architecture; no resource writes or costs authorized. See [AWS MLOps plan](aws_mlops_plan.md). Local P3b result not yet visible in main; do not mark as verified. Run sanitized probes in approved profile, verify credit and data permissions before synthetic job. No model quality or readiness change.

### A0 — student-reported measured outcome

All five read-only probes succeeded in Mumbai (754d74c). [Sanitized record](evidence/aws_preflight_2026-12-10.json). No writes; permissions for creation, cost/credits and data transfer remain open. P3b results locally untracked, pending publication and review.

### P3b — measured outcome (5efa2fd)

[Results](https://github.com/rayyanpasha89/playlist-bridge/tree/5efa2fd604917f7f3d56ac765d7817e098c68997/experiments/results/pipeline_bundle_v1_772dbdc9_mps): 14 checks and60 parity cases passed, zero score error; 2.21GB audited,172.82MB warm bundle, feature reconstruction7.376s, standalone reload0.291s. Different stages, not a controlled startup comparison.

## P3c — isolated raw preprocessing replay

Code ready; execution pending. Rebuild strict/multimodal/cold catalogs from verified raw inputs in isolated directory; compare three byte hashes and four sparse fingerprints. Same-platform version checks, no overwrite, no new model scores, no cloud. User defers AWS MLOps provisioning until deployment week, target one short active window.

### P3c — measured outcome (16e488c)
[Results](https://github.com/rayyanpasha89/playlist-bridge/tree/16e488cdee9db0547dab81331f512f3098dbd36b/experiments/results/raw_rebuild_v1_d43f516a): five raw sources, three byte hashes, four matrix fingerprints and six stages matched,53.275s total. Same environment. No model retraining.

## P5a — matched negative sampling and order-sensitive objective
Code ready; fixed frozen latent features, architecture, seed86, epochs10 and shared sampled candidate pool; uniform256 vs hard256 with common observed-positive masks; hard256 plus swapped-order softplus contrast. Original development only. Private candidate artifacts, replay existing reference metrics, report signed metrics and paired intervals; no promotion or final test.

### P5a — measured outcome (6e6d716)
Hard256 vs uniform256 K100 -.56pp [-1.44,+.33]; swap auxiliary NDCG +.00035 [-.00117,+.00195]. All exact top10 zero; retain full reference. [Evidence](https://github.com/rayyanpasha89/playlist-bridge/tree/6e6d716954bd8f2699c098285e9f1d397cbf17ca/experiments/results/objective_tournament_v1_mps).

## P5b/P6a — candidate-aware ranking and seed robustness batch
Code ready; prefix-only retrieval model fit, natural vs injected training groups, linear/HGB pair utility, rank-product/Markov/lift controls, fixed K100/500/depth100, artist MMR comparison, three full seeds (86 reference,87/88 refit), seed/query conditional paired analysis. One command tests and publishes completed aggregate results. No final test or cloud. No readiness change before execution.

### P5b/P6a — measured (7e6aec9)
[Evidence](https://github.com/rayyanpasha89/playlist-bridge/tree/7e6aec9fea387ebb8f8986f5cfa81a418f9d7d12/experiments/results/pair_ranker_robustness_v1_mps): three full seeds, independent mean K10017.11% recall, .025745 NDCG, HGB -.009558 [-.016515,-.002705], reject. Injected positives did not help. K500 decoder depth100 excludes ~half jointly retrieved queries. MMR stable diversity gain without exposure reduction.

## P5c/d — cold transfer and exposure batch
Code ready; reconstruct seed86 tag basis, ridge content-to-collab mapping, warm mapping-only holdout, full independent metadata-only supported universe; fixed quota sparse/neural/projected fusion. Separate warm popularity penalty x MMR with display and charter exposure, paired quality trade-offs. Original development only, no AWS/final test. One command.

### P5c/d — measured (c607ffe)
[Evidence](https://github.com/rayyanpasha89/playlist-bridge/tree/c607ffe95881baa35a990d492e574698fbb37d22/experiments/results/cold_transfer_exposure_v1_mps): mapping cosine .38857 vs .28170 mean, no cold retrieval improvement; retain warm. Strong alpha .7 improves Gini but substantial relevance cost, moderate penalty remains candidate, no promotion. F32/F33.

## P3d — data utilization and short-context supervision
Code ready, pending execution. Audit raw vs supplied segments, duplicate/missingness strata and support. Prefix-only matched frequency/curator weights and window-edge vs all-edge auxiliary training. Internal later training panel, no original dev/test scores. Separate one-command runner. No cloud or UI.

### P3d measured (38e78ea)
[Results](https://github.com/rayyanpasha89/playlist-bridge/tree/38e78ead5b433db08d6cbae91f0e003b2bc05e6b/experiments/results/data_utilization_v1_mps): exact segment fidelity, 26,769 extra adjacent-only tracks, matched auxiliary K100 -.033pp [-.267,+.200]. Retain unique objective. F34.

## P6/P8 protocol
Release candidate fixed seed86 K100 MMR.25 alpha0. Freeze/audit code ready; separate later panel construction with historical Day6 replay and source/window exclusion. No scores until explicit confirmation after review. No AWS.

### P6 — measured release freeze and historical exposure audit (8428defc)
[Evidence](https://github.com/rayyanpasha89/playlist-bridge/tree/8428defcd87152752afa8c6d6734336fee1b7a8c/experiments/results/release_freeze_v1): 1000 exposed pilot sources recovered/excluded, 3226 eligible sources, 1000 new queries; head17/broad983; zero overlaps against replayed exposures and earlier sources. No scoring. Undocumented exposures cannot be ruled out. P8 explicit one-time scoring wrapper ready, frozen code unchanged, no AWS.

### P8 — frozen later-period evaluation measured (e853943)
[Evidence](https://github.com/rayyanpasha89/playlist-bridge/tree/e853943963833a5bbe407983f2fc00c65bb76dea/experiments/results/protected_evaluation_v1_mps): 1000 queries, 983 broad endpoint, release K100 recall9.95%, NDCG .013184, joint33, exact top5 zero/top10 one; K50020.45%, joint91. Four measured charter targets met, two missed, cloud latency pending. Known-target ceiling74.35%, 513 unseen misses. MMR diversity improvement without rank-slot Gini reduction. No repeated scoring or post-test tuning. [Model card](model_card_warm_v1.md). AWS deferred.

## P9a — local deployment rehearsal
Code ready, not executed. Frozen bundle API and CPU/MPS parity, bounded requests, aggregate monitoring, synthetic activation/rollback, local loopback latency and contention. No protected scoring, no cloud writes. See [deployment window runbook](deployment_window_runbook.md). Evidence will be published separately from frozen research dashboard.

### 15 December 2026 · P9a and Day 11 local evidence

- 5883515 records [P9a](../experiments/results/deployment_rehearsal_v1/REPORT.md). CPU and MPS agreed for 200/200 label-free orders. Contention pushed local p95 above 150 ms on both. Preserve the serial server for reference checks only.
- 7cca2fd and a8091fe implement isolated training lineage checks, graph conversion and Workbench, hybrid mapping and bulk streams, then development comparisons. The [aggregate evidence](day11_data_report.md) reconciles the graph self-links and supports inner product over cosine. MLP + lexical + transitions failed to beat the frozen diagnostic. Local FAISS at 99.811% neighbour recall@500 is a diagnostic on reused validation queries.
- 85869da strengthens scope checks, loader receipts and failure reporting. Local tests passed. [Service evidence](../experiments/results/day11_stage1_v1/integration_gates.json) distinguishes the missing loopback service from the intentionally disabled cloud client. Await independent prefix assignments, terms, capacity and scoped approval for classroom smoke testing. No protected scoring or live ingestion.

### 15 December 2026 · Authenticated classroom preflight

26b5634 isolates GET / from index operations. The [read-only check](../experiments/results/day11_stage1_v1/classroom_preflight.json) confirmed OpenSearch 2.19.0. The assigned Neptune writer was available and Workbench was stopped. Role metadata was restricted. No ingestion, service start or retrieval timing occurred in this check.

### 15–16 December 2026 · Classroom search and the aligned ranking ladder

- Synthetic and representative OpenSearch ingestion on December 15 preceded the December 16 warm readback. The Workbench needed a covered restart. A typed GraphSON response interrupted the initial pre-load check. Strict decoding and checkpointed collection are recorded in 285cb08.
- 63415ca adds Cornac controls, a fixed same-pool comparison, a training-prefix logistic model, MMR and popularity diagnostics. 7a70a64 adds Streamlit routes and tests. [Development evidence](../experiments/results/sprint6_v1/REPORT.md) and [talk track](sprint_defense.md). No test-panel rerun or release change.
- The scoped warm graph loaded once in 1,462 seconds. Verification recovered using its original receipt. Single-scope totals, label counts, three paths and direct and two-hop fixtures passed. Keep loader statements distinct from graph elements.
- A separate sequential Workbench probe matched 900/900 ordered, weighted direct neighbor sets. Development p95 was 44.43 ms for one scoped traversal. All private target labels remained on the Mac.
- Final regression suite with MPS and the real UI opt-in passed 133 tests. The loopback agent checked both classroom search rankers, the cold route and the anonymous path. No joint VPC application was deployed.

### December 16 · Two additional validation samples

- Verified GitHub main at d686916 for the earlier scoped publication. The classroom identity could not list instances. Joint private hosting remains blocked on identification of the existing authorized host.
- eb8fd5d locked EXP-84. The separate prefix-trained scorer in 4c13fcc improved K100 recall by 4.85 points on 1,000 disjoint validation playlists. Nine million candidate observations preceded sampling. No previously measured reference panel was rerun.
- 9f00e54 locked EXP-85. The next 1,000 sources showed a 3.45-point gain with the same model and a discovery trade-off. The [results and error analysis](../experiments/results/quality_v1/REPORT.md) explain both samples. A second server on loopback verified the optional demo and was stopped. The primary local app remained available.

### December 16 · Interim review rehearsal

The [eight-minute walkthrough](interim_walkthrough.md) and [handout](../output/pdf/Playlist-Bridge-Interim-Review.pdf) join existing results without a new training or scoring run. The live read checked the warm mapping and 85,051 documents and returned both artist/title and vector matches. One example at 12:31 IST took 121.36 ms and 1,237.42 ms client-side respectively. These individual observations are not percentiles. The assigned Workbench was stopped during preparation. The local graph illustration uses a previously verified fixture. The prepared notebook magic was not exercised during this rehearsal.

### December 16 · Joint recovery and fusion review

The ledger-only [pair audit](../experiments/results/quality_v1/pair_audit.json) accounted for all 998 failures per sample. The classroom [depth audit](../experiments/results/quality_v1/depth_audit.json) preserved the original K100 hash with compact RRF. One new read-only search smoke request returned five alternatives. The [review notebook generator](../deployment/sprint/review_notebook.py) produced a local, private four-query copy with valid notebook schema. No notebook upload or new graph execution.

### December 16 · Training-only follow-up

Committed d7c144a before EXP-88. Two separate prefix-based fits and one later training check completed locally. [Paired results](../experiments/results/quality_v1/context.json) improved early song ranking but failed the prespecified joint-recovery criterion. No evaluation panel or serving policy changed.

### December 16 · Pair retention decision

Protocol 1108384 preceded [EXP-89](../experiments/results/quality_v1/retention.json). The new selection rule retained 96/1,322 complete pairs, matching the archived count with six changed outcomes. Closed the comparison under the stated rule. All 156 tests passed with the real UI enabled.

### December 16 · Evening checkpoint

[CPU bundle](../experiments/results/sprint6_v1/cpu_serving.json) at 11b123b, scoped [live transport](../experiments/results/sprint6_v1/transport.json) at baec714 and compact [CPU comparison](../experiments/results/sprint6_v1/compact_cpu.json) at efab97e. Live search remains above target. Recovered missing stage ranks without refitting EXP-84. Protocols 4bd3df0, 0e36799 and 9aca834 preceded their respective directional, matched sampling and display tests. [Results](../experiments/results/quality_v1/REPORT.md#exp-92--where-does-the-correct-pair-disappear) at 5a7fde8. All experimental promotion gates failed. [Study preparation](listener_study.md) at dd29f5a has zero listener observations. Full suite passed 172 tests with the real app enabled. No change to frozen source or protected evidence.

### December 16 · Final pair test, portability and subgroup review

- 8b38713 fixed the [full-matrix comparison](coupling_protocol.md). EXP-98 at 9913d9d reproduced the original 1,322 training controls. The balanced score lost one net shortlist hit. Keep independent order and close the comparison.
- EXP-99 at bbf4d2f verified [129 matched CPU outputs](../experiments/results/quality_v1/cpu_portability.json) without the raw archive. No transfer. fd605c8 assembled the [67-row comparison](../experiments/results/quality_v1/defense.html) from existing aggregates.
- acecac1 pinned the [listener assignments](../experiments/results/quality_v1/study_design.json), added preference counts by side and tested consent, anonymous storage with temporary fixtures, and preview without writes. There were no human observations.
- cc2b7ba fixed the [artist audit](artist_audit_protocol.md) before the join. EXP-100 at a67e721 measured a development gain of 42 positions in 588 different-artist playlists. Zero exact successes for either route. At 3eefbb6 a typed read-only verifier reproduced all results and checked both source versions. The [original evidence](../experiments/results/quality_v1/artist_audit.json) remains unchanged. The full real-UI suite passed 187 tests in 31.34 seconds.

### December 16 · From candidate improvements to displayed outcomes

- c786834 then 1fbb595, EXP-101. Conditional artist prediction lost six cross-artist targets on the same union. The secondary matched association favored multiple sources.
- a13c2fe then c6e55c8, EXP-102. New endpoints on either or both sides produced five bridges on every internal case. Joint retention fell from one to zero. Keep the explicitly labeled fallback.
- ab19973 then 8d6b195, EXP-103 and EXP-104. [Two archive checks](archived_checks_protocol.md) found 239 shared curator names and a positive clustered retrieval gain. Ideal overlap of recorded search durations still missed 150 ms. No additional requests.
- e79976d, 46f1457 and dbddb08, EXP-105. The first projection check stopped before fitting. Documented the near-zero mask, then compared two models on identical sampled candidates. The [unresolved artist context](unresolved_context_protocol.md) missed the primary criterion and lost NDCG.
- c5c5a5f guarded the cascade when the neural resource is absent. c3f84a1 then a8dc217, EXP-106. The recorded improvement in at least one visible correct match was ten playlists per thousand with uncertainty spanning zero. 0caf713 added the [display analysis](../experiments/results/quality_v1/visible.html).
- a81caec exposed the popularity override and session reset and fixed the [cache protocol](cache_protocol.md). 8237afa, EXP-107, matched all 20 CPU request pairs and measured 7.81× median acceleration. Both lab goals missed. A separate real CPU exercise covered all four app modes. The full suite passed 229 tests in 39.30 s.
- At 69d2981 the [technical report](technical_report.md), [printable brief](../output/pdf/Playlist-Bridge-Defense-Brief.pdf) and [rehearsal verifier](../deployment/sprint/defense_check.py) joined the [speaker guide](sprint_defense.md). The suite passed 232 tests in 40.96 seconds, then 233 in 42.41 seconds after adding rejection of an altered PDF. All 13 read-only checks passed. The [static review](sprint_readiness.md#current-local-verification) records remaining findings. No new public release, listener enrollment or jointly hosted result.

### December 17 · CPU portability

- a4571d6 fixed the [installation protocol](cpu_rehearsal.md) and local dependency hashes. 470aacf ran EXP-108 with an isolated Python environment. All 17 outputs matched without raw playlists.
- ac003d5 bound the receipt to the rehearsal and checked archived Day 12 and 13 figures against the original inputs. All 15 checks passed with local servers running. The real-UI suite passed 240 tests in 41.22 seconds.

### December 17 · Artist support and a new recording in bridge five

- bba7727 fixed the [artist ceiling diagnostic](artist_ceiling_protocol.md). ff27af4 verified the two earlier ledgers. One of 583 cross-artist five-row displays contained both historical artists in order. Fixing only the recording choice has little scope.
- ff8b40c fixed the [cold discovery protocol](cold_discovery_protocol.md). cfccf8a recorded both choices before checking the audio summary and resolving the existing sample's unavailable positions. 7e27d1d documented 832 changes, 38 preserved warm matches, zero cold matches and a missed loudness criterion. No independent confirmation.
- c552aaf added a separate [local example](../app/discovery.py) and both read-only archive checks. The final temporary runtime exercise passed seven interactions including a missing strict artist and manual song selection. The real-UI suite passed 257 tests in 86.77 seconds before the figure guard.

- 3a56a96 added the [interactive comparison](../experiments/results/quality_v1/discovery.html) and altered-figure check. The full suite passed 258 tests in 80.97 seconds with all 17 read-only rehearsal checks passing. Both service loads remain the previously recorded classroom runs.

### December 17 · Classroom walkthrough

- EXP-111 reconciled the current compact CPU route with the two classroom candidate digests, measured visible outcomes and added an anonymous five-row trace. One extra successful playlist out of 450 with uncertainty spanning zero.
- EXP-112 accounted for all 38 lost and 33 gained targets at the fusion cut. The [interactive view](../experiments/results/sprint6_v1/walkthrough.html) separates the 327 cross-artist requests from the other 123.
- Prepared the [five-minute speaking script](professor_walkthrough.md), clickable presenter notes and the saved mapping and graph view. The Radiohead and Coldplay rehearsal produced five results for each control. No faculty or participant response, new service run or publication implied.
- At 09:00 IST a separate [read-only classroom check](deployment_window_runbook.md#december-17-morning-check) verified the existing warm index. BM25 and HNSW each returned five songs. At 09:07 IST the filtered count confirmed all 85,051 documents contained vectors. The first vector call took 2,324.42 ms on the client. Keep this observation separate from the previous latency study.
- Around 09:22 IST the assigned Workbench returned matching scoped counts for all nine labels. The Graph tab showed seven paths after replacing a single shared limit with separate limits. At 09:36 the warm search form showed both five-song results.
- [EXP-113](../experiments/results/day14_v1/REPORT.md) added the loopback API, fresh-tab walkthrough and verified click timings. At 79e0f5f the [handout](../output/pdf/Playlist-Bridge-Day14-Timing.pdf) preserves both presets and the remote miss. The real-UI regression run passed 289 tests. All 19 read-only checks passed. No new protected or participant observations.

### December 17 · From model trials to an editable playlist

- **EXP-114–117.** The [encoder](encoder_protocol.md), [transfer](transfer_protocol.md) and [full-list](listwise_protocol.md) plans preceded the [results](../experiments/results/quality_v1/final_checks.md) at ac834ab. Among 2,644 internal targets, lyrics plus walks found 18 more at 100 and eight fewer at ten. The neural ensemble gained seven at 100 over a different restricted comparator but missed the NDCG threshold. Transfer tied the classroom blend on 41 top-ten hits. No model advanced.
- **EXP-118–119.** Plans a14079b and b23d52d, [archived comparisons](../experiments/results/quality_v1/final_checks.md) at e7ba2eb. Shared history identified 220 of 2,000 better-supported cases, with popularity confounding. Ten different tracks improved visible success by 15/1,000 yet lost both prior exact matches. Show counts and offer variety on request.
- **EXP-120.** [Studio](studio.md) at 0f3527a and [browser evidence](../experiments/results/studio_v1/REPORT.md) at 6ab3a3b. All 300 builds completed across six routes with no automatic fallback. The highest fresh-route p95 was 64.7 ms. Separate tests covered editing, privacy, exports and recovery.
- **EXP-121.** [Component protocol](studio_phases_protocol.md) at fa6d7a0, [timing evidence](../experiments/results/studio_v1/REPORT.md#exp-121--where-does-the-time-go) and regression checks at 1965584. Another 30 local builds gave 28.900 ms retrieval and 66.0 ms browser p95. The private verifier at fd521d9 reconciled both primary intervals and nine model variants from stored scores. All 330 tests passed. Retain the earlier remote failure. The [course audit](final_stage_audit.md) connects the measured results to Stages 1–3 and the [creator outcome](studio_value.md).

## December 17 · EXP-122 · Full catalog retained

[Protocol c1ffa2c](studio_retrieval_protocol.md), [implementation 76e702c](../deployment/studio/selection.py) and [results](../experiments/results/studio_v1/selection.md). Exact partial selection and union fusion cut paired local retrieval p95 from 17.47 to 3.58 ms. All 200 cases matched through evidence and all 20 fresh browser builds completed. Adopt for Balanced only. The original CPU adapter and all prior measurements remain available.

## 18 December · EXP-123–125 · The top-100 cut

[Training comparison](../experiments/results/v2_123/REPORT.md) · [Locked design](v2_protocol.md). Wider search reached 1,451 of 2,644 positions before the budget. Multimodal ordering kept 461 at 100, compared with 443 for matched context. The paired difference was +0.68 points [−0.22, +1.54]. Of 1,322 playlists, 91 retained both, 11 reached the pair shortlist and zero survived exactly on five rows. Joint decoding moved visible hits from 45 to 49 with uncertain gain. Both gates failed. Keep the serving policy and all protected data unchanged. Future release work needs new independent data and preregistration.
