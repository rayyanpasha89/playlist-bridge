# Playlist Bridge · defense speaking notes

Rayyan Pasha · solo capstone · December 18, 2026

Follow the [instructor folder](https://drive.google.com/drive/folders/1gNmIgIcrsVARfreaZYsEH0LeKAGLW5o2) and its 15-minute presentation and eight-minute Q&A template. The clock includes showing evidence. Finish the recommendation at 14:30. No slides have been generated.

**Before projecting** open the [demo](http://127.0.0.1:8501), [course walkthrough](http://127.0.0.1:8502), [offline results](../experiments/results/quality_v1/defense.html), [local source guide](../README.md) and the [service report](../experiments/results/sprint6_v1/REPORT.md). Keep the [two-page brief](../output/pdf/Playlist-Bridge-Defense-Brief.pdf) as backup. Use page one for the failure analysis, page two for classroom ranking and the [technical report](technical_report.md) for follow-up questions. In the browser share only the chosen tab. Do not project infrastructure identifiers, authentication screens, private links or evaluation labels.

For a shorter professor review, use the [five-minute script](professor_walkthrough.md). For the question about which ranking gains were visible use [the archived classroom comparison](../experiments/results/sprint6_v1/walkthrough.html). The original 450 and the later validation samples have different endpoint distributions.

## Fifteen-minute narrative

### 00:00–02:00 · Problem and decision

“Pick the opening track and the destination. What could you play in between? Playlist Bridge suggests five ordered alternatives. I’m asking for a small listening study before any product rollout. I can demonstrate reproducible candidate recovery and greater variety. I cannot yet tell you that people prefer these transitions.”

Open the [local demo](sprint_demo.md) on a preloaded reference request. Show one alternative and its three transition counts. Ask the audience to imagine two people choosing different valid bridges. Historical replay gives one observed answer. It penalizes plausible alternatives. The product question is whether the result helps someone build a playlist faster, with appropriate discovery and control.

### 02:00–03:30 · Data and scope

Trace an AOTM playlist through original ordering, strict song and track resolution and a curator interaction. Quote the 101,343 timestamped playlists and 70,940 training playlists. Point to the [two strict time inequalities](day11_data_report.md). Explain why an unknown position breaks a sequence. A partial playlist still provides co-membership evidence. A gap never becomes a transition.

Separate 85,051 behavior-supported songs from 913,402 metadata-only identities. A searchable catalog of 998,453 identities is a different experiment from a served warm catalog. Mention the actual coverage of 84,758 strict warm joins and 67,606 songs with tags. No demographics, ratings or impression histories were available.

### 03:30–05:00 · Why sparsity drove the design

Only 42,901 warm songs appeared in valid training windows. Context learned directly from windows has a support problem. Explain the complementary curator overlap, tags and playlist-membership factors. Tag data is retrospective and cannot establish what a particular curator knew years ago. Acoustic fields were available for exploration. They do not enter the frozen model.

Show a preloaded **Cold start → Build an ordered bridge** example with both endpoints new. Explain the dash for unavailable history. On 252 internal cases all five alternatives filled. Metadata increased top-ten hits from three to eleven but lost the only joint hit. Use the popularity override if needed. Filling a slate measures availability.

### 05:00–06:30 · Evaluation protocol

Draw two endpoints, two hidden positions and an ordered pair. Count one relevant song per position. Recall@100 is the ceiling the ranker inherits. Precision@10 divides position hits by ten available places. NDCG rewards earlier recovery. MAP@10 equals truncated reciprocal rank in this one-target setting. Exact pair success is stricter.

Use the 450 development queries and 900 target positions, retaining 64 warm-ineligible misses. Bootstrap whole queries 2,000 times. Separate the frozen later panel of 1,000 queries, where 513 of 2,000 targets were outside the catalog. Mention reconstruction of earlier pilot exclusions and the missing original per-query exposure digest.

### 06:30–08:30 · From better retrieval to weak pair recovery

Show the [scorecard](../experiments/results/sprint6_v1/REPORT.md). Cornac MostPop recovered 63 positions at K100. The service ANN returned 112. Equal-rank fusion of text, ANN and directed edges returned 107. The original neural, curator and tag reference returned 158. Explain the fixed budget and how a channel with exclusive positives can displace more useful candidates.

On the identical 90,000 candidate entries, raw fusion gave 31 top-ten hits, the blend 41, the stack 40 and the transferred tree 20. Logistic Precision@10 improved .00100 [.00011, .00200]. Its NDCG gain interval crossed zero.

Select **Recall** in the [dashboard](../experiments/results/quality_v1/defense.html). “I moved upstream. A wider union found 575 of 2,000 positions. Equal fusion kept 240. Learning from earlier playlists kept 317, versus the frozen model's 220. Recall improved by 4.85 points, with a paired interval from 3.40 to 6.20. The same model gained 3.45 points on the next 1,000 playlists.” Both samples come from the same validation period. The samples overlap on 239 curator names. Resampling whole names gives a pooled gain of 4.15 points [3.17, 5.24].

Select **Pair losses**. “For 1,000 playlists I could look up both hidden songs in 707 cases. Retrieval supplied both in 132. Ranking kept both in 72. I constructed every one of those pairs. Only 13 made the shortlist and two made the final five. A perfect last step could recover at most 13.” Keep the [protected warm-v1 result](model_card_warm_v1.md) separate, with 9.95% recall and zero exact top-five pairs in 1,000 later queries.

### 08:30–10:00 · Architecture and fallback

Explain text and vector fields in one index, a simulated memory budget checked against the live sample, directed graph edges in private Neptune, RRF, heavier ranking and MMR. A 128-dimensional input and a 128-dimensional learned projection are different. The epsilon floor left 260 projections shorter than unit length. Inner product reproduced every audited score. Cosine changed 51 top-500 orders. HNSW is a speed and memory trade-off with measured neighbour overlap.

In **Sprint cascade**, expand a blend explanation and read an actual channel rank and contribution. The displayed counts use a local training snapshot. A zero means no observed transition. On the walkthrough page show the completed warm index of 85,051 documents and the scoped Workbench counts of 175,722 vertices and 2,868,316 edges. The directed graph probe matched 900 of 900 weighted lists. Identify any saved run explicitly.

### 10:00–11:30 · Value and cost

Open **Playlists** in the [display comparison](../experiments/results/quality_v1/visible.html). “On the second thousand playlists the challenger displayed a correct song in the right position 36 times, compared with 26 for the reference. The interval includes zero. Only three displays contained both songs anywhere. Two already had the order right.” Switch to **Cross-artist playlists**. “When both hidden artists differed from the endpoints, even free rearrangement of those five alternatives could not recover a single pair on this sample.”

The [blinded pilot](listener_study.md) compares the challenger with warm-v1, the opening-only baseline and historical bridges. Volunteers may skip or stop. Record preference, coherence, smoothness, novelty, discovery and willingness to save. Analyze participants as the independent units, separating full listening from metadata judgments. There are no responses or licensed clips yet. Time saved, actual saves and retention would require future instrumentation. If 1,000 sessions each saved 30 seconds, the total would be 8.3 hours. This is a business illustration with hypothetical inputs.

### 11:30–13:00 · Four rollout gates

1. Preserve the current release and validate transfer on a fresh independently defined cohort.
2. Rehearse read-only integration on an approved private host. Compare snapshot and live order, cold fallback and fault behavior with the same request budget.
3. Conduct the blinded listening study with consent and retention limits. Monitor concentration and unknown-track failures alongside acceptance.
4. Consider a limited online experiment only after user value, deployment latency, fallback rate, budget, ownership and rollback criteria have been agreed. Roll back on integrity or exposure regressions.

### 13:00–14:30 · Risks and recommendation

For Day 14, show the [projector handout](../output/pdf/Playlist-Bridge-Day14-Timing.pdf). Say “I timed the click until five choices appeared. With the model loaded, the local P95 was about 61 milliseconds for two known songs and 49 for a new listener using tags. I repeated one example in each mode. The remote path took much longer.”

Select **Latency**. The first Mac profiles measured 37.07 ms local and 531.06 ms with remote search and local graph, across 200 warm requests each. A separate matched CPU optimization reduced p95 from 32.99 to 16.82 ms. The six forced cache hits bypassed search. No remote SLA claim. The warm index took 576 MB primary storage. The private CPU fallback needs about 189 MB of assets with the optional challenger.

In **Quality experiment**, toggle discovery and generate again. Slates showing a tail song rose from 225 to 621 of 1,000 while artist diversity slipped .0053. The first four alternatives never changed. A diverse slate can still concentrate attention across sessions. Training frequency is only an exposure proxy. Explicitly decline a demographic fairness claim.

“Keep the frozen model as the offline reference. Preserve the classroom results, fix retrieval latency and test usefulness with listeners before expanding the catalog or deploying.”

### 14:30–15:00 · Transition

Return to one suggested bridge and the corresponding evidence. Invite questions. Keep the [data report](day11_data_report.md), [development results](../experiments/results/sprint6_v1/REPORT.md), [model card](model_card_warm_v1.md) and [operations guide](sprint_demo.md) open. The historical dashboard remains a separate research artifact.

## Eight-minute technical Q&A

Allow one minute per topic. Give the short answer first, then offer one concrete check.

1. **What prevents leakage?** All interaction counts, transitions, graph edges, behavioral factors and fitted vocabularies use training membership only. Prefix fitting stops before the supervision interval. Metadata timing is a remaining caveat. Show the raw reconstruction and null and gap checks.
2. **Why BM25 plus HNSW?** Exact names and rare title terms differ from learned contextual similarity. BM25 term saturation and length normalization address document variation. HNSW trades construction memory and approximate answers for lookup flexibility. Show the K100 ANN overlap and retrieval recall separately.
3. **Why graph storage and direction?** Co-selection through a curator and an observed next track are different facts. Reverse edges answer what precedes the destination. Scoped, bounded traversals limit expansion. Compare weighted neighbour digests and two-hop Adamic–Adar fixtures. Neptune adds inspectable relationships and a network cost.
4. **Why RRF, then another ranker?** RRF sums 1/(60 + rank), so differently scaled channel scores need no raw averaging. It ignores score gaps. The logistic model uses raw features through a fitted standardized relationship. The alternative blend rescales within the candidate set and renormalizes missing channels. Neither estimates listener satisfaction.
5. **Why keep independent pair ranking?** A training-only partner bonus gained three complete pairs and displaced three. A separate learned full-matrix compatibility score preserved the slot weights but reduced correct shortlists from 16 to 15 in 1,322 training checks. Artist diversity improved, exact five stayed at three. The earlier masked Transformer was slightly ahead standalone but its hybrid recovered 17.22% versus 17.56% for the smaller MLP. These are specific negative comparisons.
6. **How do you defend the metrics?** State the 900 denominator and the difference between 31 raw hits and 29 after independent pair decoding. Use the direct raw comparison when claiming Day 13 improvement. The bootstrap preserves the two-slot correlation. Repeated exploration and curator dependencies limit inference.
7. **Is debiasing effective?** MMR improves artist variety within a slate. Gini measures concentration across slates. The .0005 floor clipped 85,018 of 85,051 training-frequency proxies. Without logged assignment probabilities, inverse popularity cannot identify an unbiased counterfactual effect.
8. **Why no production launch?** Full-depth server medians alone were 161 and 171 ms on the small pooled probe. HTTP residuals include scheduling and buffers. Joint latency and listener value remain unknown. A CPU machine is sufficient for the next rehearsal. The remaining dependencies are an approved route to the existing private host and consented use of the study.

### Reserve answers if challenged

- **Can you prove this helps users?** Historical recovery is one proxy. Even the visible change of +1.00 point has an interval of −0.19 to +2.24. No human responses exist. The next product test should count actual saves per eligible session under consent.
- **Why avoid another semantic integration?** Unresolved artist text already gave 69 new targets in the union. Eight survived, none of 13 extra pairs stayed together and NDCG fell .00355. Rights-cleared lyrics would need reliable identity joins and an independent test.
- **Could caching or more workers solve this?** Caching the CPU app sped up a matched rerun 7.81×. Its p95 stayed at 132.15 ms. Those are local UI timings. At full search depth, the slowest of four server calls alone exceeded or reached 150 ms in 164 of 450 historical requests even under ideal overlap.
- **Did you at least get the right artists?** Of the 583 different-artist cases in the second sample, 35 displayed a target artist in its correct column. Only one showed both artists together in order. Even perfect recording choice within those artist rows would add at most one exact bridge.
- **Can a new song appear in the middle?** Show [example 3](sprint_demo.md#optional-cold-song-demonstration) only if time permits. “I changed a repeat in bridge five on 832 playlists. I kept the first four, gained variety and lost no observed warm hits. I recovered no cold targets. The change in loudness jump was +0.11 dB against a simpler selector, and the interval includes zero.” Example 1 falls back safely.
- **Can another installation run this?** A clean Python 3.12 environment on this Mac reproduced 17 baseline cases using 14 private runtime files. Keep the source history for the freeze check. Linux compatibility remains open.
- **What exactly is verified on AWS?** Show the saved scoped counts, version, direction-sensitive graph parity and missed warm-search time. The app profile combined live search and a local graph. Joint deployment, an invoice and the lecturer's acceptance remain unverified.

## Authorship and limitations

Rayyan Pasha owns the solo capstone. Disclose AI-assisted implementation, test execution, analysis and preparation of these notes. Verify the evidence and be prepared to explain the code personally. No peer review, oral grade, instructor sign-off or production acceptance is implied.

### Backup question · Would a larger search budget fix the low scores?

On the first additional validation sample, 60 of 141 targets sharing an endpoint artist appeared in the top ten. Only 38 of 1,433 targets by different known artists did. These are descriptive slices. In a separate [training-only comparison](../experiments/results/quality_v1/context.json), extra search raised the count of available pairs from 195 to 209. With the same scorer, both-song retention at 100 fell from 96 to 94. The broader model improved NDCG against a simpler control, but its primary pair comparison was uncertain. I kept the frozen release. A listener could prefer a different bridge, and we have no preference data to establish that.

### Backup question · Which modalities earn their place?

In the [artist audit](../experiments/results/quality_v1/artist_audit.json), 24 of 65 reachable different-artist pairs required complementary channels. Neural retrieval was the sole source of 53 target positions and tags alone supplied 47. Across all routes, 202 targets had a single source. None reached ten. This describes recorded positives. It cannot identify the effect of deleting a route, since both feature scores and competing candidates could change. Lyrics would require rights, reliable identity resolution and a controlled comparison. I preserved the demonstration and left that question open.

### Backup question · Are the scores low?

Yes. The 15.85% figure means 317 correct positions in 2,000 attempts with 100 guesses each. P@10 of .00525 is 105 correct positions among 20,000 offered places. There is one recorded answer per position. The first five alternatives reproduce the pair twice per 1,000 playlists, with a descriptive exact binomial interval of roughly 0.024%–0.721%. The target is specific and incomplete, and cross-artist discovery is genuinely weak. Historical replay alone cannot tell whether a substitute sounds good.
