# Sprint 6 · development tournament and service evidence

Rayyan Pasha · December 16, 2026 · exploratory original validation only

[Interactive comparison](comparison.html) · [Scoped aggregate evidence](evidence.json) · [Retrieval CSV](retrieval.csv) · [Reranking CSV](ranking.csv) · [App exercise](live-ui.json) · [Reproduction](../../../docs/sprint_demo.md)

## EXP-77 · Live OpenSearch

Could the classroom engine preserve the frozen 128D inner product and fit the approved catalog? Verified the settings, BM25 profiles and filtered FAISS HNSW on OpenSearch 2.19.0. Primary store is a point-in-time readback, excluding replicas, transient segments and native graph memory. Node statistics were restricted. Prior to warm ingestion the observed classroom free-space minimum was 15.9 GB and the kNN memory reading was 13.9 MB. The completed sample informed the warm gate. No expanded ingestion.

| Catalog | Documents | Vectors | Primary bytes | Build s | Docs/s |
|---|---:|---:|---:|---:|---:|
| synthetic | 4 | 3 | 15,409 | 1.45 | 2.75 |
| sample | 21,409 | 21,409 | 99,179,811 | 102.36 | 209.16 |
| warm | 85,051 | 85,051 | 576,095,037 | 88.54 | 960.54 |

One first request and ten follow-ups per warm smoke route. Server took excludes transport and much client work. Client minus server is a residual including serialization and scheduling, not pure wire time. Development requested up to 1,000 hits per slot, using two workers. No first request or follow-up cleared 20 ms on the client for the smoke queries. The ten-hit vector fixture gave 10/10 overlap. Timing at this sample size is descriptive.

| Route | Smoke warm p95 client ms | Smoke server p95 ms | Depth 1,000 p95 client ms | Depth 1,000 server p95 ms |
|---|---:|---:|---:|---:|
| A | 51.78 | 17.70 | 284.12 | 236.30 |
| B | 39.79 | 6.10 | 318.95 | 276.10 |
| C | 61.78 | 26.60 | 355.87 | 307.50 |
| D | 128.14 | 81.25 | 360.88 | 313.30 |
| vector | 54.69 | 17.65 | 256.04 | 211.10 |

## EXP-78 · Private graph

Could the original train-only snapshot survive prefix conversion and preserve direction, weights and curator similarity? The first pre-load query rejected typed GraphSON. After adding strict decoding, synthetic verification returned 7 vertices, 8 edges and 3 scoped paths. Only then did the warm transfer proceed. Nine transformed CSVs totaled 400,110,157 bytes. The Workbench transfer archive was 94,637,035 bytes including the private manifest and routing configuration. S3 received nine uncompressed, checksum-verified CSVs at a separate prefix per run. The warm monitor reached its time limit and resumed against the existing receipt. No resubmission.

The final scoped status reported 1,462 seconds elapsed. The resumed verification clock includes polling and readback only. Loader **LOAD_COMPLETED**, zero reported parsing, datatype or insert errors. Loader records (9,041,443) include additional statements. Scoped element totals were **175,722 vertices** and **2,868,316 edges**. Three one-edge paths proved transition, artist and tag reachability. Six fixtures matched direct and two-hop curator top neighbours. The separate 900-request Workbench probe matched each ordered weighted forward or reverse response digest. First traversal 33.82 ms, remaining p95 44.43 ms. The fixture workload and direct-neighbour probe have different costs. No unbounded per-user retrieval or validation edges.

Artist 13,126, Curator 11,916, Tag 65,629, Track 85,051.

HAS_TAG 1,803,185, NEXT_TRACK 290,087, PERFORMED_BY 84,758, SELECTED 541,138, SKIP_TRACK 149,148.

## EXP-79 and EXP-80 · Retrieval and controls

Can lexical and graph evidence improve a fixed neural pool? One 85,051-song catalog, two excluded endpoints, 450 development queries, 900 positions including 64 ineligible targets counted as misses. RRF uses 1/(60 + rank) with up to 1,000 inputs per channel. A searches artist and title, B adds release, C adds tags and D boosts fields. The 4,500 unique successful searches include 1,922 recovered from an interrupted log. No missing keys or duplicate results. This does not establish the number of transport attempts lost at interruption. The first replay used local graph rows. The later Workbench proof binds the same 900 directions, weights and order by digest. Thus the original replay flag remains false. No repeat scoring or summed multi-service latency claim.

