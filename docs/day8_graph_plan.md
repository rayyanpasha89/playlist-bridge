# Day 8 — Graph CF, Neptune and dynamic tensors

Lecture: December 9, 2026. Adapt BioSkill Navigator examples to Playlist Bridge without changing the approved domain. The original lecture PDF is not reproduced in this public repository.

## Motivation
The fixed validation cohort at 10,000 tracks showed 73% hidden-song availability but only 11.67% Graph+BM25 recall at 100 candidates. Multi-hop discovery is an experimental challenger to the current direct/skip transition graph.

## Local comparisons
- Direct/skip transition baseline and Graph+BM25 baseline.
- Bipartite curator-song structural similarity: common neighbors, Jaccard, Adamic-Adar (discount prolific curators).
- Raw transition walks versus degree-normalized forward/reverse walks at 1/2/3 hops; use the reverse graph from destination.
- Personalized PageRank restart probabilities 0.1, 0.2, 0.4, 0.6; fixed iteration cap and dangling restart.
- Fusion of PPR with BM25 at the same candidate budget. Report recall, conditional recall, candidate coverage, novelty, popularity, latency and paired intervals. Preserve negative outcomes. Validation-only selection.
- SimRank, LightGCN and PinSage are subsequent model comparisons, not implemented in this runner.

## Cloud milestone
Use assigned shared resources only, or ask instructor before provisioning. Required configuration: approved region, assigned Neptune cluster/workbench or EC2 route, assigned S3 prefix and bulk loader IAM role, OpenSearch endpoint/index namespace and authentication method. Do not send or commit secret credentials. Use temporary credentials or an authorized profile locally and instance roles inside AWS. Never make a course cluster public or weaken security groups.

Proposed property graph labels: Track, Artist, Curator (pseudonymous), Playlist, Tag (if available). Relations NEXT_TRACK (count), CONTAINS (position), CURATED, PERFORMED_BY, HAS_TAG; timestamps only where observed. Use training-only data for benchmark graph, preserve edge direction and unique IDs, validate edge references and upload only within authorized private S3 prefix. Do not publish curator-level data or source records. Plan Gremlin and openCypher parity on identical seed IDs; benchmark fan-out/depth and profile queries, compare cloud results against local traversal semantics. Record actual path evidence for explanations. Graph cold-start requires independently available artist/tag metadata; distinguish new items from excluded catalog items.

AWS bulk loading, AWS OpenSearch HNSW, actual service latency and live path explanations remain unexecuted. No infrastructure changes have been made.

## Dynamic tensors
Use playlist timestamps for chronological aggregate popularity/transition drift; test static vs recent-window vs exponential decay. Test page-matrix/SVT or mSSA forecasting against last-observation and moving-average baselines using time-ordered holdout. Treat missing observations separately from observed zero. Consider sparse track/curator/time/signal representation; residual peeling only after defining an implicit outcome. Synthetic controls require an actual intervention and defensible comparison group, or an explicitly synthetic exercise. Historical playlists are not evidence of a current intervention effect.

## Presentation
Show before/after multi-hop recall and latency; restart sweep; hub/popularity trade-off; actual graph paths versus unsupported explanations; local/cloud parity; temporal comparison. Keep experiment registry and decision journal current after results are inspected.
