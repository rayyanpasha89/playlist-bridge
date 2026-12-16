# Day 11 · Data synthesis and Stage 1 evidence

> **December 16 update.** The [current checklist](sprint_readiness.md), [measured results](../experiments/results/sprint6_v1/REPORT.md) and [demo guide](sprint_demo.md) supersede earlier status and next steps below. Warm search and scoped Neptune ingestion have passed. Do not repeat uploads, load submission, model fitting or protected scoring. GitHub publication and deployment remain separate gates.

## Historical checkpoint

Rayyan Pasha · 15 December 2026 · solo capstone

**Local decision** — Retain the frozen scorer as the reference. Use one versioned text and inner-product index for the first approved smoke test. Keep the expanded catalog behind capacity and license checks. Live ingestion, service latency and submission remain open.

[Schema](../SCHEMA.md) · [Reproduction and cloud gates](day11_operations.md) · [Readiness matrix](day11_readiness.md) · [Full metrics](../experiments/results/day11_stage1_v1/report.json) · [Retrospective](day11_retro.md)

## Lineage and leakage

The audit compares five raw SHA-256 hashes and three derived catalog hashes to the [isolated raw replay](../experiments/results/raw_rebuild_v1_d43f516a/run_metadata.json). It verifies the release manifest, all bundle members, the broader Git guard, the row order, the original development cohort digest and four semantic sparse hashes. The original replay established byte-exact joins on this platform. This audit uses that evidence and reconstructs training behavior and vocabulary. The frozen model and protected evaluation remain sealed.

| Split | Playlists | Earliest source timestamp | Latest source timestamp |
|---|---:|---|---|
| Training | 70,940 | 1998-01-20 00:00 | 2004-12-13 13:51 |
| Validation | 15,201 | 2004-12-13 14:34 | 2006-08-09 00:25 |
| Test | 15,202 | 2006-08-09 01:30 | 2011-06-17 14:38 |

All 101,343 source timestamps parsed, with zero null or duplicate playlist IDs. The observed inequalities are 2004-12-13 13:51 < 2004-12-13 14:34 and 2006-08-09 00:25 < 2006-08-09 01:30. Source timestamps carry no timezone. Later data entered the integrity audit only for chronology, membership differences and segmentation. Only the original 450 validation examples entered scoring.

- Of 1,393,651 raw training positions, 622,152 had song IDs and 613,454 had strict metadata (44.02% of all positions). The 771,499 unknown positions interrupt runs. Literal contiguous runs agreed with supplied segments throughout. Of 81,330 valid training windows, 1,169 repeat occurrences leave 80,161 unique examples. The original utilization audit counted 289,909 distinct non-self adjacent edges. The exported 290,087 include 178 distinct observed self-links. [Source audit](../experiments/results/data_utilization_v1_mps/sequence_audit.csv)
- 84,758/85,051 warm song IDs resolve strictly (99.66%). The 293 ambiguous identities retain behavioral support. The checked catalog has 84,643 core acoustic masks and 67,606 songs with positive tags. All retained warm and cold primary keys are nonempty and unique. The two MSD sources share provenance. Historical availability of the retrospective joins is unknown.
- The actual collaborative SVD input builder produced 68,312 nonempty training playlists × 85,051 songs with 621,027 binary memberships. Its ordered row digest matches an independent raw-position traversal. Column sums match popularity exactly. Rebuilt curator counts, transitions, skips and tag TF-IDF match the frozen sparse fingerprints. The training vocabulary shrinks from 221,438 to 65,629 at DF ≥3, covering 67,083 tracks. The seed-86 fitting path consumes these inputs. Evidence covers inputs, source and snapshot identity, without a new fit. [Fitting source](../experiments/serving_rank.py)
- The audit found 34,843 distinct later-only songs and 3,910 later named curators outside the training interaction map. The independent strict MSD catalog has 998,160 identities. Removing 84,758 warm matches gives 913,402 metadata-only songs. Adding these to the 85,051 warm IDs gives 998,453 total. Cold documents have descriptive fields only. Of 900 validation targets, 64 were absent from the warm catalog. All warm routes missed those positions by design.
- All nine pb1 hashes, sizes, labels, counts and six private fixtures matched. Every edge and weight was checked against the rebuilt training matrices or strict artist and DF3 metadata. The converter checks uniqueness through disjoint ID types and exact per-label consecutive edge ordinals, plus endpoint labels, numeric ranges and track popularity. The original snapshot occupies 293,336,165 bytes. The private LOCAL/check copy with explicit scope occupies 400,110,157 bytes. Prefix lengths change this total. [Original manifest](../experiments/results/graph_export_v1/manifest.json)

## Sampling and transfer audit

The [sampling code](../deployment/day11/catalog.py) selects 5,000 complete training playlists uniformly without replacement in archive order using NumPy default_rng and seed 42. Their union identifies 21,409 distinct warm songs. This is a workload sample with more opportunity to include frequent songs. It preserves the full training statistics and model features. No interaction rows were randomly removed. The graph still represents the complete training split.