| System | Hits @100 | Hits @500 | P@10 | NDCG@10 | Catalog @100 | Tail @100 | p95 ms | Timing scope |
|---|---:|---:|---:|---:|---:|---:|---:|---|
| MostPop | 63 | 175 | 0.00167 | 0.00727 | 0.120% | 0.000% | 0.71 | local per pair |
| tag_tfidf | 102 | 183 | 0.00311 | 0.01450 | 16.828% | 46.354% | 24.56 | local per pair |
| offline_bm25 | 65 | 74 | 0.00200 | 0.01001 | 38.228% | 70.238% | 9.88 | local per pair |
| local_graph | 41 | 44 | 0.00222 | 0.01174 | 16.802% | 15.957% | 0.17 | local per pair |
| exact | 112 | 233 | 0.00300 | 0.01296 | 22.769% | 31.436% | 14.38 | local per pair |
| cosine_diagnostic | 112 | 233 | 0.00300 | 0.01296 | 22.769% | 31.436% | 14.41 | local per pair |
| faiss_hnsw | 112 | 233 | 0.00300 | 0.01296 | 22.772% | 31.436% | 3.46 | local per pair |
| frozen_diagnostic | 163 | 302 | 0.00533 | 0.02767 | 14.984% | 17.119% | 47.09 | local per pair |
| frozen_k100 | 158 | — | 0.00500 | 0.02712 | 16.131% | 20.048% | 46.85 | local per pair |
| offline_bm25+exact | 111 | 190 | 0.00300 | 0.01398 | 30.944% | 46.488% | 25.41 | local per pair |
| offline_bm25+local_graph | 73 | 99 | 0.00367 | 0.01881 | 32.680% | 43.672% | 11.74 | local per pair |
| exact+local_graph | 107 | 235 | 0.00333 | 0.02001 | 22.113% | 22.129% | 16.16 | local per pair |
| offline_bm25+exact+local_graph | 110 | 208 | 0.00333 | 0.01977 | 27.131% | 32.862% | 25.59 | local per pair |
| cornac_mostpop | 63 | — | 0.00167 | 0.00727 | 0.120% | 0.000% | 0.74 | local per pair |
| cornac_svd | 10 | — | 0.00067 | 0.00292 | 19.265% | 32.302% | 13.99 | local per pair |
| metadata_tfidf | 64 | — | 0.00144 | 0.00747 | 33.041% | 68.569% | 12.29 | local per pair |
| A | 64 | 76 | 0.00156 | 0.00665 | 35.847% | 71.171% | 546.94 | two client times summed |
| B | 59 | 74 | 0.00122 | 0.00617 | 33.268% | 72.873% | 628.08 | two client times summed |
| C | 62 | 86 | 0.00178 | 0.00739 | 29.610% | 66.892% | 693.72 | two client times summed |
| D | 64 | 80 | 0.00156 | 0.00626 | 34.345% | 68.696% | 692.60 | two client times summed |
| ann | 112 | 234 | 0.00300 | 0.01296 | 22.759% | 31.388% | 503.19 | two client times summed |
| graph | 41 | 44 | 0.00222 | 0.01174 | 16.802% | 15.957% | 85.54 | two client times summed |
| A+ann | 110 | 192 | 0.00267 | 0.01141 | 30.536% | 47.328% | 2.02 | fusion only |
| A+graph | 71 | 101 | 0.00344 | 0.01869 | 32.109% | 44.874% | 1.72 | fusion only |
| ann+graph | 107 | 237 | 0.00333 | 0.02001 | 22.106% | 22.103% | 1.57 | fusion only |
| A+ann+graph | 107 | 207 | 0.00344 | 0.02091 | 27.076% | 33.793% | 1.92 | fusion only |

Separate historical [matched neural study](../masked_bridge_full_q450_e10_s86_mps_b512/REPORT.md) on the same original cohort. Times include local decoding. Preserve its original evaluation definitions.

| Historical K100 | Recall | Candidate coverage | Local p95 ms | Parameters if trained |
|---|---:|---:|---:|---:|
| Curator AA | .12111 | .02577 | 7.44 | — |
| Playlist common | .15889 | .08608 | 7.30 | — |
| Latent cosine | .10222 | .28252 | 15.80 | — |
| MLP | .12444 | .22769 | 15.14 | 164,352 |
| Masked Transformer | .12889 | .20606 | 15.58 | 298,752 |
| MLP + AA + tags | .17556 | .16131 | 46.21 | 164,352 |
| Transformer + AA + tags | .17222 | .15399 | 46.56 | 298,752 |

