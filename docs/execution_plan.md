# Playlist Bridge — execution plan (2026-12-09)

Owner: Rayyan Pasha. Preserve the original sign-off, current code and all historical measured results. This is an extension, not a restart.

## Research contract
Every experiment has a motivation, hypothesis, baseline, controlled variables, data/split hash, measured outputs, uncertainty, interpretation, limitation, decision and next step. Hypotheses are not explanations until tested. Keep all results, including negative results. The existing validation panel has been repeatedly inspected; freeze the final model before evaluating an independent confirmation cohort. Avoid claims of Spotify production parity; compare published algorithm families under a common task and dataset.

## Milestones and gates
- Dec 9–10: raw data/schema audit, source and ID inventory, leakage checks, oracle failure decomposition. Submit Day 6 measured comparison by Dec 10 EOD. Gate: reproducible audit; no unresolved identity or leakage assumptions hidden.
- Dec 10–12: MSD metadata and Last.fm joins, field-level coverage, ambiguity and unmatched analysis, data dictionary, training-only feature construction. Gate: exact identifier provenance and documented missingness; validate fuzzy matches before adoption.
- Dec 12–14: approved S3 prefix, OpenSearch team1 namespace, Neptune graph CSVs, in-VPC query access. Gate: ingestion status, vertex/edge/doc counts and query parity; no unauthorized resources or cost.
- Dec 14–16: compare structural CF/PPR, semantic search, sparse KNN/MF, joint Markov bridge, learning-to-rank; neural challengers only after baseline and data gates. Gate: common cohorts, paired comparisons and documented trade-offs.
- Dec 16–17: select configurations using validation, integrate Streamlit, path evidence, feedback propensity logging, run deployment latency and failure tests. Gate: actual service results and no invented live feedback.
- Dec 18: defense and final report. Prioritize required architecture and a reproducible working system over exhaustive deep model coverage.

## Original KPI accountability
Original email preliminary absolute targets: NDCG@10 >= .65; Recall@10 >= .60; Hit Rate@10 >= .70; candidate recall@100 >= .85; coverage@10 >= .20; Gini <= .50; ILD >= .50; novelty >=10% improvement; rank/rerank <150 ms; end-to-end <2s. Later charter relative targets: recall +5 percentage points over opener; NDCG +.01 over stronger basic baseline; coverage >=5%; Gini reduction .02; ILD +.05 with NDCG loss <=.01; warm deployed p95 <150 ms. Keep both, define metric denominators and document revisions with instructor. Historical item recovery is not identical to subjective musical coherence.

## Task split
Assistant: write/review code and documentation, literature review, analyze pushed aggregate evidence, propose decisions. Student: acquire authorized data and AWS access, execute commands and inspect outcomes, review implementation and decisions, comply with course AI disclosure policy. No background work or direct cloud access assumed.

## Current sprint
1. Run foundation audit; inspect missingness, raw identity and segment consistency, graph/decoder oracle results.
2. Obtain metadata sources: original AOTM archive already verified; MSD song/track ID mapping and metadata catalog, audio feature source if available, Last.fm track-keyed tags. Check terms and file sizes before downloading; do not download full audio feature corpus without agreement.
3. Obtain instructor-approved AWS region, profile/auth method, assigned Neptune/Workbench, OpenSearch domain/index prefix, S3 prefix and bulk loader role, EC2/SSM route, budgets and shutdown policy. Read-only discovery first.
4. Run Day 8 graph tournament, then review outputs. No new model tournament until data/metric issues are understood.

## Security and evidence
No passwords, access keys, tokens, private raw data, endpoints or account identifiers in public Git. Use authorized local credentials and in-VPC roles. Do not create or modify shared cloud resources without explicit permission. Commit aggregate CSV/JSON, charts, code and reports only.

## Current master schedule
The scheduling and current-sprint sections above are historical. Follow [master completion plan v1](master_completion_plan.md) for the Dec 9–18 critical path. Original KPI commitments and research contract remain preserved.
