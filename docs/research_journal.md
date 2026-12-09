# Research journal and decision protocol

Owner: Rayyan Pasha. Approved project: recommend ordered middle tracks given opening and destination songs.

For every run retain code commit, data checksum, split, seed, parameters, model objective, metric definitions, timing scope, hardware class and result files. Record the original hypothesis, evidence, alternative explanations, limitations, decision and next experiment. A negative or inconclusive result is a valid finding. Never invent a reason for a model failure; test the suspected cause with a controlled comparison.

Status vocabulary: planned = not implemented; code ready = written but not yet executed by the student; pilot = saved historical notebook output; verified = local execution with committed artifacts reviewed. Cloud metrics must be measured on the actual deployment.

Immediate sequence: reproduce Day 6 and gather trade-off evidence; inspect EDA; compare local retrieval under common candidate budgets; expand catalog and freeze a common query cohort; modularize ranking and compare additional models; add real cloud retrieval and reranking; evaluate cold start and exploration; deploy and benchmark. Explicit-rating methods belong in a separate MovieLens experiment unless an appropriate rating signal exists.

Before a public push, inspect git diff --cached and ensure only aggregate results, source code and approved documentation are included. Do not publish raw playlists, curator names, AWS credentials, local paths containing private data, or personal feedback logs.

## Decision 001: current pilot constraints

Day 6 notebook records NDCG@10 0.0192 for shrunk ItemKNN, 0.0191 for implicit ALS, and 0.0186 for BPR. Candidate recall rose from 0.069 to 0.077, but the paired interval includes zero. Only 38.8% of hidden test positions were inside the pilot catalog. These are historical notebook results, not a new execution. Retrieval and catalog eligibility deserve investigation before assuming a more complex ranker is needed.

## Guardrails

The existing charter requires +5 percentage points candidate recall, +0.01 NDCG versus the stronger basic baseline, coverage at least 5%, Gini reduction at least 0.02, ILD gain at least 0.05 and loss in NDCG no greater than 0.01; deployed warm p95 below 150 ms. Report displayed top-five pair exposure separately from position-level ranking exposure. Inverse popularity scaling is not causal IPS. Never use test results for hyperparameter selection.

## Decision 002: student-local results, commit ac58743

The student reproduced all eight historical quality rows on the same dataset hash. Validation retrieval: opener 7.22%, graph 8.22%, graph + TF-IDF and graph + BM25 each 10.00%, all three channels 8.56%. Each two-channel hybrid gains 2.78 percentage points versus opener, with individual paired intervals excluding zero; selection and multiple comparisons limit inference. Hypothesis: correlated lexical channels may overweight text. Next: test channel overlap, unique target hits, weighted RRF and catalog expansion on the identical endpoint cohort. Do not compare changing query populations. The full training catalog contains 85,051 IDs; only 2,500 are in the pilot. Validation hidden catalog availability is 45.22%.

At validation popularity alpha 0.1 / MMR lambda 0.4, NDCG 0.01831, artist ILD 0.79126, artist Gini 0.83351, coverage 59.64%; baseline NDCG 0.01865, ILD 0.68063, Gini 0.85851, coverage 52.96%. Meets provisional delta guardrails on these position-level metrics; displayed-slate exposure needs a separate audit. No exact pair recovered on validation in this sweep. Keep as a candidate, not a production claim.

Actual float32 model arrays: dense ItemKNN 25 MB, ALS 1.697664 MB. At 100x catalog, estimated dense KNN 250 GB vs ALS 33.377664 MB at fixed curator count. The synthetic 100x scoring benchmark is not trained-scale or cloud latency. ALS folding-in known endpoints: validation NDCG 0.01887 vs 0.01752; p95 solve 0.0231 ms. Raw 32-factor ALS log-popularity/norm correlation 0.9508; normalized affinity reduces direct magnitude effects, correlation alone does not prove exposure bias.

## Decision 003 — catalog and channel diagnostics (591abef)

At 2,500/5,000/10,000 tracks, availability 45.22/59.33/73.00%; Graph+BM25 recall 10.00/11.33/11.67%; conditional recall 22.11/19.10/15.98%. At 10,000: 105/900 hidden positions recovered, 552 available but missed, 243 outside catalog. Gain over opener +4.33 pp (individual paired interval +2.22 to +6.67 pp). TF-IDF/BM25 overlap 75.48%; graph/text ~3.5%. Equal three-channel fusion 9.22%, graph double weight 11.33%. Redundancy is supported, not proven; zero-match tie backfill can contribute. Next: fixed cohort budget sweep and positive-match ablation; sparse collaborative ranking and latent factors; score blending and displayed-slate exposure. All development selection remains validation-only.