ANN overlap with exact was 99.90% at 100 and 99.25% at 500. A, ANN and graph each contributed 17, 163 and 13 exclusive hits at 500. Three-way fusion recovered 107/900 at 100 (95% query bootstrap 9.44–14.33%), including both slots for 24/450, with zero underfill. Direct graph alone underfilled 723 positions. Cornac MostPop exactly matched binary membership counts. Its SVD control modeled curator selection counts, then used endpoint-weighted normalized factors. The weak 10/900 reflects this formulation and is not a universal CF verdict. Both service fusion and ANN trailed the frozen 158/900. Keep the reference.

## EXP-81 and EXP-82 · Ranking and display policy

The same ordered 100-item pools were hashed for all experiments. Single relevant target per position. Raw RRF top ten had 31 hits, P@10 .003444 and NDCG@10 .020915. Independent distinct pair decoding produced 29 hits and is labeled stage1. Delta columns use the raw target. Intervals resample 450 whole queries 2,000 times with seed 42. Precision divides hits by 9,000. MAP@10 equals MRR@10 for one relevant item per slot. ILD is mean pairwise Jaccard distance between artist sets for five displayed bridges. Gini uses top-ten song positions grouped by artist. Tail means training popularity rank beyond 10,000.

| Policy | Hits | P@10 | ΔP 95% CI | NDCG@10 | ΔNDCG 95% CI | MAP@10 | ILD | Gini | Coverage | Tail | p95 ms |
|---|---:|---:|---|---:|---|---:|---:|---:|---:|---:|---:|
| stage1 | 29 | 0.00322 | [-0.00056, 0.00000] | 0.01966 | [-0.00278, -0.00016] | 0.01576 | 0.405 | 0.9815 | 4.904% | 14.32% | 0.42 |
| cornac_bpr | 13 | 0.00144 | [-0.00344, -0.00056] | 0.00668 | [-0.02355, -0.00554] | 0.00444 | 0.691 | 0.9588 | 6.493% | 34.11% | 19.52 |
| neural | 27 | 0.00300 | [-0.00167, 0.00078] | 0.01353 | [-0.01515, -0.00049] | 0.00865 | 0.543 | 0.9613 | 4.859% | 25.11% | 19.53 |
| blend | 41 | 0.00456 | [0.00000, 0.00222] | 0.02465 | [-0.00227, 0.00994] | 0.01831 | 0.464 | 0.9872 | 2.924% | 2.82% | 19.51 |
| switch | 41 | 0.00456 | [0.00000, 0.00222] | 0.02465 | [-0.00227, 0.00994] | 0.01831 | 0.464 | 0.9872 | 2.924% | 2.82% | 19.51 |
| debias | 41 | 0.00456 | [0.00011, 0.00233] | 0.02394 | [-0.00315, 0.00903] | 0.01739 | 0.447 | 0.9868 | 3.001% | 3.19% | 19.51 |
| hgb_transfer | 20 | 0.00222 | [-0.00233, 0.00000] | 0.00898 | [-0.01976, -0.00457] | 0.00512 | 0.658 | 0.9784 | 4.928% | 11.46% | 34.16 |
| mmr | 41 | 0.00456 | [0.00000, 0.00222] | 0.02429 | [-0.00271, 0.00953] | 0.01784 | 0.640 | 0.9872 | 2.924% | 2.82% | 20.22 |
| debias_mmr | 41 | 0.00456 | [0.00011, 0.00233] | 0.02365 | [-0.00335, 0.00884] | 0.01702 | 0.621 | 0.9868 | 3.001% | 3.19% | 20.19 |
| capped | 41 | 0.00456 | [0.00000, 0.00222] | 0.02357 | [-0.00326, 0.00880] | 0.01697 | 0.684 | 0.9872 | 2.925% | 2.83% | 20.75 |
| logistic | 40 | 0.00444 | [0.00011, 0.00200] | 0.02367 | [-0.00292, 0.00892] | 0.01747 | 0.368 | 0.9880 | 2.993% | 1.32% | 5.28 |
| logistic_mmr | 40 | 0.00444 | [0.00011, 0.00200] | 0.02328 | [-0.00343, 0.00848] | 0.01698 | 0.579 | 0.9880 | 2.993% | 1.32% | 6.04 |
| logistic_cap | 40 | 0.00444 | [0.00011, 0.00200] | 0.02301 | [-0.00373, 0.00827] | 0.01664 | 0.604 | 0.9879 | 2.995% | 1.32% | 6.50 |
| logistic_ips_proxy | 41 | 0.00456 | [0.00011, 0.00222] | 0.02399 | [-0.00280, 0.00936] | 0.01758 | 0.353 | 0.9878 | 3.022% | 1.39% | 5.62 |