| Search stream | Documents | Positive tag text | Vectors | NDJSON bytes | Batches | Local generation seconds |
|---|---:|---:|---:|---:|---:|---:|
| Synthetic | 4 | 4 | 3 | 2,947 | 1 | <.001 |
| Sample | 21,409 | 18,157 | 21,409 | 77,861,694 | 86 | 3.66 |
| Warm | 85,051 | 67,606 | 85,051 | 292,494,285 | 341 | 7.52 |
| Expanded | 998,453 | 503,559 | 85,051 | 736,607,133 | 3,994 | 38.75 |

All four streams had zero documents without searchable text. The warm catalog has 79.49% positive tag coverage, 99.52% core acoustic coverage and 78.87% DF3 support. The 913,402 additional songs include 435,953 with positive tag text. This lexical count differs from the earlier training-vocabulary projection count. No real document has been sent to a service. Times include local serialization and integrity checks, excluding networking and indexing.

## Why inner product is necessary

The hypothesis was that cosine could substitute for the frozen dot product because the model calls normalization. The frozen input concatenates two 64D SVD blocks. The learned bias-free item layer transforms them into 128D. The endpoint anchor and MLP encoder return two distinct slot queries. Training divides logits by 0.07. Serving computes the unscaled dot product. The exported vector comes directly from the verified item projection.

Of 85,051 learned rows, 260 have norms below 0.99999. Every one had a zero DF3 tag block and a tiny collaborative input. Each sits in a training playlist component containing one to three songs. There were 258 single-playlist songs, 228 transition isolates, zero tracks in four-song training windows, 260 strict identities, 257 with acoustic support and 11 with positive tags before DF filtering. The remaining 84,791 rows had near-unit norms.

| Magnitude among 260 | Minimum | P25 | Median | P75 | Maximum |
|---|---:|---:|---:|---:|---:|
| Input | 9.49e-16 | 1.41e-15 | 7.17e-14 | 1.17e-13 | 1.29e-12 |
| Before item normalization | 6.81e-16 | 1.07e-15 | 5.36e-14 | 9.01e-14 | 9.90e-13 |
| Stored | 0.000681 | 0.001075 | 0.053561 | 0.090075 | 0.990108 |
| Cosine rescaling | 1.01× | 11.10× | 18.67× | 930.43× | 1,469.05× |

Scikit-learn protects tiny float32 scales below 10 machine epsilons from division. Weak collaborative projection and absent tag support leave negligible input magnitude. The precise upstream SVD numerical residual is unobserved. The downstream cause is directly verified. Reconstructing PyTorch's division by max(norm, 1e-12) yielded bit-identical items and the below-floor mask matched those exact 260 rows. Preserve their magnitudes. Reject zero or nonfinite vectors and flag projection drift.

| K | Inner-product overlap | Cosine overlap | Cosine sets changed / 900 | Cosine orders changed / 900 | Historical hits for each scorer / 900 |
|---|---:|---:|---:|---:|---:|
| 10 | 100% | 100% | 0 | 0 | 27 |
| 50 | 100% | 99.99778% | 1 | 1 | 82 |
| 100 | 100% | 100% | 0 | 4 | 112 |
| 200 | 100% | 100% | 0 | 10 | 149 |
| 500 | 100% | 99.99978% | 1 | 51 | 233 |

All 76,545,900 CPU inner-product scores matched the frozen scorer exactly. Cosine changed every full ranking. Mean absolute score error was 0.000229 overall and 0.074925 on the 260, with maximum 0.529246. The other rows had maximum error 4.17e-7. The median absolute rank shift for affected items was 7,193. One affected item entered the cosine top 500 across 900 slots. Small floating-point differences also reorder close scores. None of the 260 was an endpoint or a hidden target, so equal hit totals provide little evidence about performance for this group. [Norm audit](../experiments/results/day11_stage1_v1/norms.json)

## Retrieval tournament

Hypothesis — Lexical, neural and direct transition evidence may recover complementary historical targets under a shared budget. Use the original reused development cohort with known head endpoints and 900 position labels. Exclude both endpoints and preserve underfill. Take up to 1,000 candidates per input channel, combine by equal reciprocal rank 1/(60 + one-based rank), cap at 500 per slot, then evaluate prefixes. The exact release K100 control uses its native 200 per channel. The separate K500 diagnostic's first 100 is a different policy. No selection or promotional decision uses these results.

B uses positive metadata BM25 matches with a 2:1 near/far query. V uses frozen inner products. G takes next neighbours from A and incoming neighbours to D, ordered by count then row. The frozen reference uses curator Adamic–Adar, DF3 tags and the MLP. NDCG here uses candidate slots before decoding. Joint counts require both hidden items in their respective pools. Tail share is exposure outside the top 10,000 by training popularity. It describes candidate mix. The available within-list artist diversity evidence is the separate MMR development ILD change from 0.4066 to 0.5827. [Charter evaluation](../experiments/results/charter_eval_v1_mps/metrics.csv)

Distinct share is the number of unique songs across all emitted top-100 candidates divided by the actual number emitted, including recurring songs in the denominator. It measures repetition across the cohort and is sensitive to underfill. The ILD column uses historical artist-set Jaccard diversity across five decoded bridges where the same route was evaluated. The frozen rows include artist MMR. A dash means there was no matching decoded measurement.

