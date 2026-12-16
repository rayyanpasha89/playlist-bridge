# Playlist Bridge · defense speaking notes

Rayyan Pasha · solo capstone · December 18, 2026

Follow the [instructor folder](https://drive.google.com/drive/folders/1gNmIgIcrsVARfreaZYsEH0LeKAGLW5o2) and its 15-minute presentation and eight-minute Q&A template. The clock includes showing evidence. Finish the recommendation at 14:30. No slides have been generated.

## Fifteen-minute narrative

### 00:00–02:00 · Problem and decision

“Pick the opening track and the destination. What could you play in between? Playlist Bridge suggests five ordered alternatives. I’m asking for a small listening study before any product rollout. I can demonstrate reproducible candidate recovery and greater variety. I cannot yet tell you that people prefer these transitions.”

Open the [local demo](sprint_demo.md) on a preloaded reference request. Show one alternative and its three transition counts. Ask the audience to imagine two people choosing different valid bridges. Historical replay gives one observed answer. It penalizes plausible alternatives. The product question is whether the result helps someone build a playlist faster, with appropriate discovery and control.

### 02:00–03:30 · Data and scope

Trace an AOTM playlist through original ordering, strict song and track resolution and a curator interaction. Quote the 101,343 timestamped playlists and 70,940 training playlists. Point to the [two strict time inequalities](day11_data_report.md). Explain why an unknown position breaks a sequence. A partial playlist still provides co-membership evidence. A gap never becomes a transition.

Separate 85,051 behavior-supported songs from 913,402 metadata-only identities. A searchable catalog of 998,453 identities is a different experiment from a served warm catalog. Mention the actual coverage of 84,758 strict warm joins and 67,606 songs with tags. No demographics, ratings or impression histories were available.

### 03:30–05:00 · Why sparsity drove the design

Only 42,901 warm songs appeared in valid training windows. Context learned directly from windows has a support problem. Explain the complementary curator overlap, tags and playlist-membership factors. Tag data is retrospective and cannot establish what a particular curator knew years ago. Acoustic fields were available for exploration. They do not enter the frozen model.

Show the cold example. Remove its description and use the popularity switch. Explain the 200-input routing exercise, including the two entirely popularity-backed cases. Filling a slate measures availability. It does not measure preference for a new song.

### 05:00–06:30 · Evaluation protocol

Draw two endpoints, two hidden positions and an ordered pair. Count one relevant song per position. Recall@100 is the ceiling the ranker inherits. Precision@10 divides position hits by ten available places. NDCG rewards earlier recovery. MAP@10 equals truncated reciprocal rank in this one-target setting. Exact pair success is stricter.

Use the 450 development queries and 900 target positions, retaining 64 warm-ineligible misses. Bootstrap whole queries 2,000 times. Separate the frozen later panel of 1,000 queries, where 513 of 2,000 targets were outside the catalog. Mention reconstruction of earlier pilot exclusions and the missing original per-query exposure digest.

### 06:30–08:30 · Comparison and failure

Show the [scorecard](../experiments/results/sprint6_v1/REPORT.md). Cornac MostPop recovered 63 positions at K100. The service ANN returned 112. Equal-rank fusion of text, ANN and directed edges returned 107. The original neural, curator and tag reference returned 158. Explain the fixed budget and how a channel with exclusive positives can displace more useful candidates.

Read 31 raw top-ten hits, 41 for the blend, 40 for the stack and 20 for the transferred tree. NDCG lift remained uncertain. Then show the [new comparison](../experiments/results/quality_v1/comparison.html). “I moved upstream. The wider union found 575 of 2,000 positions. Equal fusion kept 240. Learning from earlier playlists kept 317, versus the frozen model's 220. Recall improved by 4.85 points, with a paired interval from 3.40 to 6.20. The same model gained 3.45 points on the next 1,000 playlists. Only two exact bridges per thousand.” These were separate samples from the same validation period. The [protected card](model_card_warm_v1.md) remains warm-v1 only, 9.95% recall and no exact top-five pairs in 1,000 later queries.

### 08:30–10:00 · Architecture and fallback

Explain text and vector fields in one index, a simulated memory budget checked against the live sample, directed graph edges in private Neptune, RRF, heavier ranking and MMR. A 128-dimensional input and a 128-dimensional learned projection are different. The epsilon floor left 260 projections shorter than unit length. Inner product reproduced every audited score. Cosine changed 51 top-500 orders. HNSW is a speed and memory trade-off with measured neighbour overlap.

In **Sprint cascade**, expand a blend explanation and read an actual channel rank and contribution. A missing path means insufficient observed evidence. The displayed training counts have a different source from a live Neptune request. The Mac uses a snapshot for that part. Show the scoped Workbench evidence separately. Demonstrate the cold or anonymous route if time permits.

### 10:00–11:30 · Value and cost

Propose a consented crossover study comparing the frozen system and a simple baseline with blinded order. Measure time to the first accepted bridge, fraction accepted, edits, skips and perceived transition quality. Treat saves and completion as future observations. A scenario of 1,000 sessions saving 30 seconds each would save 8.3 hours. This is arithmetic using hypothetical inputs. No measured retention lift, dollar ROI or personal AWS bill is available.

### 11:30–13:00 · Four rollout gates

1. Preserve the current release and validate transfer on a fresh independently defined cohort.
2. Rehearse read-only integration on an approved private host. Compare snapshot and live order, cold fallback and fault behavior with the same request budget.
3. Conduct the blinded listening study with consent and retention limits. Monitor concentration and unknown-track failures alongside acceptance.
4. Consider a limited online experiment only after user value, deployment latency, fallback rate, budget, ownership and rollback criteria have been agreed. Roll back on integrity or exposure regressions.

### 13:00–14:30 · Risks and recommendation

Quote the two backend p95 timings, 37.1 ms local and 531.1 ms with remote search and local graph. The latter misses 150 ms. The true combined deployed p95 remains unknown. In **Quality experiment**, toggle discovery and generate again. Slates showing a tail song rose from 225 to 621 of 1,000 while artist diversity slipped .0053. The first four alternatives never changed. A diverse list can still concentrate attention across sessions. Training frequency is only an exposure proxy. Explicitly decline a demographic fairness claim.

“Keep the frozen model as the offline reference. Preserve the classroom results, fix retrieval latency and test usefulness with listeners before expanding the catalog or deploying.”

### 14:30–15:00 · Transition

Return to one suggested bridge and the corresponding evidence. Invite questions. Keep the [data report](day11_data_report.md), [development results](../experiments/results/sprint6_v1/REPORT.md), [model card](model_card_warm_v1.md) and [operations guide](sprint_demo.md) open. The historical dashboard remains a separate research artifact.

## Eight-minute technical Q&A

Allow one minute per topic. Give the short answer first, then offer one concrete check.

1. **What prevents leakage?** All interaction counts, transitions, graph edges, behavioral factors and fitted vocabularies use training membership only. Prefix fitting stops before the supervision interval. Metadata timing is a remaining caveat. Show the raw reconstruction and null and gap checks.
2. **Why BM25 plus HNSW?** Exact names and rare title terms differ from learned contextual similarity. BM25 term saturation and length normalization address document variation. HNSW trades construction memory and approximate answers for lookup flexibility. Show the K100 ANN overlap and retrieval recall separately.
3. **Why graph storage and direction?** Co-selection through a curator and an observed next track are different facts. Reverse edges answer what precedes the destination. Scoped, bounded traversals limit expansion. Compare weighted neighbour digests and two-hop Adamic–Adar fixtures. Neptune adds inspectable relationships and a network cost.
4. **Why RRF, then another ranker?** RRF sums 1/(60 + rank), so differently scaled channel scores need no raw averaging. It ignores score gaps. The logistic model uses raw features through a fitted standardized relationship. The alternative blend rescales within the candidate set and renormalizes missing channels. Neither estimates listener satisfaction.
5. **Which model lost?** The historical masked Transformer was slightly ahead standalone but its hybrid recovered 17.22% versus 17.56% for the smaller MLP. The transferred pair tree recovered only 20 positions at ten. The newer pointwise booster uses a wider union and different supervision. Its first-sample P@10 gain over warm-v1 was .00230 [.00140, .00320]. No conclusion that all Transformers or all tree rankers fail follows.
6. **How do you defend the metrics?** State the 900 denominator and the difference between 31 raw hits and 29 after independent pair decoding. Use the direct raw comparison when claiming Day 13 improvement. The bootstrap preserves the two-slot correlation. Repeated exploration and curator dependencies limit inference.
7. **Is debiasing effective?** MMR improves artist variety within a slate. Gini measures concentration across slates. The .0005 floor clipped 85,018 of 85,051 training-frequency proxies. Without logged assignment probabilities, inverse popularity cannot identify an unbiased counterfactual effect.
8. **Why no production launch?** Retrieval dominates remote time. Measure a private host with actual service calls and realistic concurrency. The lab has an expiry, capacity and permission limits. Demonstrate the local fallback and show what the proof covers. No fabricated traffic, costs or impact.

## Authorship and limitations

Rayyan Pasha owns the solo capstone. Disclose AI-assisted implementation, test execution, analysis and preparation of these notes. Verify the evidence and be prepared to explain the code personally. No peer review, oral grade, instructor sign-off or production acceptance is implied.

### Backup question · Would a larger search budget fix the low scores?

On the first additional validation sample, 60 of 141 targets sharing an endpoint artist appeared in the top ten. Only 38 of 1,433 targets by different known artists did. These are descriptive slices. In a separate [training-only comparison](../experiments/results/quality_v1/context.json), extra search raised the count of available pairs from 195 to 209. With the same scorer, both-song retention at 100 fell from 96 to 94. The broader model improved NDCG against a simpler control, but its primary pair comparison was uncertain. I kept the frozen release. A listener could prefer a different bridge, and we have no preference data to establish that.