### What changed and what did not

**Fixed policies.** The candidate pool and endpoint exclusions are constant. Rank-product decoding rejects repeated middle tracks. The 32-dimensional Cornac BPR feature used 25 iterations, seed 42 and binary preference from observed curator selections. Item vectors occupied 10,886,528 bytes. Fit took 1.05 s. The per-slot blend uses 35% learned IP, 30% curator Adamic–Adar, 15% tags, 10% BPR and 10% reciprocal candidate rank after per-pool min–max scaling. Missing channels have their weight redistributed. This calibrates scale only. Switching uses 70% tags and 30% rank when either endpoint has fewer than ten training playlists or CF support fails. No switch triggered on the head-endpoint panel. The natural HGB transfer used the trusted historical 20-feature tree on up to 10,000 ordered pairs. It lost 11 hits relative to raw RRF. The negative result and the prior training pool mismatch both matter.

**Trained stack.** After the first comparison a separate standardized logistic stack was fit once using a checksum-verified prefix snapshot, prefix Cornac factors, training-only tag vocabulary and natural negatives. The prefix ended before 2004-02-05T23:28:00. Supervision used 1,500 later training queries before 2004-12-13T14:34:00. Of 300,000 candidate positions only 400 were observed positives. Fit and construction took 44.69 s. This is a rare-event problem. The 13 features include ranks, modality scores and masks, directed and skip counts, popularity, artist match and endpoint support. Training uses local BM25 and exact IP as proxies for the live lexical and ANN channels. Candidate distribution shift remains. No invented ratings or target injection.

The 90,000 development predictions gave Brier .0011791 against .0011875 for a constant training rate. See the ten equal-sized reliability bins in the JSON. These estimates concern conditional historical recovery. Do not interpret them as CTR. Logistic P@10 gained .001000 [ .000111, .002000 ] and NDCG gained .002756 [−.002918, .008915] over raw Stage 1. The fixed blend gained .001111 [0, .002222] and .003731 [−.002272, .009941]. The precision floor is rounded for floating-point noise. No multiplicity correction. Common queries, repeated development inspection, retrospective tags, popular endpoints and unmodeled curator clustering preclude a confirmatory claim.

**Exposure.** Artist MMR .25 on the first 100 ordered pairs raised ILD with a small NDCG loss. Capping known artists at two occurrences while preferring non-repeated tracks required 900 relaxed positions out of 2,250 displayed alternatives on the blend. The log-frequency penalty subtracts .10 times the normalized log clipped training share. A separate inverse-popularity diagnostic divides the logistic score by the clipped share. With threshold .0005, 85,018 shares were floored. True display propensities are absent. No causal IPS, demographic parity or listener preference conclusion follows. Zero exact top-five bridges for all policies. Keep every challenger separate from warm-v1.

**Timing scope.** The first ranking pass includes common feature lookup (19.19 ms p95) even for its individual channel comparisons. The transferred tree adds pair features and inference. Logistic timing includes its own feature pass and ranking. IPS timing conservatively includes the base decode before a second order. Neither includes service retrieval. The first pass took 39.98 s with a 1,683,800,064-byte process RSS peak on macOS. This is shared process memory. Search client timings sum two per-slot calls in the retrieval table, possibly concurrent. Fusion rows time only fusion. Derived rates in individual replay rows describe computation from those intervals, not observed application throughput. The separate live application profile measures a wall-clock request.

## EXP-83 · Availability, caching and latency

Could the demo serve real requests, even when inputs are missing? The three-stage demo used 201 seed-42 distinct-endpoint requests per route on MPS, one first request and 200 subsequent requests. Two live workers each make a BM25 and a kNN call sequentially. Times include backend feature lookup, ranking, MMR and constructing the explanations. They exclude model startup, rendering, human input and concurrent users.

| Route | First ms | Warm median | p90 | p95 | p99 | Failures |
|---|---:|---:|---:|---:|---:|---:|
| Exact neural and local graph | 124.45 | 33.81 | 36.16 | 37.07 | 37.89 | 0/201 |
| Live search and local graph | 416.29 | 352.03 | 444.95 | 531.06 | 719.95 | 0/201 |

These routes have different channels as well as different transports. Remote retrieval alone was 506.47 ms p95. Both the instructor's architecture target below 50 ms and the application target below 150 ms were missed by the live route. An approved in-VPC integration profile is the next measurement. Preserve the full depth before trading recall for latency. Only measured live readbacks count toward classroom evidence.

