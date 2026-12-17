# Playlist Bridge · Can two songs meet in the middle?

**Rayyan Pasha · Solo Sprint 6 capstone · December 18, 2026 defense**

Evidence through EXP-125, December 18. [Delivery status](acceptance.md) · [Studio](studio.md) · [Course audit](final_stage_audit.md) · [Original demonstration](sprint_demo.md) · [Model card](model_card_warm_v1.md) · [Instructor checklist](sprint_readiness.md) · [Full tournament](../experiments/results/quality_v1/tournament.csv)

## December 18 update

[Discover and Lab](acceptance.md) use one request for the listener and technical views. The primary UI runs on the prepared Mac. Its two-stage replay verified the public example pair and the local Chrome p95 was 49.1 ms across 24 fresh builds. [Listening](playback.md) is edition-specific. Studio and the comparison edition remain available.

[EXP-123–125](../experiments/results/v2_123/REPORT.md) preserved the check set and all misses. The common union reached 1,451 of 2,644 targets before truncation. Context, rolling sequence and combined music features retained 443, 455 and 461 at 100 respectively. The primary gain of 0.68 percentage points had a paired creator-cluster interval of −0.22 to +1.54. The multimodal arm lost all five baseline exact recoveries. Joint decoding moved visible hits from 45 to 49 of 1,322 with uncertain improvement. Neither met the advancement criteria. No protected release was retested.

## Abstract

A playlist creator chooses a start and a destination. The system offers five ways to fill two ordered positions. This project asks whether combining playlist behavior, directed transitions and descriptive metadata recovers more historical choices, and how much of that gain survives the five-alternative display.

On 2,000 development playlists, an eight-channel boosted challenger recovered 638 of 4,000 positions at rank 100. The frozen reference recovered 472. The difference was **+4.15 percentage points** with a curator-clustered 95% interval of **+3.17 to +5.24**. Only four challenger displays reproduced the historical pair. On the second 1,000 playlists, 36 challenger displays contained even one correctly positioned song, versus 26 for the reference. The paired interval for that difference includes zero. A historical recording captures one possible answer. Whether another sequence sounds good remains an empirical question.

**Recommendation.** Use [Studio](studio.md) to help a creator compare, change and save suggestions locally. Balanced shows the contribution of each ranking signal. Deep search is the development challenger. A new variety control increases the number of different songs offered at a cost to exact pair recovery. Lyrics, playlist walks and a listwise neural model missed their advancement criteria. Keep the release frozen. Preference, cross-artist bridge quality and deployed latency remain open.