## Decision 004 — foundation before further complexity

Student-local Day 1–7 results at 10,000 tracks: Graph+BM25 recall@100 11.67%, at 500 candidates 21.89% vs graph-only 22.00%. Best observed NDCG 0.02413 with ItemKNN shrinkage 5 and zero direct retrieval score weight in the ranking stage (retrieval still supplies candidates); 9/450 queries had both hidden songs in the 20x20 decoder pool, zero exact top-five bridges. Displayed artist Gini 0.9422. These observations motivate a data audit and a stage-by-stage oracle diagnostic before increasing model complexity. Existing results remain archived. Original email absolute targets and later relative targets are separate; no silent replacement. Day 8 graph run remains unverified at this commit.

## Decision 005 — metadata identity gate and name recovery (b0b818d)

Both MSD sources contain 1,000,000 records. For 85,051 known training song IDs, 84,758 (99.66%) agree one-to-one across both sources; 293 one-to-many identities represent 8,698 positions. Strict agreement covers 613,454/1,393,651 original positions (44.02%), not 99.66% of raw data. The two sources share provenance, so agreement is consistency rather than independent identity verification. Known-ID name matching: 242,353/252,528 unique matches agree (95.97%); only 10,852/771,499 unmatched positions have a unique exact-name candidate, 4,234 ambiguous, 756,413 none. Even perfect unique-candidate recovery adds at most 0.78 percentage points of original positions. Reject automatic name rescue; preserve behavior IDs even if track-level metadata is ambiguous. Release year present in 77.60% of strict catalog, basic identity/duration complete. Do not use retrospective artist popularity as a historical feature by default.

## Decision 006 — sequence integrity and failure funnel (ecea54a)

81,330 raw contiguous four-distinct-track windows equal provided-segment windows, zero segment mismatches reported. 1,169 repeated training windows; preserve genuine recurring transitions and exclude evaluation duplicate windows. Training-year missing rates range 53.82–64.01%; the issue spans years. 31,437/84,813 IDs with names have multiple normalized name pairs, and 9,430 normalized name pairs have multiple IDs. These are ambiguity flags, not ground-truth errors. Fixed 450-query validation: 245 both hidden IDs available at 10k, 25 both retrieved @100, 5 both inside retrieval-ordered decoder depth 20, 0 exact top five. Raising depth to 100 makes all 25 available to decoder but still zero exact. First-rank oracle 245/245, bottom-injection oracle zero (existing ranks preserved). The first-rank oracle proves representability, not optimal ranking. This diagnostic does not use the learned ranker. Biggest losses are catalog exclusion (205 queries) and retrieval (220 queries); distinguish catalog truncation from truly unseen songs next, quantify graph connectivity and mapping bias. AWS on hold until data gates are reviewed. No new infrastructure.

## Decision 007 — catalog truncation, selection bias and topology (3c3aab1)

Full training catalog 85,051 songs: 836/900 hidden positions available (92.89%), both hidden songs available in 390/450 queries (86.67%). At 10k: 657/900 positions, 245/450 pairs. Of 243 missing positions at 10k, 179 are training-tail songs and 64 unseen in matched training. Prefer full behavioral candidate universe; smaller catalogs remain profiling controls. Strict metadata available for 823/900 hidden positions; 293 ambiguous track IDs must not cause deletion of valid behavioral song IDs. Raw artist-name frequency bins have missingness 90.49% (once) vs 45.01% (>1000), with name groups imperfect proxies and no causal inference. Only 28,417/70,940 training playlists have a valid four-track window. Full directed transition graph: 290,087 edges, 15,366 isolates, 27,789 zero outgoing degree, largest weak/strong components 77.21%/47.54%; top 1% degree share 21.36%. Graph-only retrieval cannot cover all nodes; independently keyed metadata provides possible routes. Source inventory confirms HDF5 316,104,481 bytes and Last.fm SQLite 594,083,840 bytes, not yet validated. Next: inspect schemas and integrity, join audio descriptors and tags on strict IDs, quantify support by frequency and graph isolation; retain unjoined behavior IDs. AWS remains on hold.
