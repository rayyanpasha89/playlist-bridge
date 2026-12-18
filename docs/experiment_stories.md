# Fifteen experiments worth explaining

Use one story when asked what surprised you. Name the question, give the result, then explain your decision. Compare methods only within a story. The [discovery log](presentation_discoveries.md) and [registry](../experiments/registry.csv) include earlier plans and engineering checks as well as measured experiments.

## 01 / What information mattered?

### 01 / Does the destination help?

**Test** Keep the opener and hidden answers fixed. Replace the ending with a song from the same popularity band and with the same tag availability.

**Result** Across 450 development playlists the neural hybrid recovered 158 of 900 positions with the true ending and 95 with the substitute. The advantage was 7.00 percentage points, with a 95% interval of 5.00 to 9.33.

**Decision** Use both ends. This measures information in the ending. It cannot tell us which playlist sounds best.

**Evidence** [F24 / Matched destination](../experiments/results/charter_eval_v1_mps/destination_contrasts.csv)

### 02 / Would a much larger catalogue solve missing songs?

**Test** Expand from 85,051 songs with training history to 998,453 including metadata-only entries. Use creator similarity and tags. Compare at 500 candidates per gap.

**Result** Eligible answers rose from 836 to 899 of 900. Expanded search found four previously unseen answers but displaced 34 warm hits, falling from 276 to 246. Reserving 5% of places for cold songs brought the total back to 274.

**Decision** Keep the warm catalogue. Adding records created competition for limited places. The 500-song diagnostic cannot be quoted as Recall@100.

**Evidence** [F20–F22 / Cold allocation](../experiments/results/cold_quota_v1/REPORT.md)

### 03 / Should recent playlists count more?

**Test** Give newer history more weight in a training-only comparison on 1,000 chronological questions.

**Result** Recall@100 fell from 7.05% to 6.75% across 2,000 positions. The difference was −0.30 points, with a 95% interval of −0.75 to +0.15. A separate one-year cutoff reduced supported tracks from 74,520 to 44,740.

**Decision** Keep the static counts. Newer evidence can be relevant, but rare transitions disappear when history gets too short.

**Evidence** [EXP-62 / Time weighting](../experiments/results/temporal_drift_v1/REPORT.md)

## 02 / What happened during search?

### 04 / Did the larger network win?

**Test** Train a small multilayer perceptron and a masked Transformer. Compare them alone and then combine each with the same creator and tag signals at 100.

**Result** On the same 900 development gaps the Transformer beat the smaller model 116 to 112 alone. After fusion it lost 155 to 158. The models had 298,752 and 164,352 parameters respectively.

**Decision** Keep the smaller network. We need the best combination. Three hits on this sample do not establish a universal winner.

**Evidence** [F19 / Matched networks](../experiments/results/masked_bridge_full_q450_e10_s86_mps_b512/metrics.csv)

### 05 / Why did adding searches lose five hits?

**Test** Mix text, approximate vector search and directed links using reciprocal ranks. Keep the top 100 for each gap, just as in the vector-only comparison.

**Result** Vector search found 112 of 900 answers. Three-way fusion added 33 and displaced 38, leaving 107. All 38 losses had support only from the vector list. Just 24 of 450 playlists kept both answers.

**Decision** Check what each new list pushes out. Retrieving more evidence can hurt when many songs compete for the same 100 places.

**Evidence** [EXP-112 / Displacement](../experiments/results/sprint6_v1/displacement.json)

### 06 / Was approximate search the problem?

**Test** Compare the OpenSearch HNSW index with an exhaustive vector search. Separately count historical hits and agreement between lists.

**Result** Neighbour overlap reached 99.90% at 100. Both methods recovered 112 of 900 historical positions. Direct graph search alone found 41 and left 723 of 900 lists shorter than 100.

**Decision** Preserve links as evidence. An index can faithfully find the model’s nearest songs while the historical answer remains far away.

**Evidence** [EXP-79–80 / Search controls](../experiments/results/sprint6_v1/REPORT.md)

## 03 / What survived ranking and pairing?

### 07 / Did the second stage improve what people saw?

**Test** Fix all 90,000 classroom entries. Compare original search order, simple pairing, a logistic model and the five-signal blend.

**Result** The four methods found 31, 29, 40 and 41 answers in the first ten per gap out of 900. The blend’s NDCG gain over raw order was 0.00373, with a 95% interval of −0.00227 to +0.00994. Five-row success went from 17 with simple pairing to 18 with the diversified blend in 450 cases.

**Decision** Explain why a song moved. Ten more early hits translated to just one extra successful display in this comparison.

**Evidence** [EXP-81–82 and 111 / Ranking and display](../experiments/results/sprint6_v1/REPORT.md)

### 08 / Where did the correct pairs disappear?

**Test** Follow complete answers through Wider search on the first additional development sample. Count playlists at each step.

