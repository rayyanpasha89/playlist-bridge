# Architecture and scope

## Implemented paths · 15 December 2026

- **Frozen offline reference.** Verified bundle → two endpoint-conditioned MLP slots, curator Adamic–Adar and training DF3 tags → RRF at 100 → independent rank-product decoder at depth 100 → artist MMR .25. The [model card](model_card_warm_v1.md) describes the evaluated policy.
- **Experimental search.** The [Day 11 adapters](../deployment/day11) stream normalized catalog documents and unmodified learned projections to one versioned hybrid mapping. Four BM25 profiles and FAISS HNSW inner product support separate tests. Metadata-only documents omit vectors and training popularity.
- **Graph.** Read-only pb1 snapshot → checked, prefix-converted CSVs and private manifest → scoped S3 staging → existing in-VPC loader and Gremlin readback. Outgoing and incoming transitions serve different slots. Scoped curator traversal verifies collaborative scores.
- **Acceptance.** [Automated verification](../verify_day11.py) keeps local, synthetic and service claims distinct. The [tournament](day11_data_report.md) compares candidates before decoding. Classroom services remain unverified and disconnected from release serving.

## Original proposal

Opening and destination tracks → OpenSearch hybrid retrieval + Neptune graph → Cornac relevance + sequence scoring → MMR/novelty/explanations → Streamlit.

## Milestones (2026)
- Dec 4: architecture and scope sign-off
- Dec 14: data synthesis and ingestion review
- Dec 15–16: candidate generation and ranking checkpoint
- Dec 18: working application and live defense

Rayyan Pasha owns all five pipeline modules. Implementation progress should be tracked through commits. Historical playlists do not establish exposure probabilities; IPS requires a controlled logging policy or defensible propensity estimates.