The separate content fallback checked the first 200 verified metadata-only rows in deterministic source order, with 1,950 of 2,000 slots supplied by content. All requests returned ten unique finite suggestions. 193 had ten text matches and two had none. Empty, null and unseen tokens used the non-personalized prior. A separate fixed-seed 50-query low-support check triggered the switch on both sides in each case. Metadata-route warm p95 3.66 ms, switching p95 30.30 ms. The first 200 rows are an engineering fixture, not a representative quality sample.

The running UI was exercised via the Streamlit 1.68 loopback agent API. Initial load took 8.918 s. A cached mode change took .049 s, a different operation that cannot establish a cache speedup ratio. Live blend and logistic runs returned explanations. Real cold metadata and anonymous fallback also rendered. [App checks](live-ui.json). Optional local telemetry stores no song or account identifiers. No user preference study occurred.

## Decision

Preserve warm-v1, which has a different candidate policy. Use the sprint challenger to demonstrate integration, trade-offs and failure handling. Prioritize latency measurement near the search service and a truly independent listening study over model selection. Historical protected results remain in the [model card](../../../docs/model_card_warm_v1.md). No new protected scoring.

## EXP-90 · CPU-only deployment rehearsal

Could the private reference and sprint application start without a raw archive or Apple GPU? The [CPU path](../../../deployment/sprint/host.py) verified 14 files, 183,705,971 bytes, with 85,051 catalog entries. No participant data, test labels or validation examples were required. Seed 42 supplied 201 label-free endpoint pairs from the first 2,500 tracks. All returned five valid bridges on the Mac with local exact neural search, local training graph and blend plus MMR. This route omits lexical search. The original MPS local profile measured 37.07 ms p95 on an earlier implementation. These are different devices and timings, with no causal speedup claim.

Startup was 2.02 s plus .92 s for the content index. First caller time was 46.38 ms. The next 200 measured 31.89 / 34.39 / 35.10 / 36.56 ms at p50 / p90 / p95 / p99. P95 by stage was 15.73 ms retrieval, 18.92 ms scoring and 1.23 ms display construction. Percentiles are marginal. Timing excludes rendering, network and startup. One sequential run provides no independent deployment or concurrency estimate. The profile precedes an explicit None check in the metadata rescue path. Both service hashes are retained in the [aggregate](cpu_serving.json).

The local Streamlit agent exercised nine interactions, including the reference, logistic cascade, typed metadata and popularity. A separate real catalog [AppTest](../../../tests/test_sprint_host.py) simulated search and Neptune transports with different service run names, verified four searches and two traversals, then rejected malformed graph data and cleared stale recommendations. A failed existing checksum error assertion prompted restoration of the local diagnostic while the private host keeps redacted errors. No host, receipt transfer or combined AWS latency claim. See [operating boundaries](../../../docs/sprint_demo.md).

## EXP-91 · Which remote costs can we remove?

[Transport distributions](transport.json) · [collector](../../../deployment/sprint/remote_profile.py) · measured at baec714 before the compact CPU change.

Hypothesis: reuse connections, overlap independent slots and avoid a repeat search on a policy-only change. Six distinct label-free endpoint pairs sampled with seed 9016 from the training head. Rotate three blocks per pair. Fresh and reused parallel use one worker per position, BM25 then ANN on each. Fresh closes pooled connections first. Serial uses the existing client objects. Immediate reuse follows parallel. All 24 slates, including explanations, agreed within pair. 72 search requests plus separate startup checks. Live warm OpenSearch, MPS Mac, local graph. No Neptune in this trial.

| Mode | Median caller ms | p95 ms |
|---|---:|---:|
| Fresh parallel | 736.90 | 3666.25 |
| Reused serial | 662.94 | 2253.09 |
| Reused parallel | 473.37 | 919.72 |
| Immediate hit, scoring repeated | 22.70 | 27.90 |

Reuse eligibility does not establish a socket hit. Cache tests measured forced immediate repeats. Six observations per mode give unstable tail estimates. Service load, warm-up and order are confounders. The earlier 531.06 ms p95 over 200 warm requests remains the larger remote profile. These are separate runs. No causal decomposition of the older trace or new SLA claim follows.

In reused parallel mode, median search and query encoding took 444.18 ms, setup .44, graph .09, fusion .88, features 22.35, ranking .54 and explanation/display construction 1.33. Browser rendering is excluded. Each channel below has 12 observations. Component medians need not sum to the median total. Channels run concurrently across positions.