**Result** Of 1,000 playlists, 707 had both targets in the catalogue. Both entered the candidate lists in 132 cases, survived the top 100 in 72 and formed valid pairs in all 72. Only 13 made the pair shortlist and two reached the screen.

**Decision** Pair construction lost none of the 72. Sorting pairs lost 59 before diversity could help. The next experiment should improve pair scoring.

**Evidence** [EXP-86 / Pair losses](../experiments/results/quality_v1/stage_losses.json)

### 09 / Did variety make exposure fairer?

**Test** Change only the penalty for repeated artists among the blend’s top 100 pairs. Choose five, then compare the resulting artist sets.

**Result** In 450 classroom playlists, average artist distance rose from 0.464 to 0.640. Correct displays fell from 19 to 18. Exact pairs stayed at zero. Overall top-ten artist exposure Gini stayed at 0.9872.

**Decision** Describe the change as more variety on a single screen. We have no evidence of fairer exposure across the catalogue.

**Evidence** [EXP-82 and 111 / Display policy](../experiments/results/sprint6_v1/classroom_display.json)

## 04 / Did richer features earn their place?

### 10 / Were lyrics and playlist walks useful?

**Test** Add academic lyric word counts and links found by moving from a song to its playlists and back to other songs. Keep 382 unavailable answers in the 2,644-position training check.

**Result** The control found 437 answers at 100. Lyrics alone found 436, walks 450 and both 455. With both, top-ten hits fell from 111 to 103. Only 35,102 of 74,520 songs had lyric vectors.

**Decision** Leave both experimental. The gain deep in the list came with fewer early hits. Word counts discard word order and meaning can be ambiguous.

**Evidence** [EXP-114–115 / Encoders](../experiments/results/quality_v1/final_checks.md)

### 11 / Would training on whole lists improve the first few ranks?

**Test** Train a neural ranker to compare each song with all competitors in its gap. Average three fixed runs. Compare with the context tree on the same training check.

**Result** Top-100 hits rose from 459 to 466 out of 2,644. Top-ten hits fell from 137 to 134. NDCG@10 fell from 0.02518 to 0.02487. The change interval ran from −0.00436 to +0.00359.

**Decision** Keep the control. The planned improvement was 0.002 with a positive lower bound. Choosing the best run afterwards would bias the comparison.

**Evidence** [EXP-117 / Listwise learning](../experiments/results/quality_v1/final_checks.md)

### 12 / Why did V2 stay experimental?

**Test** Use identical candidates for context, sequence and multimodal models. Add stored acoustic descriptors and lyric features. Check 1,322 training playlists.

**Result** Hits at 100 rose from 443 to 455 to 461 of 2,644. Both answers survived for 88, 90 and 91 playlists. Exact pairs fell from five to two to zero. The combined gain was +0.68 points, with a 95% interval of −0.22 to +1.54.

**Decision** Keep V2 experimental. A separate joint decoder raised visible successes from 45 to 49 but kept zero exact pairs. A release needs a new protocol and independent data.

**Evidence** [EXP-123–125 / Matched V2 comparison](../experiments/results/v2_123/REPORT.md)

## 05 / What changed the product?

### 13 / Why are some song combinations easier?

**Test** Group 2,000 development requests by whether the endpoints ever shared a training playlist. Inspect the same Wider search predictions in each group.

**Result** With shared history, recovery was 158 of 440 positions, or 35.91%. Otherwise it was 480 of 3,560, or 13.48%. Only 220 of 2,000 requests had shared history. Those endpoints were also more popular.

**Decision** Show the shared history as context. Keep difficult cases in the main score. This association cannot establish that shared history caused the difference.

**Evidence** [EXP-118 / Endpoint history](../experiments/results/quality_v1/final_checks.md)

### 14 / Would ten distinct songs be better?

**Test** Keep the first pair. Rebuild the remaining four from unused songs in each top ten. Compare No repeats against Wider search on 1,000 development requests.

**Result** At least one correct on-screen position appeared in 55 playlists instead of 40. The gain was 1.50 points, with a 95% interval of 0.60 to 2.50. Both previous exact pairs vanished and one different pair appeared.

**Decision** Offer No repeats as an option for creators. Variety helped one measure while exact pairs fell from two to one.

**Evidence** [EXP-119 / No repeats](../experiments/results/quality_v1/final_checks.md)

### 15 / Could we make it faster without changing the songs?

**Test** Score every track, keep the best 1,000 neural candidates per gap and sort only those. Merge only the returned songs. Alternate the original and revised code on 200 uncached requests.

**Result** Local retrieval p95 fell from 17.47 to 3.58 ms. All 200 requests matched on ordered lists, displayed pairs, ranks, scores and explanations. This measured just retrieval on one loaded Mac.

**Decision** Use the faster selection in Balanced. Identical answers show that the speed change preserved the choices. They say nothing about whether people prefer those choices.

**Evidence** [EXP-122 / Local retrieval](../experiments/results/studio_v1/selection.md)