**Public access.** The [web editor](https://rayyanpasha89.github.io/playlist-bridge/) uses 72 independently chosen examples and an explicit [style and energy rule](web_edition.md). It requires no private assets. Its functional checks and editor choices supply no research quality scores. All model comparisons below refer to the specified research systems.

## 1. Task, evidence and boundaries

For a four-track window A → B → C → D, reveal A and D only. Retrieve separately for B and C, discard endpoints, exclude self-pairs, then display up to five alternatives with four distinct songs each. Repetition across alternatives is possible. No account profile, explicit dislikes, ratings, audio stream or listening events enter the model. The historical middle songs provide one relevant label per position. Other suggestions have unknown relevance.

This is a two-sided reconstruction problem. Forward prediction from A misses what usually precedes D. Pure co-occurrence loses direction. A compulsory observed path is too restrictive. On the first additional validation sample none of the 707 fully warm answers had all three links in the training graph. The architecture therefore uses direction as evidence and permits unobserved transitions.

| Evidence set | Question and denominator | Limits |
|---|---|---|
| Internal chronological prefix | Train features on 56,752 earlier playlists. In the later training period use 3,963 sources for supervision and 1,322 for paired screens in EXP-88 and its follow-ups | Repeated exploration. EXP-84 instead used all 5,285 for supervision |
| Original development | 450 popular-endpoint windows, 900 targets including 64 unavailable | Matched classroom retrieval and reranking. Optimistic endpoint support |
| Additional development | Two groups of 1,000 different source playlists sampled from one validation period | 239 curator names overlap, neither is independent confirmation |
| Protected later panel | 1,000 previously evaluated queries, only 17 with both head endpoints | Frozen warm-v1 evidence only. No challenger scoring or selection |
| Timing fixtures | Unlabeled requests with explicit scopes | No accuracy labels or listener observations |

The [sampling protocol](quality_protocol.md) excludes 1,650 prior development sources after checking three recovered cohort digests. One eligible contiguous window per source and a seed-42 permutation gave 3,563 sources. The first two blocks supply the additional samples. Leave the other 1,563 unused. The [freeze audit](../experiments/results/release_freeze_v1/REPORT.md) reconstructed and excluded 1,000 earlier pilot sources before the later evaluation. The original per-query exposure digest was unavailable. Historical exposure cannot be completely ruled out.

## 2. Data and leakage controls

Art of the Mix provides order and curator selections. Million Song Dataset joins provide canonical track and artist information, release metadata and acoustic descriptors. Last.fm tags supply retrospective descriptive context. These sources describe the same recordings in part. Static metadata availability at playlist creation is unknown. Behavioral separation is strict, while historical point-in-time availability of all content is unproven.

| Partition | Playlists | First timestamp | Last timestamp |
|---|---:|---|---|
| Training | 70,940 | 1998-01-20 00:00 | 2004-12-13 13:51 |
| Validation | 15,201 | 2004-12-13 14:34 | 2006-08-09 00:25 |
| Test | 15,202 | 2006-08-09 01:30 | 2011-06-17 14:38 |

All 101,343 timestamped playlists have distinct non-null IDs. Both adjacent boundaries are strictly increasing. Source timestamps have no timezone. Of 1,393,651 training positions, 622,152 carry song identities and 613,454 pass the strict metadata join. The 771,499 missing identities break adjacency. Playlist membership may span gaps. Edges and windows cannot. Removing 1,169 repeated windows from 81,330 occurrences leaves 80,161 distinct four-song examples covering 42,901 warm songs.

- **Catalog.** 85,051 songs have training behavior, 84,758 have strict metadata, 84,643 have core acoustic coverage and 67,606 have positive tags. Uncertain joins keep their behavioral identity with explicit masks. The independent strict metadata table has 998,160 identities. Subtract 84,758 matches and add all 85,051 warm identities to obtain 998,453 combined. The 913,402 additional identities have no invented collaborative representation.
- **Training statistics.** Binary membership has 68,312 nonempty playlist rows and 621,027 memberships. Column sums equal popularity. Curator activity is a separate signal. Fit tag vocabulary and IDF on training songs, keeping 65,629 terms with document frequency at least three. Retrospective content is available beyond the training catalog for separate experiments. No future interaction supplies SVD, popularity or graph behavior.
- **Academic lyrics study.** Strict recording identities matched 39,766 of the 85,051 warm songs to the musiXmatch training word counts. The [chronological experiment](encoder_protocol.md) used only 35,102 matches in a 74,520-song prefix. Fit sublinear TF-IDF and 64-dimensional truncated SVD there. Missing matches retain explicit flags. Counts omit order, and the supplied vocabulary is retrospective. Only numerical aggregates are shared. A locally pinned file digest cannot establish authenticity or commercial rights. Neither warm-v1 nor Studio consumes lyrics.
- **Integrity.** Raw replay checked five source hashes, three catalog hashes and four sparse fingerprints. Day 11 reconstructed memberships and checked the nine graph exports against training matrices and static metadata. All retained primary IDs passed. Original exports, model and protected results stay private or sealed as appropriate.

See the [schema](../SCHEMA.md), [data audit](day11_data_report.md), [raw reconstruction evidence](../experiments/results/raw_rebuild_v1_d43f516a/run_metadata.json) and [multimodal contract](multimodal_data_contract.md).

## 3. Design and competing approaches

**Warm-v1.** Concatenate 64-dimensional playlist and tag SVD views. A seed-86 MLP trained for ten epochs with sampled cross-entropy produces two endpoint-conditioned queries and a learned 128-dimensional item projection. Serve unscaled inner products. Curator Adamic–Adar discounts prolific shared curators, while TF-IDF rewards specific tags. Each channel supplies up to 200 results per position. Sum reciprocal ranks with constant 60, retain 100 per slot, order distinct pairs by rank product, and diversify five from the first 100 using an artist-set Jaccard penalty of 0.25. The decoder uses ordinal positions. It makes no claim that the two songs are probabilistically independent.

**Classroom retrieval.** A single versioned document joins song identifiers, text, availability, popularity and projection. This avoids reconciling two song orders. The warm vector payload alone is 85,051 × 128 × 4 = 43,546,112 bytes. The observed primary store was 576,095,037 bytes, excluding replicas and native graph memory. An expanded stream would send about 737 MB of NDJSON and still have only 85,051 learned vectors. Serialized input size cannot establish index capacity. Expansion remains outside the approved scope.

[OpenSearch](../deployment/day11/search.py) 2.19.0 used BM25 with k1 1.2 and b 0.75. Standard tokenization, case and accent folding, independent fields and exact keyword clauses differ from the local sparse BM25 control. A searches artist and title, B adds release, C adds tags and D uses weights 3, 4, 1 and 1.5 plus exact matches. The near and far endpoints contribute in a 2 to 1 ratio. FAISS HNSW uses inner product, M 16, construction breadth 128 and search breadth 1,024. HNSW trades memory and exactness for a bounded candidate search.

All 76,545,900 audited CPU dot products matched frozen scores. For 260 songs, tiny collaborative inputs and zero DF3 tag support left pre-normalization norms below the model's 1e−12 floor. Their median final norm was .053561. Cosine changes the magnitudes, producing 51 changed top-500 orders across 900 slots. No such song was a hidden target. The equality of aggregate hits does not justify changing the scoring rule. [Numerical audit](../experiments/results/day11_stage1_v1/norms.json)

[Neptune](neptune_snapshot.md) exposes ordered transitions, skips, performers, tags and curator selections. Scoped conversion rewrites vertices, edges and both endpoints without altering the original snapshot. Retrieve successors of A and predecessors of D. The authorized private Workbench verified 175,722 vertices, 2,868,316 edges, zero reported loader errors, three bounded path types and six fixtures. All 900 directed weighted lists matched locally. The tournament joined by parity because the graph ran separately. Synthetic, representative and warm search loads reached 4, 21,409 and 85,051 documents. These are saved service measurements.

**Quality challenger.** Add playlist and artist affinity, direct and skip transitions and popularity to neural, curator and tag retrieval. Score the union using 46 features and a histogram gradient booster with 80 iterations, learning rate .08 and at most 15 leaves. A prefix encoder and prefix statistics produce the inputs for supervision on later training windows. Retain naturally retrieved positives and sample an eighth of negatives, yielding 1,227,164 candidates including 3,398 positives. No target insertion. Scores are uncalibrated. This challenger changes retrieval and stays separate from the fixed Day 13 pools.

## 4. What each stage contributed

### Metric definitions

Position Recall@K counts the correct song in its assigned slot among K guesses. Joint retrieval requires both labels in their respective pools for one query. P@10 divides hits by ten times the number of positions, so its maximum is .10 here. NDCG@10 contributes 1/log₂(1 + rank) for a hit and zero otherwise. Raw retrieval uses each slot list. After pair decoding, the first ten distinct songs in each column define the charter ranking. Exact@5 requires both songs in order in a single displayed alternative. The [visibility audit](../experiments/results/quality_v1/visible.html) separately counts a query with at least one correct position anywhere in those five.

With one relevant item per position, Hit@10 equals Recall@10 and MAP@10 equals mean reciprocal rank at ten. For the classroom blend, 41/900 gaps were hits (4.56%), so P@10 was 41/9,000 (0.456%). MAP@10 was .01831. A fourth-place hit earns .25 reciprocal rank and about .431 discounted gain. A later hit is worth less. See [worked definitions](final_stage_audit.md#stage-by-stage-experiment-inventory).

### Stage 1 · candidate generation

Original 450 development queries. The [service report](../experiments/results/sprint6_v1/REPORT.md) gives candidate coverage, tail share and timing scopes. The [67-row table](../experiments/results/quality_v1/tournament.csv) separates retrieval, historical neural comparisons, matched reranking, the wider union and the frozen later result.

| Route | Correct positions at 100 / 900 | Recall | What it established |
|---|---:|---:|---|
| Curator-count Cornac SVD | 10 | 1.11% | Endpoint-weighted factors transferred poorly in this formulation |
| MostPop, including Cornac verification | 63 | 7.00% | Binary training playlist counts provide a strong fallback |
| Offline metadata BM25 | 65 | 7.22% | Lexical matching alone has limited signal |
| OpenSearch BM25 A / B / C / D | 64 / 59 / 62 / 64 | 7.11% / 6.56% / 6.89% / 7.11% | Adding album and tags did not guarantee more hits |
| Tag TF-IDF | 102 | 11.33% | Descriptive similarity complements exact names |
| Directed neighbors | 41 | 4.56% | Underfilled 723 positions. Useful for explanations |
| Exact MLP / service HNSW | 112 / 112 | 12.44% | 99.90% neighbor overlap at 100, a separate metric |
| BM25 A + HNSW / BM25 A + graph / HNSW + graph | 110 / 71 / 107 | 12.22% / 7.89% / 11.89% | Rank fusion changes who gets displaced |
| Three-channel service fusion | 107 | 11.89% | 24 complete candidate pairs among 450 queries |
| Fused masked Transformer / fused MLP | 155 / 158 | 17.22% / 17.56% | The larger encoder lost its standalone advantage in fusion |
| Wider union plus boosting | 190 | 21.11% | Descriptive comparison on a reused sample, with a different candidate process |

Both the MLP and Transformer used endpoints. The [masked comparison](../experiments/results/masked_bridge_full_q450_e10_s86_mps_b512/REPORT.md) reports 164,352 versus 298,752 parameters. The MLP hybrid offered the better measured trade-off. Graph expansion also had a cost. PPR plus tags found 56 complete pairs versus 51 for direct neighbors plus tags in an earlier graph comparison, with a gain interval crossing zero and local p95 of 106.74 versus 28.08 ms. See [the research record](presentation_discoveries.md) for the distinct budgets.

### Stage 2 · changing only the ranker

The Day 13 comparison shares a digest of **90,000 ordered candidates** from Day 12. Only 107 positions could possibly be recovered, so even perfect top-ten selection could reach at most 107/9,000 = .01189 precision. The raw three-way baseline found 31. Pair decoding alone produced 29 distinct-position hits. Use the 31-hit raw baseline for the reported contrasts.

| Ranker | Hits at ten | P@10 | NDCG@10 | Interpretation |
|---|---:|---:|---:|---|
| Raw RRF | 31 | .00344 | .020915 | Original search order before pairs |
| Rank product | 29 | .00322 | .019658 | Basic pairs without a learned ranker |
| Cornac BPR | 13 | .00144 | .00668 | Implicit curator selections provide weak standalone ranking |
| Neural score | 27 | .00300 | .01353 | Within-pool performance differs from retrieval |
| Transferred pair tree | 20 | .00222 | .00898 | Training and serving candidate distributions differ |
| Fixed blend / switching | 41 | .00456 | .02465 | None of the popular-endpoint queries triggered the switch |
| Fitted logistic stack | 40 | .00444 | .02367 | Precision rose by .00100 [.00011, .00200] |
| Blend with artist MMR | 41 | .00456 | .02429 | More variety, small loss of discounted gain |

After per-pool min–max scaling the blend weights are 35% neural, 30% curator, 15% tag, 10% BPR and 10% reciprocal rank. The scorer redistributes missing weights. Only the optional switching policy uses 70% tags and 30% rank if either endpoint occurs in fewer than ten training playlists or collaborative filtering is unavailable. Balanced uses the blend and artist reranking directly. The independently fitted logistic model uses 13 features and just 400 positives among 300,000 prefix-generated entries. Brier score .0011791 versus .0011875 for a constant prediction shows limited improvement. The label is conditional historical recovery. Rescaling does not calibrate listener preference.

The blend gained .00111 [0, .00222] in precision. The NDCG changes were +.00373 [−.00227, +.00994] for the blend and +.00276 [−.00292, +.00892] for logistic. These exploratory intervals use 2,000 paired whole-query resamples with seed 42. None of the original 14 policies recovered an exact pair in five. EXP-116 below evaluated one additional transfer policy. See [all variants including frequency penalties](../experiments/results/sprint6_v1/ranking.csv).

### Stage 3 · diversity, discovery and exposure

Artist intra-list diversity is mean pairwise Jaccard distance over artist sets in the five middle pairs. The blend improved from .464 to .640 with MMR while top-ten artist exposure Gini stayed .9872. Capping repetition improved diversity to .684 but needed 900 relaxed positions among 2,250 alternatives. A log-popularity penalty moved Gini to .9868 and tail share from 2.82% to 3.19%, with NDCG .02394. No exposure randomization exists. The inverse-frequency diagnostic floored 85,018 of 85,051 shares. It cannot estimate causal inverse-propensity effects.

In the second additional sample the challenger optionally reserves only the fifth bridge for a song outside the 10,000 most frequent training songs. Tail-bearing slates increased from 225 to 621 of 1,000. Another 379 had no eligible alternative in the first 100 pairs. Display coverage rose from 2.27% to 2.57% but remained below the frozen 3.07%. Diversity fell .00533 and NDCG changed −.000056 [−.000511, +.000541]. The first four alternatives stayed fixed. This is a discovery control. The data support neither a demographic fairness assessment nor a preference claim.

**Ten distinct songs.** [EXP-119](../experiments/results/quality_v1/final_checks.md#exp-119--can-ten-slots-offer-ten-different-songs) kept the first Deep search pair and changed how the remaining four rows use the same per-column top tens. On the first 1,000 development playlists, unique songs per display rose from 5.124 to ten. At least one position was correct on 55 versus 40 playlists, +1.50 points [+.60, +2.50]. The two original exact pairs were lost and one new one appeared. The prespecified exact-match safeguard failed. Studio offers No repeats only on request.

## 5. Where the answers disappeared

[EXP-84 and EXP-85](../experiments/results/quality_v1/REPORT.md) used a fixed model across the two extra validation samples. Same-period results are grouped here. The reference and challenger retain the same 100 slots per position.

| Sample | Position Recall@100 | Both retained / 1,000 | P@10 | NDCG@10 | Exact five / 1,000 |
|---|---:|---:|---:|---:|---:|
| First, reference → challenger | 11.00% → 15.85% | 41 → 72 | .00295 → .00525 | .01507 → .02522 | 0 → 2 |
| Second, reference → challenger | 12.60% → 16.05% | 47 → 69 | .00320 → .00550 | .01608 → .02657 | 0 → 2 |

**First sample.** In 2,000 hidden positions, 347 were outside the catalog and 1,078 more never entered the union. Of 575 reachable positions, 81 ranked 101–200 and 177 ranked lower. Compared with equal RRF on the same union, boosting rescued 101 positions and displaced 24, raising hits from 240 to 317. Training membership and artist evidence broaden recall, yet generation alone loses more known targets than ranking.

| Pair gate on 1,000 playlists | Remaining | Loss at gate | Maximum exact recovery using survivors |
|---|---:|---:|---:|
| Warm catalog | 707 | 293 | 70.70% |
| Correct per-slot union | 132 | 575 | 13.20% |
| Both positions at 100 | 72 | 60 | 7.20% |
| Valid ordered pair constructed | 72 | 0 | 7.20% |
| Rank-product shortlist of 100 | 13 | 59 | 1.30% |
| MMR display | 2 | 11 | 0.20% |

Raw top five before MMR contained three answers. MMR selects from 100, so raw five is a comparison branch. It lost one and rescued none. Even a perfect final diversity rule could add only eleven queries from that shortlist. A better pair scorer operating on the full pools could add at most 70. Both are oracle bounds. The [stage ledger](../experiments/results/quality_v1/stage_losses.json) shows zero construction loss. Independent ranking remains a limitation at shortlisting.

**Repeated curators.** Across both samples, cluster resampling by 1,131 names gave +4.15 points in Recall@100 [3.17, 5.24], +2.65 in joint retrieval [1.68, 3.70], +.00230 in P@10 [.00152, .00314] and +.01032 in NDCG [.00643, .01433]. Equal weighting by name reduced the recall gain to 3.54 points. No single name explains it. Aliases, shared names, drift, refitting and multiple exploration remain limitations. [EXP-103](../experiments/results/quality_v1/curator_sensitivity.json)

**Cross-artist gap.** On the 1,171 playlists where neither hidden artist appeared at either endpoint, recall improved from 9.78% to 13.62%. Joint recovery went from 31 to 43, exact recovery stayed at zero. On the first sample, 1,028 of 1,433 individual cross-artist targets missed generation. None of 202 retrieved by only one channel reached ten. Artist identity for this analysis uses strict IDs. Within-list diversity instead uses normalized names.

**What a user could see.** On the second sample the challenger had 321 positions at 100, 110 in the distinct top tens, 38 on screen and two exact pairs. The primary visible-query difference was +1.00 point [−0.19, +2.24], with 24 wins, 14 losses and 962 ties. Only three displays contained both songs anywhere. Two were exact and one reversed. Changing the order of just these ten displayed entries could add at most one exact pair. None of the 583 cross-artist displays contained both songs anywhere. The [interactive audit](../experiments/results/quality_v1/visible.html) separates positions from playlists.

**Can a different song by the same artist fix the pair?** [EXP-109](../experiments/results/quality_v1/artist_ceiling.json) examined these 583 displays. Across 1,166 positions the challenger showed ten right recordings and another 27 songs by the right artist in the right column. The remaining 1,129 lacked the target artist. At least one correct artist appeared on 35 versus 23 playlists, a change of +2.06 points [0.17, 4.10] with paired curator resampling. Both artists appeared in their assigned columns on just two playlists and in the same ordered pair on one. Perfect recording selection within the existing artist rows could recover at most that one answer. Artist matches earn no credit in historical song accuracy.

**Shared endpoint history.** [EXP-118](../experiments/results/quality_v1/endpoint_support.json) splits the two archived samples by whether the two input songs ever belonged to the same training playlist. Deep search recovered 158/440 positions with shared history versus 480/3,560 without. The creator-clustered difference was +22.43 percentage points [+16.35, +28.17]. Only 11% of queries belonged to the shared group, which had higher popularity and more same-artist endpoints. Showing the count communicates the evidence available before inference. It gives no calibrated prediction. Keep the full denominator.

## 6. What was rejected and why

These comparisons answer different questions. The [experiment registry](../experiments/registry.csv), [chronology](research_timeline.md) and [research results](../experiments/results/quality_v1/REPORT.md) retain configurations and negative results.

| Hypothesis | Measured outcome | Decision |
|---|---|---|
| The destination adds information | Matched decoy destinations reduced neural hybrid Recall@100 from 17.56% to 10.56% on 450 queries | Keep both endpoints. This checks dependence on D |
| Complete acoustic fields solve sparsity | Acoustic-only retrieval found 14/900 at 500 | Preserve coverage masks, exclude from the release |
| Recency weighting tracks drift | On 1,000 internal queries, graph decay gave 6.75% versus 7.05% static | Retain static training statistics |
| A larger catalog solves cold targets | At 500, expanded AA plus tags recovered four unseen targets but lost 34 warm ones. A 5% cold quota recovered one unseen with 274 total hits versus 276 warm-only | Retain the warm catalog and evaluate cold inputs separately |
| More complex pair scoring improves order | Across seeds 86–88, the natural pair tree lost .00956 mean NDCG relative to independent order | Keep rank product. Seeds shared the same development queries |
| EXP-88, 89 · Add artist search and partner support | Extra retrieval made 14 more pairs reachable. None survived together. The partner bonus gained three complete pairs and displaced three | No net joint improvement |
| EXP-93, 94 · Learn directional compatibility | Directional ensemble lost three cross-artist hits over 1,968 after varying negative samples | No seed selection or deployment |
| EXP-96 · Assign distinct tracks to maximize visible variety | Minimum displacement raised visible positions from 42 to 59. Adding music compatibility lost both exact pairs | Treat the control as a future listener hypothesis |
| EXP-98 · Score all 100 × 100 combinations, mask self-pairs and constrain the marginal scores | One shortlist gain and two losses. Three exact displays in both routes | Improved ILD failed to establish accuracy benefit |
| EXP-101 · Predict artists conditionally with EASE | Same-union cross-artist hits fell from 294 to 288 of 1,968. Only four of 72 extra targets survived expansion | Candidate agreement is informative but correlated with support |
| EXP-105 · Use unresolved artist text without identity imputation | 605,728 usable descriptions. The same-candidate ablation gained 16 cross-artist positions with text. Against the archived control the gain was nine positions, +0.46 points [−0.36, +1.33], NDCG fell .00355 and none of 13 newly reachable pairs survived | Reject under the primary comparison. Evaluate recording-level word counts separately |
| EXP-114–115 · Add lyrics and two rounds of song–playlist walks | Restricted tree 437/2,644 hits at 100, plus lyrics 436, plus walks 450, both 455. Combined gain +.681 points [−.001, +1.437]. Joint hits rose from 88 to 97/1,322 but top-ten hits fell from 111 to 103 | Missed the one-point minimum, positive lower bound and NDCG safeguards |
| EXP-116 · Apply the eight-source tree to the classroom pools | Rescore 78,727/90,000 supported entries, preserve the positions of the rest. Tied the blend at 41 hits. NDCG change −.00127 [−.00665, +.00410]. After MMR, one exact match but 16 versus 18/450 visible successes | No reliable gain on fixed candidates |
| EXP-117 · Compare each positive with all rivals for the same gap | Three-seed mean logits versus the stronger restricted context tree, 466 versus 459/2,644 hits at 100. NDCG changed from .02518 to .02487, difference −.00031 [−.00436, +.00359] | No seed selection. The primary gain threshold was +.002 with lower bound above zero |

[New model results and protocols](../experiments/results/quality_v1/final_checks.md) document the distinct controls. EXP-114–115 and EXP-117 used 1,322 internal checks, including 382 unavailable targets. EXP-117 used a masked softmax over all natural candidates in 2,592 training gaps with positives. The network had 90 features, 64 and 32 hidden units and eight epochs per seed. It omitted lyrics. Architecture, loss and features changed together. None of these training checks changes the later evaluation.

**Cold inputs differ from cold targets.** The separate metadata prototype can take a new opening song, destination or both. It combines artist and title TF-IDF, supported training-vocabulary tags and any known endpoint context, with popularity for missing support. Recommendations still come from the warm catalog. In [EXP-102](../experiments/results/quality_v1/cold_endpoint.json), 252 chronological training cases produced five valid alternatives each. Metadata raised top-ten hits from three to eleven. At K100, 23 → 27 of 504 is +0.79 points [−0.79, +2.38]. Joint recovery fell from one to zero. Retain the function as a clearly labeled fallback. Its test used prefix-defined unseen identities. Typed names can be ambiguous.

**A genuine cold output.** [EXP-110](../experiments/results/quality_v1/REPORT.md) tested a separate way to expose an artist outside the three retained songs. On the 1,000 existing second-sample outputs, replace only a repeated song in its original column of bridge five. Keep rows one through four. Score metadata-only recordings with positive tag support to both adjacent songs. Use the training vocabulary and IDF, strict IDs and no invented interactions. The balanced choice introduced a cold song on 832 slates. It kept 38 visible warm matches and two exact answers, increased artist ILD from .7054 to .7718 and found **zero of 335** cold targets. Six lacked any strict identity in the expanded catalog.

The two-sided harmonic mean and one-sided tag selection used the same eligible set. They exposed 614 and 692 distinct cold songs respectively. On 817 complete triplets, the larger of the two adjacent loudness jumps averaged 4.80 dB for the warm original, 5.38 for one-sided and 5.48 for two-sided retrieval. The paired difference between the new methods was +0.108 dB [−0.167, +0.370] with 592 curator clusters. The target was at least a 1 dB reduction with upper bound below zero. Reject the acoustic hypothesis. Offline tags and track-average descriptors cannot establish perceived smoothness. The [local example](sprint_demo.md#optional-cold-song-demonstration) shows discovery and abstention. Both selectors together added 13.17 ms p95 in the local selection trial after 13.10 s setup. These are separate measurements from the primary app.

## 7. Runtime, operations and robustness

[Service evidence](../experiments/results/sprint6_v1/REPORT.md) separates measured requests, component timings and arithmetic on historical traces. No component percentiles were summed to claim an end-to-end result.

| Scope | Measured result | Interpretation |
|---|---|---|
| OpenSearch smoke | Zero of 55 warm-index client requests under 20 ms | Classroom target missed. Service availability can change |
| Private graph | 900 verified comparisons, first traversal 33.82 ms and remaining p95 44.43 ms | Directed readback, separate from app |
| Mac Sprint backend, 200 warm per route | 37.07 ms p95 local versus 531.06 ms live search with local graph. Live retrieval 506.47 ms p95 | Different channels. Live path missed 150 ms. No joint deployment measurement |
| Six endpoint pairs, live search | Reused serial median 662.94 ms versus parallel 473.37. Six forced immediate cache hits p95 27.90 ms | Short diagnostic. Unknown natural hit rate |
| Compact CPU Sprint scorer | 32.99 → 16.82 ms p95. All 128 slates and explanations equal | Keep candidate-only sparse computation. Batch scoring changed 110/256 orders |
| Streamlit reference, 20 matched CPU pairs | AppTest p95 963.19 → 132.15 ms with cached resource. Median ratio 7.81× [7.62, 7.94]. Warm backend p95 47.91 ms | Both 20× and 25 ms lab targets missed. Browser and remote calls excluded |
| [Day 14 browser](../experiments/results/day14_v1/REPORT.md), 30 follow-ups per preset | 61.3 ms p95 for known songs and 48.8 ms for tag inputs | One frame callback after the result marker |
| [Studio browser](../experiments/results/studio_v1/REPORT.md), 300 builds, six routes | All 300 produced five choices without automatic fallback. Highest fresh-route p95 64.7 ms. First navigation after boot 80.7 ms | Two frame callbacks. Immediate song repeats reported separately. One local browser with serial requests |
| [Studio Balanced stages](../experiments/results/studio_v1/REPORT.md#exp-121--where-does-the-time-go), 30 other uncached builds | Retrieval 28.900, features 1.439, ranking .674, display 1.504, timed handler 33.635 and browser 66.0 ms p95 | Browser clears 300 ms. Retrieval exceeded Day 12's 20 ms figure. Compute residuals within each request |
| [EXP-122 · current Balanced](../experiments/results/studio_v1/selection.md) | Exact answers, ranks and contributions on 200/200 paired CPU requests. Retrieval p95 **17.47 → 3.58 ms**. Separately, 20/20 fresh builds, in-app retrieval p95 **6.32 ms** and browser p95 **49.3 ms**. | Meets the local 20 ms and 300 ms comparisons. Neither a quality gain nor a joint AWS measurement. |

**Local comparison edition.** On the prepared Mac, [port 8507](http://127.0.0.1:8507/) adds a [checked replay](../deployment/studio/workshop.py) to Balanced. For the preset, the two tracks in the first pair start third and tenth in separate lists. Both score first in their own gap and the pair stays first after diversification. These are illustrative ranks on a new request without labels. The replay verifies all five pair identities and scores against the served answers before exposing the intermediate ranks. Pair positions and individual song ranks answer different questions.

**Creator control.** [Compare & remix](studio.md#local-comparison) holds the endpoints fixed, loads the two rankers sequentially and lets a creator replace one pick. A new combination loses the original score. Ten distinct picks remain optional. The user can export a text list or keep it in that browser. The extra replay and interaction have no latency benchmark. The 49.3 ms result belongs to port 8506.

**Online feature check.** The [local parity test](../tests/test_studio.py) compared all five additive contributions and policy scores on 800 candidate entries from four unlabeled requests. Candidate-only computation and full-catalog lookup agreed exactly, including for inputs without tags. This checks the Day 13 serving shortcut. It says nothing about two different retrieval policies producing identical candidate lists.

The small [transport profile](../experiments/results/sprint6_v1/transport.json) reports reused parallel medians of 444.18 ms search and encoding, 22.35 ms features, .54 ms ranking and 1.33 ms policy and explanations. Median lexical and ANN HTTP times were 199.69 and 213.35 ms. Service processing was 161 and 171 ms, while request encoding and response decoding were much smaller. Client residuals include TLS, buffers, scheduling and transport. Pure wire time is unidentified.

At full depth, taking the maximum of four recorded server durations per query gives 264.65 ms p95 [247.20, 292.39] under hypothetical perfect overlap. Even that optimistic arithmetic breaches 150 ms on 164/450 queries. The [simulation](../experiments/results/sprint6_v1/scheduling.json) uses a different workload from the application profile. Cutting saved prefixes to 200 preserved the hit count but only one of 900 ordered pools. Keep the current two-client limit and depth until an approved paired host study can evaluate cost, quality and latency together.

**Failure handling.** Verify digests and catalog order before inference. Missing neural weights disable the Sprint route and allow the classical reference in full local mode. A failed service request clears the previous result and labels the popularity fallback. The optional CPU package matched all 129 challenger requests without raw archives or MPS. The 14 baseline assets occupy 183,705,971 bytes, or 189,416,352 with the private challenger extension. A [clean installation](../experiments/results/sprint6_v1/clean_host.json) with 55 pinned packages matched the original interpreter on 17 baseline cases using only the 14 private files. The new environment occupied 1.41 GB on this Mac. The optional challenger was excluded from this installation. A separate Linux host, simultaneous users, service monitoring and real rollback remain unverified. [Operations and shutdown responsibilities](deployment_window_runbook.md)

## 8. Frozen acceptance ledger

Read only the [published warm-v1 evidence](model_card_warm_v1.md) for later-period claims. K100 recovered 199/2,000 positions (9.95%), both targets on 33/1,000 playlists, NDCG@10 .013184 and exact five 0/1,000. Warm eligibility was 1,487/2,000. The diagnostic K500 achieved 20.45% recall and still zero exact five. These are different candidate budgets. The earlier absolute aspirations remain unmet.

| Signed criterion | Later result | Status |
|---|---:|---|
| Recall gain vs opener at least .05 | +.069 | Met |
| Top-ten coverage at least .05 | .07218 | Met |
| ILD gain at least .05 | +.17138 | Met |
| NDCG loss from MMR at most .01 | .000174 | Met |
| NDCG gain vs opener at least .01 | +.007875 | Missed |
| Gini reduction at least .02 | 0 | Missed |
| Deployed p95 below 150 ms | No approved joint-host run | Unmeasured |

Four of six measured relative criteria were met. Relative to the stronger curator-plus-tag baseline, the neural K100 recall gain was .85 points [.15, 1.60]. Neither the development challenger nor a different budget can replace this record.

## 9. Listener evidence, privacy and next decision

The [blinded protocol](listener_study.md) is ready for supervised rehearsal with **zero participant responses**. Twenty anonymous packs contain ten randomized comparisons each, comparing the challenger against frozen, opener or historical bridges. The design conditions on disagreement and warm support. The challenger appears on side A in 46 of 80 frozen comparisons. Report sides separately. The primary descriptive outcome is participant-weighted net preference among those hearing both alternatives. Score coherence, smoothness, novelty, discovery and willingness to save separately. Permit skipping, distinguish ties from abstention, separate metadata judgments, and use only authorized previews. With fewer than ten contributing people the planned analysis stays descriptive.

No recruitment or collection without consent, retention and institutional clearance where applicable. The private response store stays separate from operational events. The earlier reference app stores an opaque impression ID, policy, timing, warmth, size and optional reaction. Session reset clears this tab's inputs and outputs. It leaves saved events intact. No CTR, demographic fairness, real-world savings or engagement claims follow.

Studio saves a mix in the current browser profile and exports a text list. People sharing the profile can read it. Its optional activity log lasts only in the current tab. An edit removes the original model explanation. No durable customer ID, experiment assignment or adoption measure follows.

The [business case](studio_value.md) proposes a controlled comparison with a manual editor. Count confirmed saves within 30 minutes of a creator’s first eligible session, keeping failures, edits and abandonment in the denominator. At an assumed ₹5 per incremental saving session and ₹1,000 per month, break-even is 200 additional saves per 10,000 sessions. The two-point improvement, value and cost are illustrative. Time to completion, fallback rate and artist exposure are guardrails.

A future release requires a new independent period, preregistered inclusion and deduplication rules, one primary metric and a minimum useful effect, sample size and stopping plan, frozen models and an uncertainty analysis that respects curator dependence. No independent new period has been established.

## 10. Reproduction, authorship and references

The [dashboard](../experiments/results/quality_v1/defense.html) and [display check](../experiments/results/quality_v1/visible.html) open offline. From a complete checkout, Python 3.12 with `-S -m deployment.sprint.defense` verifies the aggregate tournament without third-party packages. Use the [rehearsal commands](sprint_demo.md#read-only-rehearsal) for the original private environment. Full model and data reproduction requires authorized assets. Use the [current validation record](sprint_readiness.md#current-local-verification) for the actual suite and known diagnostics. Preserve existing receipts. Do not repeat ingestion, training or protected evaluation for a demonstration.

Rayyan Pasha is the solo capstone author. AI assistance included code development, automated test execution, exploratory analysis, evidence reconciliation and drafting these notes. The author is responsible for explaining the assumptions, checking methodology and results, and making release decisions. No peer review, grading result or faculty approval of these conclusions is implied.

### Selected research foundations

- Bertin-Mahieux et al. (2011), [The Million Song Dataset](http://millionsongdataset.com/), and the associated [Art of the Mix](https://brianmcfee.net/data/aotm2011.html) and [Last.fm](http://millionsongdataset.com/lastfm/) data descriptions.
- The [musiXmatch dataset](http://millionsongdataset.com/musixmatch/), training word counts used only for the internal academic experiment.
- Adamic and Adar (2003), [Friends and neighbors on the Web](https://doi.org/10.1016/S0378-8733(03)00009-1), for weighted common neighbors.
- Robertson and Zaragoza (2009), [The Probabilistic Relevance Framework](https://doi.org/10.1561/1500000019), for BM25.
- Cormack, Clarke and Buettcher (2009), [Reciprocal Rank Fusion](https://doi.org/10.1145/1571941.1572114), for combining ranked results.
- Rendle et al. (2009), [BPR](https://arxiv.org/abs/1205.2618), for implicit-feedback pairwise ranking.
- Malkov and Yashunin, [Hierarchical Navigable Small World Graphs](https://arxiv.org/abs/1603.09320), for approximate nearest-neighbor search.
- Carbonell and Goldstein (1998), [MMR](https://doi.org/10.1145/290941.291025), for relevance and redundancy trade-offs.
- Steck (2019), [Embarrassingly Shallow Autoencoders for Sparse Data](https://arxiv.org/abs/1905.03375), for the conditional association experiment.

These papers motivate components. All numerical performance claims above refer to this project's own [recorded experiments](../experiments/registry.csv).

## Addendum · What the classroom ranker put on screen

[EXP-111 and EXP-112](../experiments/results/sprint6_v1/REPORT.md) isolate two differences. First, the first ten distinct songs per position can span more than five pairs. The compact CPU route received the identical 90,000 classroom entries and reproduced the recorded aggregate metrics. The raw lists had 31 top-ten hits. Basic pair ordering yielded 29, the blend 41 and the blend with artist MMR 41. Across the five visible rows, 17 playlists had a correct position after basic pairing, 19 with the blend, and 18 after adding MMR. From basic pairing to blend with MMR that is 17 to 18 of 450 playlists, a gain of 0.22 percentage points [−1.60, +2.00]. A playlist counts once if either target is correctly placed.

Of 450 playlists, both answers existed in the warm catalog for 390. Both appeared in the combined source lists for just 83, survived the top-100 cutoff for 24 and made the first 100 ordered pairs for five. None appeared as a complete pair in the five displayed rows. The largest recoverable loss came before ranking.

Second, all 38 displaced HNSW hits were unsupported by the other two lists. On 654 positions with two hidden artists outside the endpoint artists, adding text to HNSW retained 45 hits versus 64 with the graph. The difference of −2.91 points [−4.43, −1.50] is conditional on this reused panel. Neither adding text nor adding the graph alone improved joint recovery here. These data motivate studying preservation of vector-only discoveries on training data. The answer-defined subgroup cannot direct live requests. Keep the existing policy. [Classroom outcomes](../experiments/results/sprint6_v1/walkthrough.html)