| Channel | Encode | HTTP | Server took | HTTP less server | Decode |
|---|---:|---:|---:|---:|---:|
| Lexical | .014 | 199.69 | 161 | 40.24 | 1.18 |
| ANN | .132 | 213.35 | 171 | 37.07 | .45 |

HTTP less server includes network, TLS, buffering, scheduling and service overhead outside reported processing. The instrumentation cannot isolate pure wire time. Even server medians at depth 1,000 exceed the total target. The separate small-hit classroom target is 20 ms. Maintain depth following EXP-87. No multi-search endpoint was requested. A network batching experiment would need explicit scope and an end-to-end comparison.

## EXP-95 · CPU sparse scoring and batch fidelity

[Paired CPU timings](compact_cpu.json) · [profile](../../../deployment/sprint/cpu_profile.py) · efab97e.

One label-free comparison on 128 training-head requests, seed 9017, one warm-up per route and alternating order. Reuse the first full local neural score array, compute tag and curator scores only on the 100 retained IDs for each slot. Compare the default MMR slate and all its explanation fields, including ranks and numerical contributions. All 128 agreed exactly. The six selectable policies were also checked on a local fixture. The earlier EXP-90 run used a different sample.

| Mac CPU backend | Caller p50 ms | Caller p95 ms | Feature p95 ms |
|---|---:|---:|---:|
| Original path | 30.59 | 32.99 | 17.34 |
| Compact path | 16.45 | 16.82 | .79 |

This is a 49% lower measured local p95 under the stated workload. No concurrency, browser, remote cache or network delay. Retain compact execution only for the sprint demo. The frozen reference and existing experiment defaults remain unchanged. Scope the saving to the tested CPU. Remote execution still needs a neural scoring pass.

The same requests formed 16 alternating batches of eight. Full item scoring throughput alone rose from 972 to 6,965 pairs/s, without measuring batch-fill delay. Maximum absolute score error was 3.87e−7. All 256 K1000 sets matched, but only 146 matched in order. A set comparison misses changes to rank-based fusion. Keep unbatched online inference. Timings are descriptive on one machine. No fresh joint hosting claim.

## EXP-104 · How much latency could scheduling remove?

[Analysis plan](../../../docs/archived_checks_protocol.md) at ab19973 · [calculation](../../../deployment/sprint/schedule_audit.py) · [distributions](scheduling.json) · [checks](../../../tests/test_archived_checks.py)

Checked all 4,500 successful records and their original digest. Used 1,800 durations from BM25 A and ANN on each of two slots, depth 1,000. These are hypothetical schedules computed from the 450-query retrieval tournament. The 531.06 ms live-search application profile used a separate workload. No new service calls or latency improvement were measured.

| Schedule with fixed durations | Client p50 / p95 ms | Server p50 / p95 ms | Server p95 interval | Queries below 150 ms, client / server |
|---|---:|---:|---:|---:|
| Sum of four calls | 636.34 / 1,021.72 | 482.00 / 853.15 | 794.10–908.00 | 0 / 0 |
| Parallel positions, sequential channels | 321.74 / 541.97 | 244.50 / 450.65 | 420.65–496.00 | 0 / 8 |
| All four fully overlapped | 173.54 / 304.77 | 132.00 / 264.65 | 247.20–292.39 | 36 / 286 |

For each query take the sum, the maximum of two within-slot sums or the maximum of all four timings, then summarize across queries. The server-only view uses reported processing time. Even with perfect overlap and no other cost, 164/450 reached or exceeded 150 ms. Lexical alone breached on 38, ANN alone on 41, and both on 85. Thus neither removing the network residual nor adding workers alone establishes a path to the target at this depth. Preserve the two-client limit. Test inside the approved network before changing the workload. Shallow prefixes already changed order in [EXP-87](../quality_v1/depth_audit.json).

Resampling queries 2,000 times with seed 42 ignores load correlation, routing order and the collection interruption. Full overlap may change contention and server times. These are arithmetic scenarios on fixed measurements, excluding graph, ranking and UI. Keep the measured EXP-83 and EXP-91 profiles separate. Reproduce locally with `.venv/bin/python -m deployment.sprint.schedule_audit`.

## EXP-107 · What does caching the model save?

[Protocol](../../../docs/cache_protocol.md) at a81caec · [benchmark](../../../deployment/sprint/resource_cache.py) · [paired measurements](resource_cache.json) · [reconciliation](../../../tests/test_resource_cache.py)