| Route | Hits @100 / 900 | Joint @100 / 450 | Hits @500 / 900 | NDCG@10 | Tail share @100 | Distinct share @100 | Artist ILD@5 | Catalog coverage @100 | Warm p95 ms | Main payload MB |
|---|---:|---:|---:|---:|---:| ---:|---: |---:|---:|---:|
| MostPop | 63 | 4 | 175 | .00727 | 0% | 0.11% | .5333 | 0.12% | 0.71 | 0.68 |
| Tag TF-IDF | 102 | 24 | 183 | .01450 | 46.35% | 16.12% | .2614 | 16.83% | 24.56 | 14.77 |
| B | 65 | 25 | 74 | .01001 | 70.24% | 36.13% | — | 38.23% | 9.88 | 12.18 |
| G | 41 | 2 | 44 | .01174 | 15.96% | 27.26% | — | 16.80% | 0.17 | 5.32 |
| V | 112 | 22 | 233 | .01296 | 31.44% | 21.52% | — | 22.77% | 14.38 | 43.55 |
| Cosine diagnostic¹ | 112 | 22 | 233 | .01296 | 31.44% | 21.52% | — | 22.77% | 14.41 | 43.55 |
| Local FAISS HNSW | 112 | 22 | 233 | .01296 | 31.44% | 21.52% | — | 22.77% | 3.46 | 55.82 |
| B + V | 111 | 31 | 190 | .01398 | 46.49% | 29.24% | — | 30.94% | 25.41 | 55.72 |
| B + G | 73 | 20 | 99 | .01881 | 43.67% | 30.88% | — | 32.68% | 11.74 | 17.50 |
| V + G | 107 | 18 | 235 | .02001 | 22.13% | 20.90% | — | 22.11% | 16.16 | 48.87 |
| B + V + G | 110 | 25 | 208 | .01977 | 32.86% | 25.64% | — | 27.13% | 25.59 | 61.04 |
| Frozen K100 | 158 | 34 | — | .02712 | 20.05% | 15.24% | .5827 | 16.13% | 46.85 | 172.82 bundle |
| Frozen K500 diagnostic | 163 | 36 | 302 | .02767 | 17.12% | 14.16% | .5804 | 14.98% | 47.09 | 172.82 bundle |
| OpenSearch A–D, ANN, Neptune, service fusions | Pending | Pending | Pending | Pending | Pending | Pending | Pending | Pending | Pending | Pending |

¹ The tournament rescales item rows while retaining the model’s normalized queries. The focused score audit explicitly normalizes both sides and is authoritative for numerical cosine differences. Both runs found identical development hits.

Payload uses decimal MB of core arrays, both BM25 CSR matrices, both transition directions, serialized HNSW or the full reference bundle as labeled. Sums exclude working storage and the shared neural features and weights (43.55 + 0.66 MB). Whole verifier peak RSS was 2.10 GB over 158.74 seconds. Mixed-channel time sums serial component times plus measured fusion. Each warm percentile uses 449 post-first requests, both slots, and includes candidate checks. Timings cover the route's maximum depth. The first query follows model/index construction. Separate load and contention evidence comes from [P9a](../experiments/results/deployment_rehearsal_v1/REPORT.md).

- Zero observed route failures. At K100, G underfilled 723/900 slots and tags 12/900. Other rows filled all slots. B, V and G contributed 16, 163 and 13 exclusive K500 hits respectively. Mean B/V, B/G and V/G Jaccard was .0330, .0077 and .0228. Complementarity alone did not improve three-way recovery. B + V + G retrieved 208/900 versus 233/900 for V and 302/900 for the frozen diagnostic.
- Bootstrap 95% intervals use 2,000 whole-query resamples with seed 42. K100 recall was 12.44% [10.00, 15.00] for V, 12.22% [9.78, 14.78] for three-way fusion, 17.56% [14.89, 20.56] for frozen K100. These marginal intervals describe sampling uncertainty on reused development data. They support neither a paired superiority test nor external generalization.
- Local FAISS 1.16.1, M16, efConstruction 128, efSearch 1,024, one thread. Build took 6.30 s at 13,490 documents/s. ANN overlap with exact was 100%, 99.98%, 99.979%, 99.948%, 99.811% at K10/50/100/200/500. This uses deep retrieval and prefix evaluation. A fresh service request at K10 may behave differently. [All cutoffs](../experiments/results/day11_stage1_v1/retrieval.csv)

## Evidence boundaries

The integrated report retains its original base commit, UTC times and per-file hashes. The code was in the working tree during measurement. The audit, graph converter, catalog, tournament and focused vector analysis at a8091fe match their recorded source hashes. The CLI, search and Workbench were still being revised during measurement. Commit 85869da subsequently isolated query closures, standardized UTC timestamps and added response scope, graph receipt and version checks. The saved tournament timings belong to the original run. The revised validator checked all 998,453 documents against the original expanded payload hash. The model experiments were preserved. No OpenSearch, Neptune or deployed application latency was measured.
