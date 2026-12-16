# Architecture and scope

## Implemented paths · December 16, 2026

- **Frozen offline reference.** Verified bundle → two endpoint-conditioned MLP slots, curator Adamic–Adar and training DF3 tags → RRF at 100 → independent rank-product decoder at depth 100 → artist MMR .25. The [model card](model_card_warm_v1.md) describes the evaluated policy.
- **Experimental search.** The [Day 11 adapters](../deployment/day11) stream normalized catalog documents and unmodified learned projections to one versioned hybrid mapping. Four BM25 profiles and FAISS HNSW inner product support separate tests. Metadata-only documents omit vectors and training popularity.
- **Graph.** Read-only pb1 snapshot → checked, prefix-converted CSVs and private manifest → scoped S3 staging → existing in-VPC loader and Gremlin readback. Outgoing and incoming transitions serve different slots. Scoped curator traversal verifies collaborative scores.
- **Acceptance.** [Automated verification](../verify_day11.py) keeps local, synthetic and service claims distinct. The [tournament](day11_data_report.md) compares candidates before decoding. The [classroom measurements](../experiments/results/sprint6_v1/REPORT.md) verified 85,051 indexed documents, 99.90% top-100 ANN overlap and 900/900 weighted graph digests. The frozen release remains local.

## Which route is running?

| Route | Retrieval and ranking | Boundary |
|---|---|---|
| Reference | Seed-86 MLP, curator and tags, or explicit classical controls | Local verified assets. The popularity override uses training counts only |
| Sprint cascade, local | Exact learned inner product and directed snapshot neighbors, compact fusion, selected ranker, displayed explanations | No service calls. The 16.82 ms CPU number concerns just this backend |
| Sprint cascade, classroom search | BM25 A and HNSW per position, local graph, equal RRF, 100 per slot, blend, logistic or switch and display policy | Two workers. Optional single-entry validated search cache. The measured uncached caller p95 was 531.06 ms |
| Private graph verification | In-VPC scope checks, two weighted directions and bounded fixtures | Service proof is separate. Combined host profiling is blocked |
| Quality experiment | Eight-source union, fixed booster, rank product, artist MMR, optional fifth alternative | Local development challenger. It changes the candidate set |
| Cold start | Text search or [ordered fallback](../deployment/sprint/cold_bridge.py) using training vocabulary and available known endpoint evidence | Inputs may be new. Suggestions are warm. Missing transitions display a dash |
| Listening study | Separate opt-in [blinded mode](listener_study.md) uses randomized saved alternatives | No scoring, demo telemetry or enrollment in preview. Collection remains disabled |

[App controls](../app/app.py) reset only the active session. The resource cache contains verified models and indexes. A cache miss can reload private assets, so process initialization and steady-state timings stay separate. The [visibility audit](../experiments/results/quality_v1/visible.html) counts positions that reach the screen. A stored distinct top ten is a different output.

For the three-stage experiment, retrieval emits ordered IDs and channel ranks. Stage 2 sees the same 90,000 entries for every matched comparison. Stage 3 selects among ordered pairs. A zero training count means an unobserved transition. A parity failure must invalidate a profile even if the demonstration can display a fallback. [Deployment gate](deployment_window_runbook.md#joint-profile-approval-boundary) · [Technical report](technical_report.md)

## Original proposal

Opening and destination tracks → OpenSearch hybrid retrieval + Neptune graph → Cornac relevance + sequence scoring → MMR/novelty/explanations → Streamlit.

## Milestones (2026)
- Dec 4: architecture and scope sign-off
- Dec 14: data synthesis and ingestion review
- Dec 15–16: candidate generation and ranking checkpoint
- Dec 18: working application and live defense

Rayyan Pasha owns all five pipeline modules. Implementation progress should be tracked through commits. Historical playlists do not establish exposure probabilities; IPS requires a controlled logging policy or defensible propensity estimates.