EXP-83 timed different actions. This comparison changes only whether a verified CPU application is already present in Streamlit's process-local resource cache when the same two-endpoint request is submitted. Twenty pairs came from 40 distinct searchable songs drawn from the training head, seed 42. No target labels. Alternate arm order, exclude one warm-up, verify one reload on every miss and none on every hit. The process performed 41 request impressions into a temporary log with no feedback. All 20 comparisons matched on candidate IDs in order and every displayed path and explanation.

| Mac CPU · milliseconds | Median | p90 | p95 | p99 |
|---|---:|---:|---:|---:|
| AppTest rerun after invalidation | 916.54 | 959.14 | 963.19 | 968.76 |
| AppTest rerun using the verified resource | 118.22 | 130.08 | 132.15 | 135.70 |
| Reference backend alone on miss | 43.22 | 48.80 | 49.34 | 49.44 |
| Reference backend alone on hit | 41.75 | 46.12 | 47.91 | 49.10 |

The median paired speed ratio was **7.81×** [7.62, 7.94] over 2,000 paired bootstrap draws. Retain resource caching. Both lab objectives, above 20× and below 25 ms cached rerun p95, were missed. Caching avoids repeated loading. Even the warm reference backend alone exceeded 25 ms at p95. The EXP-95 compact Sprint route is a different policy and timing boundary.

This single-process AppTest exercise includes both search inputs, scoring, explanations, telemetry and element generation. Excludes invalidation itself, process startup, browser, network and competing users. The short serial trace has shared machine state, likely OS file-cache reuse and unstable tail estimates. The interval describes these request pairs only. Deployment latency remains unresolved. Next measure the approved host separately. Running the module with the existing receipt verifies the numbers in memory. A missing receipt permits a new timing run in a private checkout.

## EXP-108 · Does the demo depend on the research installation?

[Protocol](../../../docs/cpu_rehearsal.md) at a4571d6 · [installer](../../../deployment/sprint/install_check.py) and [probe](../../../deployment/sprint/install_probe.py) at 470aacf · [receipt](clean_host.json) · [tests](../../../tests/test_install_check.py)

Previous CPU runs shared a Python environment with research code. To check for hidden dependencies, we compared the original interpreter with a new CPython 3.12.16 environment in the same temporary checkout on Apple Silicon. Both used the Git history needed for the release guard, committed code, evidence and 14 verified private assets totaling 183,705,971 bytes. No training archives, listener files or optional challenger were copied. Pip installed 55 [hash-locked wheels](../../../requirements-cpu-macos-arm64.lock) offline. Environment creation and installation took 20.68 s once. Regular files in the environment totaled 1,409,743,801 bytes. This excludes the separately stored wheels, code and data.

All **17 cases matched**. Two label-free endpoint pairs exercised the reference and six Sprint choices, including both switching branches. Three additional cases covered a popularity override, anonymous results and a bridge with two typed endpoints. We checked the reset separately. The comparison included ordered reference candidates, displayed paths, explanations and actual transition counts. Each run logged 16 temporary impressions and zero reactions. The typed bridge creates no event. The probes detected no network attempts. Keep the offline CPU fallback. A single local installation gives no timing interval, Linux compatibility result, browser measurement or new accuracy estimate.

**Graph capacity.** Before endpoint filtering, the seed-42 plan for 201 requests would read 8,853 outgoing and 8,447 incoming rows from the training snapshot. Maxima were 194 and 176 for planned endpoints, 275 and 308 across the whole catalog. Both fit the existing 320-row directional cap. Preserve the overflow guard. Only a separately approved profile can establish service latency.

**Reconciliation.** The [read-only check](../../../deployment/sprint/evidence.py) verifies the original 4,500-request ledger digest, matched pool identity, service counts, loader receipts, 900 graph readbacks and recorded timing profiles. Reassembling the saved measurements reproduced every summary field apart from the original assembly time, whose timezone is checked separately. All 26 retrieval and 14 ranking rows matched after newline normalization. The [rehearsal](../../../deployment/sprint/defense_check.py) also pins the installation receipt and checks graph capacity again. A missing or corrupted file causes a failure without replacement. No live request or new model run enters this reconciliation.

## EXP-111 · What reached the five displayed bridges?

December 17. [Prespecified audit](../../../docs/classroom_display_protocol.md) · [Read-only verification](../../../deployment/sprint/classroom_display.py) · [Aggregate](classroom_display.json) · [Interactive comparison](walkthrough.html)

