# Architecture and scope

Opening and destination tracks → OpenSearch hybrid retrieval + Neptune graph → Cornac relevance + sequence scoring → MMR/novelty/explanations → Streamlit.

## Milestones (2026)
- Dec 4: architecture and scope sign-off
- Dec 14: data synthesis and ingestion review
- Dec 15–16: candidate generation and ranking checkpoint
- Dec 18: working application and live defense

Rayyan Pasha owns all five pipeline modules. Implementation progress should be tracked through commits. Historical playlists do not establish exposure probabilities; IPS requires a controlled logging policy or defensible propensity estimates.