We already knew the top-ten totals. Do those gains translate into seeing at least one historical song in its intended column? EXP-95 checked optimization against local exact retrieval. For a new serving check, we supplied the original measured BM25 A and HNSW lists to the compact CPU handler. The local training graph matched the Workbench plan for all 900 endpoint directions. The capture process blocked network requests and access to the raw playlist archive. It saved 450 endpoint pairs under four policies before the outcome join. The ordered 90,000 entries matched both Day 13 digests. All 18,000 displayed song explanations passed checks for channel and fused ranks, directed counts, and the blend sum where supplied. A deterministic decoder reconstructed the five alternatives. Top-ten hits, NDCG, ILD, distinct display counts and exact hits reconciled with prior aggregates. Per-query historical display equality cannot be established without the original slates.

| Policy on identical input | Hits out of 900 at ten | Playlists with a visible match / 450 | Slates with a tail song | Rows with an observed middle edge / 2,250 | Rows with all three links observed |
|---|---:|---:|---:|---:|---:|
| Day 12 pair decoder | 29 | 17 | 182 | 116 | 87 |
| Blend | 41 | 19 | 14 | 404 | 135 |
| Blend + MMR | 41 | 18 | 12 | 408 | 149 |
| Blend + MMR + cap | 41 | 19 | 24 | 359 | 129 |
| Logistic + MMR | 40 | 19 | 10 | 345 | 83 |

Raw RRF had 31 top-ten hits before pairing. Each column's first ten distinct recordings can extend beyond five rows. **Visible gain unresolved.** Blend + MMR versus the decoder gained ten playlists and lost nine. Difference +0.22 percentage points [−1.60, +2.00], 2,000 paired resamples of 354 curator groups with seed 42. A tail song falls beyond the 10,000 most popular training tracks. The apparent improvement in middle-edge support coincided with much less tail exposure. An observed transition cannot establish that people enjoy it.

Of 450 requests, 390 had both targets in the warm catalog, 83 had both in the channel union, 24 kept both at 100, five survived the blend shortlist and zero displayed the exact answer. Among the 327 strict cross-artist cases, those counts were 327, 50, three, zero and zero. Visible success rose from two to seven in that subgroup, five gains and zero losses. In the mixed remainder it fell from 15 to 11. Treat these secondary counts as exploratory. No policy change. CPU capture through the observation checks took 10.81 s and used 861,601,792 bytes peak RSS at that point. Archived inputs bypass networking. No new service time follows. Use the [anonymized example](../../../docs/professor_walkthrough.md) on the Mac and seek listener evidence before implying benefit.

## EXP-112 · Which extra list displaced cross-artist hits?

[Protocol](../../../docs/fusion_displacement_protocol.md) · [Rank arithmetic](../../../deployment/sprint/displacement.py) · [Results](displacement.json)

The observed displacement prompted a narrower question. Does adding text matching on the two endpoint artists cost more cross-artist candidate recall than adding graph neighbours? We counted competitors outranking the recorded target for four existing routes using the archived ranks, reciprocal rank constant 60 and ascending catalog ordinal for ties. Full fusion matched every saved target rank through 100. Position and joint totals matched the original tables for all four routes.

| Route | All position hits / 900 | Cross-artist / 654 | Remaining / 246 | All joint / 450 | Cross-artist joint / 327 |
|---|---:|---:|---:|---:|---:|
| HNSW | 112 | 67 | 45 | 22 | 8 |
| HNSW + BM25 | 110 | 45 | 65 | 30 | 5 |
| HNSW + graph | 107 | 64 | 43 | 18 | 5 |
| All three | 107 | 49 | 58 | 24 | 3 |

All 38 displaced answers appeared only in HNSW, at ranks 26–100. The three-way method rescued 33 other positions. On the strict subgroup, four of 35 losses occurred with text alone but survived graph alone. One had the reverse pattern. Either addition displaced 18. Twelve required both. Of 17 rescues, 16 occurred with graph alone and one with text alone. An online request lacks the two hidden answers needed to define this subgroup.

Average each added channel's change over the two possible addition orders. In the strict subgroup the resulting position shares are −2.83 points for BM25 and +0.08 for graph. The contrast is −2.91 [−4.43, −1.50], percentile interval across 2,000 paired resamples of 269 curator groups, seed 42. The combined change is −2.75 [−4.90, −0.60]. For joint recovery the two shares were equal. The remaining 123 playlists include unknowns and artist matches. Their position change ran the other way, +5.28 points. The full-panel position change was −0.56 [−2.43, +1.43].

**Decision.** The observed lexical cost on these positions supports the exploratory hypothesis. The joint results, reused data and answer-defined groups preclude a routing rule. Keep the current demo. A future training-only experiment could test how much evidence to require before displacing a vector-only candidate. No new fit, cloud query, service latency or protected comparison.
