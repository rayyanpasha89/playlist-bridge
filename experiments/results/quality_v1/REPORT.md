# Playlist Bridge · can the right songs reach the ranker?

Rayyan Pasha · December 16, 2026 · local exploratory validation · EXP-84 and EXP-85

**Decision.** Keep the frozen release. Show the new model as an optional experiment. It improved retrieval and top-ten ranking on two disjoint validation samples. On each, only **two of 1,000** playlists had the exact historical middle pair in the first five alternatives. Listener preference, later-period transfer and cloud performance remain unknown.

[Interactive comparison](comparison.html) · [Original protocol](../../../docs/quality_protocol.md) · [Display protocol](../../../docs/exposure_protocol.md) · [Full metrics](scores.csv) · [First experiment](evidence.json) · [Second experiment](exposure.json) · [Error audit](diagnostics.json)

**Defense materials.** The [offline dashboard](defense.html) and [67 recorded comparisons](tournament.csv) group results by cohort, stage, coverage denominator and timing boundary. Reproduce with `python3.12 -m deployment.sprint.defense` from the checkout root. The [classroom report](../sprint6_v1/REPORT.md) and [frozen model card](../../../docs/model_card_warm_v1.md) define the earlier workloads. Only the frozen row from the later panel is included. The separate [listener study](../../../docs/listener_study.md) is prepared, with zero participants.

## EXP-84 · recover more targets at the same final budget

The [Day 13 exercise](../sprint6_v1/REPORT.md) could only reorder the 107 of 900 target positions available to its three-service fusion. The hypothesis was that retaining playlist and artist associations and learning a pointwise score over a larger union could improve the final K100 ceiling. This changes retrieval and leaves the original matched-pool comparison intact.

| Validation sample and method | Hits@100 / 2,000 | Both slots@100 / 1,000 | Hits@10 / 2,000 | P@10 | NDCG@10 | Artist ILD@5 | Local p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| First · frozen warm-v1 | 220 | 41 | 59 | .00295 | .01507 | .631 | 45.73 |
| First · eight-channel RRF | 240 | 52 | 69 | .00345 | .01734 | .631 | 10.60 |
| First · boosted | 317 | 72 | 105 | .00525 | .02522 | .692 | 13.94 |
| Second · frozen warm-v1 | 252 | 47 | 64 | .00320 | .01608 | .638 | 44.39 |
| Second · same boosted model | 321 | 69 | 110 | .00550 | .02657 | .705 | 13.40 |
| Second · boosted + fifth-pair rule | 321 | 69 | 110 | .00550 | .02652 | .700 | 13.41 |

All use two distinct known endpoints, 100 candidates per slot, rank product, .25 artist MMR, then up to ten distinct items per slot from the pair order. One observed target per slot makes P@10 equal to hits divided by 20,000 and caps it at .1. Two songs recovered separately need not appear as an ordered pair. Local times cover retrieval through decoding, excluding model load, UI, network and metric computation. The challenger uses sparse row products, partial selection and deterministic tie handling. Its MPS/CPU timing advantage also reflects different implementations. The RRF time includes feature generation shared with the challenger. The second intervention time adds its measured incremental compute.

| Paired change | Recall@100, percentage points | P@10 | NDCG@10 |
|---|---:|---:|---:|
| First · boosted minus frozen | +4.85 [3.40, 6.20] | +.00230 [.00140, .00320] | +.01015 [.00533, .01527] |
| First · boosted minus same-union RRF | +3.85 [2.75, 5.00] | +.00180 [.00095, .00265] | +.00788 [.00363, .01238] |
| Second · boosted minus frozen | +3.45 [2.15, 4.70] | +.00230 [.00135, .00325] | +.01049 [.00526, .01563] |

The primary EXP-84 contrast is the first row's recall difference. Its query counts were 113 wins, 30 losses and 857 ties. Intervals use 2,000 whole-query paired bootstrap draws, seed 42. They do not cover model refits, repeated curator dependence, temporal drift or multiple comparisons. Secondary effects are exploratory.

### Validation boundaries

Protocol commits eb8fd5d and 9f00e54 precede their respective runs. Both samples are from December 13, 2004 at 14:34 through just before August 9, 2006 at 01:30. Replayed all three previous cohort hashes, excluded 1,650 source playlists and removed raw training and earlier validation duplicates before sampling. Each eligible source contributes one contiguous window. The seed-42 permutation of 3,563 eligible sources supplies positions 1–1,000 then 1,001–2,000. No undocumented historical exposure can be ruled out. These are same-period validation samples. Neither replaces the [protected evaluation](../../../docs/model_card_warm_v1.md).

All 347 and 335 unknown target positions stayed in their denominators. The first boosted conditional recall was 317/1,653 or 19.18%. With both endpoints in the top 2,500, boosted recovered 32/140 versus 27/140, a difference interval spanning zero. On broader endpoints the result was 285/1,860 versus 193/1,860. Separately on the original 450, boosted recovered 190/900, 56 at ten and NDCG .03054 versus the [archived reference](../charter_eval_v1_mps/metrics.csv) at 158, 45 and .02485. That comparison is descriptive. The archived reference was never rerun on the original sample.

### Fit and evidence

- Existing prefix86 encoder and 56,752 playlists before February 5, 2004 at 23:28. Constructed binary playlist membership, curator Adamic–Adar, DF3 tags, strict artist playlist membership, popularity and directed transitions on that prefix. Unmatched IDs never create sequence edges. Playlist co-membership can span segments. Static tags, artist and year are retrospective.
- Supervision came from 5,285 eligible later **training** sources before validation began. Of 10,570 positions, 9,429 were known and 3,398 naturally retrievable. No positive injection. Retained every retrieved positive and sampled candidate negatives independently at .125, seeded by 42 and 250-query block offset. Used 1,227,164 of 9,793,355 candidate observations, equal fit weights. Ranking logits are uncalibrated. No interaction subsampling.
- Up to 200 per source per slot, endpoints excluded. Neural inner product, curator, tags, playlist, artist, direct, skip and popularity. Near endpoint weight two and far weight one in blended channels. Membership and artist scores divide by the square root of candidate playlist count plus three. Direct evidence follows the adjacent slot, skip evidence the opposite endpoint. Score all unique candidates with the fixed 46-feature histogram gradient booster or RRF with constant 60. See [features](../../../deployment/quality/candidates.py) and [fit](../../../deployment/quality/fit.py). Eighty iterations, rate .08, 15 leaves, minimum 100 rows per leaf, L2 of two, seed 42, no early stopping. Preparation 46.11 s, total 51.60 s. No search over settings.
- First sample averaged 939.38 distinct candidates per slot. The union found 575/2,000. Of 1,683 final misses, 347 were unknown, 1,078 were known but outside the union and 258 fell below K100. Artist affinity supplied 59 exclusive hits, neural 55 and tags 52. Exclusive counts measure list overlap, never causal feature importance.
- The [post hoc audit](../../../deployment/quality/diagnose.py) reconstructed every first-sample top-ten hit and discounted gain from stored lists. Boosted gained 59 positions, lost 13 and shared 46 with the reference. Tail targets improved from 7 to 28 of 660 despite lower tail exposure. Strict same-endpoint artist targets improved from 36 to 60 of 141. Different artists improved from 20 to 38 of 1,433. The remaining 426 positions had unresolved identity for this grouping. Cross-artist recovery is still weak.

## EXP-85 · give the fifth alternative a discovery role

The first sample's distinct top-ten tail share fell from 16.94% to 9.475%, coverage from 7.05% to 4.85%, and artist Gini rose from .9647 to .9730. The second protocol held the fitted model fixed and tested **displayed pairs**, counting repeats among ten displayed slots. These exposure denominators differ.

If none of the first five pairs contains a track beyond training rank 10,000, move the first eligible pair from positions 6–100 to fifth. Preserve all other relative order. Of 1,000 slates, 225 already had one, 396 changed and 379 had no eligible alternative. The median promoted rank was 27. First four pairs matched on every query.

- Primary outcome rose from 22.5% to 62.1% of slates with a tail track, +39.6 points [36.70, 42.50]. Displayed tail share rose from 7.16% to 11.12%, coverage from 2.27% to 2.57%, and artist Gini fell from .9778 to .9757. Frozen coverage remained higher at 3.07%.
- ILD fell .00533 [−.00730, −.00345]. P@10 was unchanged in aggregate with one query gaining and one losing a hit. NDCG moved −.000056 [−.000511, +.000541]. This does not establish equivalence. The extra p95 was .011 ms. Exact pair counts remain too sparse to conclude benefit.
- This measures training popularity exposure. No demographic fairness, listener utility or causal preference effect was measured. Keep discovery optional. Future work should test cross-artist alternatives with new independent evidence and consented listening judgments before any model promotion.

## Reproduce without replacing evidence

The measured environment is the project's Python 3.12 environment on Apple Silicon, MPS for neural scoring and CPU for sparse and tree work. See [demo guide](../../../docs/sprint_demo.md) for private requirements. The aggregate [regressions](../../../tests/test_quality.py) run without private records except the opt-in app case. In the existing checkout use `.venv/bin/python -m deployment.quality.diagnose` to reconcile saved ledgers without rescoring. The JSON and CSV reduction reproduced byte for byte in a separate directory.

Only in a **fresh authorized copy** with the verified private raw archive, bundle and prefix86, use the following commands. Outputs stay under ignored artifacts. Never download or unpickle a third-party model. The demo pins the original local bytes to the committed aggregate digest. A new fit can differ across machines and needs separate review.

```bash
export PB_QUALITY_REPLAY=1
.venv/bin/python -m deployment.quality.fit
.venv/bin/python -m deployment.quality.evaluate
.venv/bin/python -m deployment.quality.report
.venv/bin/python -m deployment.quality.exposure
.venv/bin/python -m deployment.quality.diagnose
```

## EXP-86 · Where did the historical pairs disappear?

The pointwise scorer improved individual songs. Was losing the complete pair primarily a display problem? The [pair audit](../../../deployment/quality/pair_audit.py) used saved validation outputs, matched private ledger digests, query keys and original counts. It read training edges for diagnosis. No model was fit or rescored. Each row below counts **playlists**, so the first row has 1,000 per sample, not 2,000 song positions.

| Necessary condition or observed result | First | Second |
|---|---:|---:|
| Queries | 1,000 | 1,000 |
| Both target songs in the warm catalog | 707 | 713 |
| Both targets in the appropriate candidate unions | 132 | Not logged |
| Both targets retained in their respective top 100 | 72 | 69 |
| Exact ordered pair among the first ten alternatives | 5 | 4 |
| Exact ordered pair among the first five alternatives | 2 | 2 |

Of 998 failed first-sample queries, 293 lacked at least one warm song. Another 575 lost at least one target before the union was complete, 60 during selection to 100, and 70 between the final pools and the displayed five. Even an oracle choosing from those fixed pools would recover at most 72/1,000. A better pair decoder could still help. Only 17 queries put both correct songs within the first ten distinct songs for their respective slots. Precision@10 of .00525 means 105/20,000 places were hits and 105/2,000 hidden positions were recovered at ten. Neither measure implies that the right two songs appeared together.

Only 19/707 and 13/713 warm pairs had a previously observed directed middle transition. On 653/707 and 678/713, none of the three adjacent links had been seen. **Zero** fully observed paths matched a historical answer on either sample. A strict three-edge requirement would reject all correct answers. Graph edges can still provide partial evidence. The endpoints and hidden positions were selected for previously unseen four-song windows, so these figures describe this reconstruction task.

Exact-five recovery was 0.2% per sample, with an illustrative exact binomial 95% interval of 0.024% to 0.721% under independent queries. Shared curators may violate independence. Historical reconstruction is weak. There is no listener preference measurement. Prioritize the ability to retrieve both targets before increasing decoder complexity. Evaluate any new model on fresh data under a new protocol. [Aggregate losses](pair_audit.json)

## EXP-87 · Can the live retrieval path do less work?

Reused the original 450-query search ledger without submitting another tournament. Kept directed graph lists, the final K100 budget and RRF constant 60 unchanged. Truncated saved BM25 A and ANN results to estimate how much ranking could change. This is a prefix simulation. A new ANN request at lower k may return a different prefix.

| Input depth per search | Hits out of 900 | Raw NDCG@10 | Ordered pools identical to full depth |
|---|---:|---:|---:|
| 100 | 105 | .020338 | 0 |
| 200 | 107 | .020767 | 1 |
| 500 | 109 | .021236 | 4 |
| 1,000 | 107 | .020915 | 900 |

At 200 the paired recall change was 0.00 percentage points [−0.44, +0.44] across 2,000 whole-query bootstrap replicates. Matching hit totals masked different item orders. Retain 1,000. [All intervals and counts](depth_audit.json)

The [alternative fusion implementation](../../../deployment/sprint/fusion.py) accumulates ranks only for retrieved IDs. The ordered candidate hash matched all 90,000 recorded positions. Local fusion p95 per slot in the array replay fell from .996 ms to .175 ms. Timings exclude endpoint checks and network traffic. The replay timed arrays before adding the integer conversion for Python lists, including empty graph lists. The serving route checks both endpoints and still uses full depth. A new label-free smoke request with two distinct training endpoints sampled with seed 8616 matched both live slots against the original fusion and returned five bridges. It took 2,274.89 ms with live search and local graph. This single first request is not a percentile and missed the 150 ms objective. No combined host or remote speedup claim.

Reproduce the post hoc checks locally with `.venv/bin/python -m deployment.quality.pair_audit` and `.venv/bin/python -m deployment.sprint.depth_audit <private-search-directory>`. Both print aggregates only. The latter reconstructs the original order for integrity and computes the new depth comparisons without calling either AWS service. Neither operation changes protected results.

## EXP-88 · Do broader artist and title searches help both songs survive?

**Decision.** Keep EXP-84 optional and warm-v1 frozen. Adding more candidates made 14 additional pairs available before ranking. **None of those 14 survived the top-100 cut together.** The same new scorer restricted to the original candidates recovered 96 pairs, versus 94 with expansion. The primary paired interval for expansion versus the training control crossed zero. The [protocol](../../../docs/context_protocol.md) therefore gives no reason to spend the remaining validation sample on this variant.

### What changed

[Protocol commit d7c144a](../../../docs/context_protocol.md) preceded fitting. This is an internal training comparison. Both models used the same verified prefix86 encoder, 56,752 earlier playlists and 74,520 songs through just before February 5, 2004 at 23:28. Replayed the 5,285 seed-42 training windows against the original digest. Of these, 3,963 provided supervision. The other 1,322 started August 28, 2004 at 00:48 and ended before December 13, 2004 at 14:34. Their 2,644 hidden positions include 382 outside the prefix catalog, all counted as misses. All 5,285 belonged to the earlier EXP-84 fit. This experiment used two separate models, neither fit on the 1,322 checks. No fresh validation or protected examples were scored.

- **Control** used the original 46 features and eight lists. **Expanded** added 34 inputs and up to 300 candidates per slot. For each endpoint, sum the smoothed cosine similarities of its track and artist to each candidate artist using binary playlist membership. Weight near twice as much as far. Multiply by the square root of (playlist count + 2 × last-year count + 5 × last-90-day count) divided by (artist playlist count + 3), with the division inside the square root. Take the best 200 positive scores. Combine with up to 100 positive title TF-IDF matches using the same near/far weights. Both recent counts end at the prefix cutoff. Missing original features have a separate indicator. Restrict album matches to the same known artist and nonempty releases. Static metadata is retrospective.
- **Restricted** used the expanded model and all contextual features, allowing only the control IDs at inference. It still computes the extra channels. This comparison isolates the effect of admitting extra IDs at inference. The two training sets have different negative and positive examples, so the other comparisons cannot identify the effect of any individual feature.
- Shared seed-42 Bernoulli draws retained 1/8 of negatives on average, plus all available positives. No target injection. Control retained 919,524 rows including 2,592 positives. Expanded retained 1,079,119 including 2,770 positives. The same fixed 80-iteration histogram booster settings applied. Preparation plus both fits took 57.04 s. All three use K100, rank product and .25 artist MMR.

### Results on 1,322 later training playlists

| Measure | Control | Restricted | Expanded |
|---|---:|---:|---:|
| Mean candidates per slot | 925.1 | 925.1 | 1,086.3 |
| Both in union | 195 | 195 | 209 |
| Both retained at 100 | 88 | 96 | 94 |
| Individual hits at 100 | 437 | 459 | 453 |
| Position recall at 100 | 16.53% | 17.36% | 17.13% |
| Individual hits at ten | 111 | 137 | 136 |
| Precision@10 | .004198 | .005182 | .005144 |
| NDCG@10 | .019405 | .025184 | .024985 |
| Different-artist hits at ten / 1,968 eligible | 46 | 66 | 65 |
| Exact pair among five | 1 | 3 | 3 |
| Artist diversity at five | .7058 | .6991 | .6996 |
| Distinct-slot catalog coverage at ten | 6.46% | 5.87% | 6.00% |
| Tail share at ten | 6.80% | 5.82% | 5.90% |
| Artist exposure Gini | .9714 | .9728 | .9725 |
| Local p95 ms | 12.45 | 14.91 | 15.31 |

**Primary result.** Expanded gained 16 complete K100 recoveries and lost 10 versus control. The difference was +0.45 percentage points with paired 95% interval [−0.30, +1.21]. Its position recall gain was +0.61 points [−0.08, +1.32]. The same model with expansion versus restricted gained zero joint recoveries and lost two. The 14 newly available pairs therefore contributed zero new joint hits.

**Secondary results.** Expanded improved P@10 by .000946 [.000189, .001740] and NDCG@10 by .005580 [.001595, .009880]. Artist diversity decreased .00620 [−.01035, −.00198]. The strongest top-ten point estimates came from the restricted diagnostic. Three exact recoveries are too few to establish progress on the complete task. The cross-artist denominator requires known strict artists for both endpoints and a known target artist different from both.

Intervals use 2,000 whole-query bootstrap draws, seed 42. They omit refit uncertainty, shared curators and multiplicity. Local timings combine shared measured candidate generation with each ranker and decoder. They exclude startup, evaluation metrics and remote services. The next experiment should examine why one of two newly available songs gets displaced before considering a broader index. A blinded listening study would answer the separate preference question.

[Aggregate evidence and intervals](context.json) · [Features](../../../deployment/quality/context.py) · [Fit](../../../deployment/quality/context_fit.py) · [Evaluation](../../../deployment/quality/context_check.py) · [Regression checks](../../../tests/test_quality_context.py)

For reproduction in a fresh private copy with the same verified assets, run these in order. The first command creates a private experiment directory and refuses to reuse it. The second resumes only a matching ledger and refuses to replace the completed aggregate. Preserve this checkout's evidence.

```bash
umask 077
.venv/bin/python -m deployment.quality.context_fit
.venv/bin/python -m deployment.quality.context_check
```

## EXP-89 · Can the other gap rescue a song near rank 100?

**Decision.** Keep independent selection. Three recovered pairs were offset by three displaced pairs. The primary criterion failed. Close this variant without tuning, scoring unused validation sources or changing the demo.

[Protocol](../../../docs/pair_retention_protocol.md) committed at 1108384 before execution · [Source](../../../deployment/quality/retention.py) · [Aggregate](retention.json) · [Tests](../../../tests/test_retention.py)

The [EXP-88 restricted control](context.json) left 64 of 195 reachable pairs with one surviving song. For ranks 51–200, the new rule rewards candidates sharing prefix playlists with at least two of the opposite slot's first 20 songs. It discounts popular songs and lower-ranked partners. It ignores self-matches. Hold the first 50 ranks, 100-item budget, rank product and .25 artist MMR fixed.

Use the same 1,322 internal training queries, including 382 unknown positions. The old ledger lacked full orders. Restored them once with the saved model and matching prefix. All prior per-query control fields except timing matched, including top-ten IDs. Full order identity outside the recorded fields cannot be verified retrospectively. No fit, target insertion, validation or protected scoring.

| Measure | Archived control | Partner support |
|---|---:|---:|
| Both available before selection | 195 | 195 |
| Both at 100 | 96 | 96 |
| Individual hits at 100 / 2,644 | 459 | 461 |
| Cross-artist hits at 100 / 1,968 | 294 | 296 |
| Individual hits at ten | 137 | 137 |
| Precision@10 | .005182 | .005182 |
| NDCG@10 | .025184 | .025184 |
| Exact five | 3 | 3 |

The paired difference in joint retention was 0.00 percentage points [−0.30, +0.38], with 1,316 ties. Of 8,651 replacements, seven target songs entered and five left. Position recall changed +0.076 points [−0.189, +0.340]. Intervals use 2,000 whole-playlist bootstrap draws, seed 42, conditional on the saved model. These are previously studied training examples. Neither a null result nor a narrow interval proves equivalence.

All distinct top-ten lists remained identical, consistent with leaving the top 50 intact. Artist ILD .6991, catalog coverage 5.87%, tail share 5.82% and artist Gini .9728 stayed unchanged. Incremental CPU selection p95 was .914 ms for both slots. Local retrieval through decoding p95 was 16.47 ms, excluding the comparison and setup. No cloud latency inference. Preserve the earlier results and prioritise the defense over further searches on this sample.

In a fresh authorized copy with the verified private EXP-88 fit and check ledger, use `umask 077` and `.venv/bin/python -m deployment.quality.retention`. The runner refuses to overwrite completed evidence. No private files are required to exercise the aggregate tests.

## EXP-92 · Where does the correct pair disappear?

[Stage counts](stage_losses.json) · [rank audit](../../../deployment/quality/funnel.py) · [artist slices](assignment.json)

EXP-86 left 70 downstream losses combined. The private ledger lacked full orders. Recover ranks once with the archived EXP-84 weights on exactly its original first validation sample. Check model, panel, query order, channel presence, raw and MMR top-ten identities and every charter metric. All 1,000 matched. Recovery took 17.96 seconds locally. No fitting or new evaluation sample.

| Gate | Eligible pairs | Lost here | Best possible exact rate downstream | Additional pairs over the observed two if perfect downstream |
|---|---:|---:|---:|---:|
| All validation queries | 1,000 | — | 100% | 998 |
| Warm support for both | 707 | 293 | 70.7% | 705 |
| Both in respective unions | 132 | 575 | 13.2% | 130 |
| Both retained at K100 | 72 | 60 | 7.2% | 70 |
| Valid ordered pair enumerated | 72 | 0 | 7.2% | 70 |
| Rank product shortlist of 100 pairs | 13 | 59 | 1.3% | 11 |
| Raw five | 3 | 10 | 0.3% | 1 |
| Five after artist MMR | 2 | 1 | 0.2% | 0 |

These oracle ceilings assume perfect choices given the surviving items. The MMR input is the shortlist of 100. Raw five is a diagnostic branch. MMR could rescue a lower pair but rescued none here. Independently ranking both songs in their top tens happened on 17 queries. Among 132 reachable pairs, the K100 cut removed one song on 36 and both on 24. Of 72 retained pairs, 59 would need intervention before or during shortlisting. Simply replacing the final diversity rule cannot recover them.

Of 2,000 positions, 347 were outside the warm catalog and 1,078 more were absent from the union. The union ceiling is 28.75%. Of 575 present, 317 survived, 81 ranked 101–200 and 177 lower. Relative to RRF on the same union, boosting recovered 101 and displaced 24 positions. Joint gains were 27 wins and seven losses, +2.00 percentage points [0.90, 3.20] across whole queries. This is displacement in target outcomes. It cannot identify which competitor caused each loss.

| Target artist relative to either endpoint | Positions | Union | RRF@100 | Boost@100 | Distinct top ten | Visible among five |
|---|---:|---:|---:|---:|---:|---:|
| Different from both | 1,433 | 405 | 117 | 181 | 38 | 14 |
| Same as either | 141 | 140 | 106 | 117 | 60 | 23 |
| Missing artist identity | 79 | 30 | 17 | 19 | 7 | 5 |
| Outside catalog | 347 | 0 | 0 | 0 | 0 | 0 |

The cross-artist bottleneck starts with 1,028/1,433 missing at generation. At pair level 588 queries had both targets outside the endpoint artists. Only 65 reached both unions, 22 survived K100, **zero** reached the shortlist. Among 52 queries with both target artists matching either endpoint, 52 reached both unions, 43 survived K100 and 13 reached the shortlist. All exact hits were in this last group. The two middle artists may match each other in either group. Artist relations are assigned from strict IDs, while display ILD uses normalized artist names. These post hoc slices do not identify causal preference.

## EXP-93 · Direction is a weak substitute for missing observations

[Protocol](../../../docs/directional_protocol.md) at 4bd3df0 · [results](directional.json) · [source](../../../deployment/quality/directional.py)

EXP-89 found no joint gain by adjusting marginal ranks with partner co-membership. Instead pool directed artist-to-recording and artist-to-artist evidence in both endpoint directions. Learn a transition contrast from 3,289 complete training windows without needing an entire positive path in a candidate set. Fit the tree on 1,063,873 sampled rows including 2,678 naturally retrieved positives. Combined fit took 51.65 seconds. Keep EXP-88's 56,752-playlist prefix, 3,963 supervision queries, later 1,322 training queries and fixed budget of 100 per slot. No model from EXP-84 scored these training checks.

| Policy | Cross hits / 1,968 | Hits / 2,644 | Joint / 1,322 | P@10 | NDCG@10 | Exact5 | ILD | Coverage@10 | Local p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| EXP-88 restricted | 294 | 459 | 96 | .00518 | .02518 | 3 | .699 | 5.87% | 14.91 |
| Directional restricted | 294 | 463 | 98 | .00412 | .02098 | 2 | .706 | 5.86% | 18.12 |
| Directional expanded | 296 | 465 | 98 | .00412 | .02098 | 2 | .706 | 5.85% | 18.54 |
| Expanded with local ordering | 296 | 465 | 98 | .00412 | .02116 | 2 | .707 | 5.85% | 18.95 |

Fitting and scoring use CPU sparse operations and MPS prefix representations. Reported time combines component timings excluding evaluation, with the prior control timed in its original run. Expansion added 19 reachable cross positions, two retained hits and four reachable pairs with no increase in retained pairs versus restricted. Against the old control, net cross gain was two positions (+26 and −24 in query-level net changes), +0.102 percentage points with a 97.5% interval [−0.675, +0.930]. Early ranking worsened by .00421 NDCG, descriptive 95% interval [−.00780, −.00070]. Joint wins/losses were 8/6. Learned order added .494 ms p95 and shifted NDCG by +.000182 [−.000272, .000738]. No exact pair changed. The all-zero bootstrap reflects no observed discordance and cannot establish equivalence. Both gates failed.

## EXP-94 · How sensitive was that result to negative draws?

[Protocol](../../../docs/sampling_protocol.md) at 0e36799 · [results](sampling.json) · [source](../../../deployment/quality/sampling.py)

EXP-93 bundled feature, training population and candidate changes. Restrict fitting and scoring to the original union. Match every example across two feature sets within each negative draw. The 80-column context matrix was checked against EXP-88 on a supervision example. Each fit retained 2,592 positives. Three draws produced 921,436, 920,624 and 921,503 rows. All six fits together with preparation took 82.27 seconds. The directional columns include tag evidence. Differences do not isolate direction alone.

| Draw | Context cross | Directional cross | Context joint | Directional joint | Context NDCG | Directional NDCG |
|---|---:|---:|---:|---:|---:|---:|
| 43 | 290 | 287 | 91 | 92 | .01769 | .01935 |
| 44 | 288 | 285 | 94 | 95 | .02192 | .02058 |
| 45 | 298 | 299 | 98 | 99 | .02174 | .02188 |
| Average logits | 295 | 292 | 96 | 95 | .02025 | .02116 |

The directional ensemble lost three cross hits per 1,968, −0.152 points [−0.511, +0.153]. Context averaging versus the mean component outcome changed NDCG by −.000201 [−.001548, +.001240]. Both intervals are 97.5% whole-query resamples, 2,000 draws with seed 42. They condition on these fitted models. Draws share positives and evaluation cases. Estimated ensemble p95 was 25.22 and 25.46 ms including common extended features, compared with approximately 18 ms per individual model. Both ensembles found one exact pair. No reliable directional or bagging benefit. Do not select a seed. Close the line and conserve all remaining data.

## EXP-96 · Does the user actually see the recovered songs?

[Protocol](../../../docs/display_protocol.md) at 9aca834 · [results](assignment.json) · [source](../../../deployment/quality/display.py)

Use the archived EXP-84 top tens and EXP-92 target ranks. Lock the first pair and require the first five distinct songs from each slot. Choose among the 24 permutations of the other four tracks, excluding self pairs. Compare minimum displacement alone with added tag cosine and next-transition support. The first five of each slot must contain all earlier visible correct positions, so any gain here comes from visibility, without improving retrieval. Recompute distinct slot order for NDCG. No fresh scoring.

| Five alternatives | Visible targets / 2,000 | Cross / 1,433 | Exact / 1,000 | Distinct tracks | Artist ILD | NDCG@10 |
|---|---:|---:|---:|---:|---:|---:|
| Archived artist MMR | 42 | 14 | 2 | 5.124 | .6919 | .025221 |
| Minimum displacement control | 59 | 21 | 2 | 7.742 | .8033 | .025255 |
| Music compatibility | 59 | 21 | 0 | 7.742 | .8117 | .025155 |

The compatibility variant added seven visible cross hits with no lost position, +0.488 percentage points [0.142, 0.879]. Overall visible recovery improved by .85 points [.50, 1.30]. Mean unique songs increased by 2.618 [2.548, 2.688]. Both assignments displayed 2,637 unique songs across all queries with 8.55% tail slots. Original display IDs were unavailable for those two aggregate measures. Top-ten membership is unchanged. The local assignment cost was .182 ms p95 including music and .014 ms without. The music term lost both exact pairs and missed the NDCG guard. The control preserved the total exact count. The comparison was designed after inspecting this validation sample. Keep the control as a future listener hypothesis. No retrospective winner selection. The [study](../../../docs/listener_study.md) retains its existing alternatives.

For reproduction use the corresponding deployment.quality module names with Python -m in a clean private workspace under umask 077. Run funnel after EXP-84, directional after EXP-88, sampling after directional and display after funnel. Original files are guarded against replacement. Existing reports support direct verification without fitting. Protocols and report hashes bind the evidence. The [test](../../../tests/test_quality_followup.py) checks ledger reconciliation, direction, budget, invalid inputs and runtime parity.

## EXP-98 · Can full-pool dependence rescue the shortlist?

[Locked protocol](../../../docs/coupling_protocol.md) at 8b38713 · [paired evidence](coupling.json) · [implementation](../../../deployment/quality/coupling.py)

EXP-93 could only reorder pairs that survived the cut. This test redistributed probability over all valid cells of each 100 × 100 pair matrix, using the fixed EXP-88 training split. Fit on 3,284 of 3,289 fully known supervision windows with eligible popularity-matched, unrelated second-track alternatives. Three negative draws yielded 13,136 examples in one fit. Matching excludes the four window songs. A contrastive alternative could still be plausible. The model sees neither protected nor additional validation cases.

Every archived control matched on 1,322 later training queries. All routes have 459/2,644 slot hits and 96/1,322 joint hits at 100. A logistic compatibility term tilts rank-product mass. Iterative row and column scaling then restores the original self-masked marginals. This preserves weights, not necessarily the distinct-song order after decoding. All matrices converged in at most 32 steps with maximum marginal error below 1e−8. Constructing and balancing the score matrix took 3.08 ms local p95 before sorting, MMR and evaluation.

| Pair score | Correct shortlist / 1,322 | Median rank among 96 | Exact5 | Visible hits | Cross hits visible | P@10 | NDCG@10 | Artist ILD |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Rank product | 16 | 1,104.5 | 3 | 49 | 18 | .00518 | .02518 | .699 |
| Tilt alone | 16 | 883 | 2 | 53 | 20 | .00477 | .02310 | .723 |
| Balanced | 15 | 1,076 | 3 | 53 | 20 | .00503 | .02464 | .745 |

Balanced scoring gained one shortlist answer and displaced two, −0.076 percentage points with 95% interval [−.378, +.151]. All routes retained only one shortlist answer out of 822 cases where both targets had artists outside the endpoint artists. Of those, 34 were reachable. The balanced ILD gain of .0458 [.0418, .0497] came with 730 versus 682 tail positions out of 13,220, and a small uncertain loss in NDCG. The unbalanced ablation's better median rank still left the typical reachable pair almost nine times deeper than the shortlist. Reject both. Dependence modeling can move answers far down the list without improving the choices a user sees. Whole-query intervals use 2,000 draws with seed 42. This is internal development evidence, with too few exact pairs to establish equivalence. Preserve the existing policy and focus on listener validation.

## EXP-99 · Can the challenger run without raw histories or MPS?

[CPU portability](cpu_portability.json) · [binary membership](../../../deployment/quality/storage.py) · [test](../../../tests/test_challenger_bundle.py)

Convert only the training membership to the exact nonempty length-prefixed little-endian int64 representation hashed in the Day 11 audit. Drop 2,628 empty rows. Check the original digest, 68,312 nonempty rows, 621,027 memberships, catalog, support and canonical sparse format. The signed-off reference bundle stays intact. The optional private inference files add 5,710,381 bytes including the existing tree and fit summary. Membership contains sensitive co-occurrences. Keep it off Git, the classroom services and public hosts.

Alternate the order of archive and bundle execution across 129 uniformly sampled distinct endpoint pairs from the whole warm catalog, seed 9018. The same CPU backend served both. Compare candidate counts, all five ordered paths, discovery position, explanations, ranks and directed counts. All 129 matched exactly, including 64 discovery requests. Archive initialization 2.15 s, bundle initialization .76 s, measured once after loading the host. First recommendation 10.77 versus 39.69 ms respectively. Warm p95 over 128 requests was 11.29 versus 11.28 ms. Ordering, library warm-up and shared caches confound startup comparisons. Claim portability on this Mac, no speed or deployment guarantee. A separate Streamlit loopback run with unavailable archive and forbidden playlist reader returned five explanations in both settings. No inference on an independent Linux host, ratings or protected queries.

## EXP-100 · Does the improvement extend beyond familiar artists?

[Analysis plan](../../../docs/artist_audit_protocol.md) at cc2b7ba · [aggregate evidence](artist_audit.json) · [reducer](../../../deployment/quality/artist_audit.py) · [checks](../../../tests/test_artist_audit.py)

The original code and result are at a67e721. The [verification record](artist_audit_verification.json) pins the report, original source and subsequent read-only verifier after a type annotation correction. With the two private ledgers, `.venv/bin/python -m deployment.quality.artist_audit` verifies all statistics without writing. Public tests verify totals and hashes.

The earlier audit identified a gap. It left open whether better results on familiar artists explained the entire improvement. We joined the existing EXP-84 and EXP-92 records by query after verifying both digests. No model ran. The latency of the original comparison is unchanged. We compared both systems after artist MMR on the same 1,000 queries with 100 candidates per position. Each count goes from warm-v1 to challenger.

| Relation of the two hidden artists to the two endpoint artists | Queries | Positions at 100 | Paired recall gain in points, 95% interval | Both at 100 | Hits at ten | NDCG@10 | Exact five |
|---|---:|---:|---:|---:|---:|---:|---:|
| Both differ from both endpoints | 588 | 106 → 148 | +3.57 [2.04, 5.10] | 15 → 22 | 17 → 33 | .00664 → .01266 | 0 → 0 |
| Each matches an endpoint | 52 | 59 → 92 | +31.73 [18.27, 44.23] | 20 → 43 | 29 → 50 | .14023 → .23075 | 0 → 2 |
| Mixed, missing or outside the catalog | 360 | 55 → 77 | +3.06 [1.39, 4.72] | 6 → 7 | 13 → 22 | .01076 → .01606 | 0 → 0 |

**What improved.** For the 588 different-artist playlists, 106/1,176 (9.01%) became 148/1,176 (12.59%). There were 56 winning playlists, 17 losses and 515 ties for position recall. Joint recovery gained 1.19 points [0.34, 2.21] with eight wins and one loss. Precision@10 rose from .00145 to .00281, a gain of .00136 [.00051, .00221]. The NDCG difference was +.00601 [.00150, .01047]. These are exploratory 95% intervals from 2,000 paired whole-query resamples within each group, seed 42. The groups were defined after seeing earlier results. Repeated curators, model uncertainty, multiple comparisons and temporal drift remain outside the intervals. No evidence of exact-pair improvement here. Zero events on both sides cannot establish equivalence.

**Where the gain concentrates.** Just 52 of 1,000 playlists contributed 23 of the net 31 additional jointly recovered pairs and both exact successes. The other 948 still gained eight jointly recovered pairs on balance. A target can also be considered individually regardless of its partner. In this broader view, 1,433 target artists differed from both endpoints. All 14 visible hits among those positions came from the 864 higher-frequency targets. Of 569 less frequent targets, 74 were generated, 18 survived K100, two reached ten and **zero** were visible. Among 70 less frequent targets matching an endpoint artist, the same stages retained 69, 55, 26 and ten. The artist gap persists within the broad popularity bands. These coarse comparisons leave residual support differences.

| Contributor to the 405 retrieved different-artist targets | Any route overlap allowed | This route alone | Alone, kept at 100 | Both targets retrieved by route among 588 | Reachable pairs lost if removed without refill |
|---|---:|---:|---:|---:|---:|
| Learned projection | 143 | 53 | 12 | 10 | 8 |
| Curator | 156 | 30 | 6 | 15 | 9 |
| Tags | 124 | 47 | 7 | 14 | 11 |
| Playlist | 77 | 12 | 0 | 7 | 3 |
| Artist | 122 | 26 | 3 | 14 | 7 |
| Next | 26 | 5 | 1 | 0 | 3 |
| Skip | 11 | 3 | 0 | 0 | 0 |
| Popularity | 96 | 26 | 4 | 5 | 4 |

**The main discovery.** Of the 405 opportunities, 202 came from one route alone. Only 33 of those made K100, and none reached the distinct top ten. Among 203 supplied by multiple routes, 148 reached K100, 38 reached ten and 14 appeared in the five alternatives. Candidate evidence overlaps. Among 65 reachable different-artist pairs, 41 had at least one channel that supplied both songs. The remaining 24 required combining routes. Removing a uniquely supplying channel would break 38 of the 65 under fixed lists. These removals overlap across channels and ignore replacements and score changes.

**Decision.** Keep complementary sources. Additional channels can introduce otherwise missing targets, yet early ranks overwhelmingly reward agreement. Comparing equally strong single-source and multi-source items would require controlling support and estimating opportunities among all candidates. Historical positives alone cannot justify a quota or prove the ranker unfair. Preserve unused data. Test listener value before changing discovery policy.

## EXP-101 · More other-artist candidates, fewer retained answers

[Protocol](../../../docs/conditional_artist_protocol.md) at c786834 · [coefficients](../../../deployment/quality/conditional.py) · [new tree](../../../deployment/quality/conditional_fit.py) · [paired scoring](../../../deployment/quality/conditional_check.py) · [aggregate and intervals](conditional.json) · [read-only replay](../../../deployment/quality/conditional_report.py)

Could one artist predict another after accounting for the other artists in a playlist? A zero-diagonal ridge reconstruction (EASE) used binary membership in the same 56,752 prefix playlists as EXP-88. Of 11,979 strict artists, 4,235 appeared in ten or more playlists and covered 58,380 of the 74,520 songs. A missing artist has no coefficient and an explicit mask. The five added features include both signed associations and an activity-weighted affinity. We used the earlier expanded training sampler, recovering all 1,079,119 sampled rows by count and 2,770 positives over 3,963 supervision queries. Only the new tree was fitted. Controls came from verified ledgers. The same 1,322 later training queries supplied 2,644 target positions, including 382 unavailable in the prefix and 1,968 by artists different from both endpoints.

| Route | Union hits | Reachable pairs | Other-artist hits at 100 | All hits at 100 | Joint at 100 | P@10 | NDCG@10 | Exact five | Artist ILD | Coverage@10 | Local p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| EXP-88 restricted | 806 | 195 | 294 | 459 | 96 | .00518 | .025184 | 3 | .6991 | 5.87% | 14.91 |
| Conditional features, fixed union | 806 | 195 | 288 | 457 | 97 | .00503 | .025195 | 4 | .6982 | 5.77% | 15.91 |
| Plus marginal ridge retrieval | 855 | 208 | 287 | 455 | 97 | .00499 | .025070 | 4 | .6985 | 5.75% | 17.17 |
| Plus conditional retrieval | 878 | 215 | 286 | 454 | 96 | .00503 | .025179 | 4 | .6985 | 5.76% | 17.16 |

**Primary result.** On the same 2,446,043 candidate opportunities, other-artist recovery fell from 14.94% to 14.63%. The new tree rescued 24 and displaced 30. The change was −0.305 percentage points [−1.023, +0.409]. Joint recovery gained five and lost four. Precision changed −.000151 [−.000606, +.000303] and NDCG changed +.000012 [−.002353, +.002459]. One extra exact answer is one changed case. It cannot rescue the failed primary comparison. Overall recall also fell. Reject this challenger.

**Why extra reach failed.** Both new channels supplied 503,200 candidates across 2,644 slots and fell short of 200 in 128 slots. The final K100 pools always filled. Marginal and conditional lists alone supplied 299 and 303 historical targets. Only 5 of 49 and 4 of 72 additional opportunities survived respectively. The conditional lists grew the union by 260,072 entries. Seven previously correct positions left the final pools and four entered, with one joint loss. New-only recordings lack the original signal columns and can differ from artist and title expansions seen during fitting. This diagnostic cannot separate weak candidates from score transfer problems. Do not enlarge retrieval by default.

**Did corroboration matter?** The original union included 1,742,453 eligible different-artist candidates from one channel and 423,452 from several. Of 267 and 327 correct positions respectively, 53 and 241 survived K100, then two and 64 reached the distinct top ten. The observed target rates were .153 and .772 per 1,000 opportunities. Within a query and slot, match by training frequency band and strongest source rank band. Shared strata contained 1,362,373 single-source and 378,924 multi-source candidates, including 240 and 274 hits. Weighting each shared stratum by its single-source count gave .176 versus .468 per 1,000, a difference of +.292 [.186, .417]. The measured association shrank after adjustment but persisted. Sources differ in other ways and are correlated. The observed song is one possible answer. These rates cannot estimate musical value or justify forcing a quota.

**Cost and limits.** Coefficients took .59 s. Training including feature preparation after input loading took 42.89 s. Each lookup table used 71,774,784 bytes and the training process peaked at 3,459,940,352 bytes. Times in the table include the common candidate generation and local scoring through display. The control time came from the earlier run. These are Mac timings with the prefix encoder on MPS and sparse features and boosting on CPU. Intervals resample whole playlists 2,000 times with seed 42, recomputing denominators. Previous inspections, repeated curators and model variation are outside these intervals. No new validation or protected results. Retain the original reference, optional challenger and listener design.

For a fresh private reproduction use the modules deployment.quality.conditional_fit, conditional_check and conditional_report in that order under umask 077. On this checkout use only `.venv/bin/python -m deployment.quality.conditional_report`. It checks saved hashes and regenerates all aggregates in memory without scoring or replacing evidence.

## EXP-102 · The opening song can be new too

[Protocol](../../../docs/cold_endpoint_protocol.md) at a13c2fe · [experiment](../../../deployment/quality/cold_endpoint.py) · [full results](cold_endpoint.json) · [fallback](../../../deployment/sprint/cold_bridge.py) · [app](../../../deployment/sprint/cold_ui.py)

The earlier unseen-catalog work measured missing **answers**. Here one or both **inputs** had no prefix history. This matters when a creator starts with a recent release. We compared popularity, ignoring the missing endpoint, adding its artist/title text and using any supported tags as well. The controls and fallback use identical warm candidates by catalog definition, alternating execution order, 100 final places per slot and artist MMR .25. Actual retrieved songs vary by route. The full policy combines up to 200 positive matches per channel by RRF with constant 60 and uses training popularity only to fill short lists. Known endpoints contribute curator Adamic–Adar and tags. New songs have no behavior or neural score. The text model uses unigrams and bigrams. Tag labels for new songs are binary before applying the training IDF.

**Cohort.** Keep the EXP-88 prefix of 56,752 training playlists ending before February 5, 2004 at 23:28. Exclude every source from its 5,285 supervision and check cases. Draw one new contiguous four-song window per qualifying remaining source, seed 42, from August 28, 2004 at 00:48 through the last training observation before December 13 at 14:34. There were 182 cases with one unseen endpoint and 70 with two. Among 322 unseen inputs, two lacked strict descriptive text and 274 had a tag surviving prefix filtering. Of 504 target positions, 287 were available. Both were available in 94 of 252 playlists. All other targets remain misses. Prefix support defines “new” here. No calendar release date or independent test is implied.

| Route | Hits at 100 | Both at 100 | Hits at ten | P@10 | NDCG@10 | Exact five | Artist ILD | Coverage@10 | Tail share | Local p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Popularity | 11 | 1 | 2 | .000397 | .00202 | 0 | .667 | .01% | 0.00% | 1.01 |
| Known endpoint only | 23 | 1 | 3 | .000595 | .00268 | 0 | .616 | 1.63% | 15.79% | 2.82 |
| Add text | 26 | 0 | 8 | .001587 | .00898 | 0 | .610 | 3.05% | 44.44% | 3.26 |
| Add text and tags | 27 | 0 | 11 | .002183 | .01123 | 0 | .592 | 3.28% | 46.47% | 3.97 |

**Verdict.** The full policy recovered nine positions and displaced five relative to ignoring new endpoints. Recall rose from 4.56% to 5.36%, a change of +0.79 percentage points [−0.79, +2.38]. Joint recovery lost the sole pair, which popularity had found in the two-new group. The primary gate failed. All routes returned five valid bridges every time. The metadata policy filled all 50,400 candidate slots without a popularity backfill. Control needed 14,212 backfilled slots.

**Where it helped.** Positions near a new song went from 9 to 13 of 322, and those near a known song stayed at 14 of 182. One-new cases improved from 21 to 22 hits and two-new cases from two to five. Text alone supplied most of the net improvement. Adding tags changed recall by +.20 points [−.60, +.99]. The combined change in P@10 was +.00159 [.00060, .00278] and NDCG@10 was +.00855 [.00288, .01582]. These are secondary outcomes with only eleven hits. The tail share rose and artist Gini fell from .9866 to .9705, even as within-list variety fell. Intervals use 2,000 paired playlist resamples with seed 42. Correlated curators, repeated research on the period and retrospective metadata limit interpretation.

**Use as a fallback only.** The 74,520 prefix songs supplied 197,886 text features and 60,254 tags. Setup after loading inputs took 2.48 seconds. CPU timing covers retrieval through pair selection and excludes explanation formatting, UI and network. The Mac demo uses the complete training catalog of 85,051 songs and also suppresses exact text matches for manually entered descriptions. Labels cannot resolve all aliases. The training study excluded endpoints by identity. Its results do not estimate performance on typed descriptions or listener satisfaction.

The local UI exercise completed 18 interactions, including five successful generations with real metadata-only inputs on either side and both, unmatched text and optional typed tags. The first bridge request with index creation took 2.81 s. Rehearse once before projecting. CPU-only mode needs no raw histories for typed inputs. Use `.venv/bin/python -m deployment.quality.cold_endpoint` on the existing checkout to reduce the original private evidence without scoring. In a fresh private reproduction the same module builds the training check once under umask 077.

## EXP-103 · Do frequent curators explain the gain?

[Analysis plan](../../../docs/archived_checks_protocol.md) at ab19973 · [source](../../../deployment/quality/curator_audit.py) · [paired estimates](curator_sensitivity.json) · [tests](../../../tests/test_archived_checks.py)

The two validation samples share **239 curator names** despite having no source playlist overlap. We recovered the exact original samples, checking the training map, earlier exclusions, both panel and ledger digests, query order and metrics. No new predictions. There were 1,131 distinct names, 349 with multiple playlists and a maximum of 26. Each bootstrap draw samples whole names with replacement and keeps both policies, both positions and all playlists for each draw. Each row uses 2,000 draws with seed 42. Both policies use artist MMR. The challenger uses its original fifth pair.

| Sample | Playlists | Names | Reference → boosted Recall@100 | Change in points, cluster 95% interval | Both retrieved | Exact five |
|---|---:|---:|---:|---:|---:|---:|
| First | 1,000 | 679 | 11.00% → 15.85% | +4.85 [3.45, 6.32] | 41 → 72 | 0 → 2 |
| Second | 1,000 | 691 | 12.60% → 16.05% | +3.45 [2.17, 4.73] | 47 → 69 | 0 → 2 |
| Combined | 2,000 | 1,131 | 11.80% → 15.95% | +4.15 [3.17, 5.24] | 88 → 141 | 0 → 4 |
| Present in training interactions | 1,017 | 511 | 10.32% → 15.00% | +4.67 [3.29, 6.04] | 37 → 69 | 0 → 2 |
| Absent from training interactions | 983 | 620 | 13.33% → 16.94% | +3.61 [2.28, 5.05] | 51 → 72 | 0 → 2 |
| Both target artists different from endpoints | 1,171 | 777 | 9.78% → 13.62% | +3.84 [2.78, 4.90] | 31 → 43 | 0 → 0 |

There were 212 winning, 68 losing and 1,720 tied playlists for recall. The gain across 4,000 positions was 166. Dropping any one curator left a gain between 4.00 and 4.24 points. Equal weighting per name reduced the gain to +3.54 [2.57, 4.51] points. Pooled joint recovery gained 2.65 points [1.68, 3.70], P@10 gained .00230 [.00152, .00314] and NDCG@10 gained .01032 [.00643, .01433]. The different-artist subset cuts across curator groups. In the second sample alone, the different-artist joint change was +.86 points [−.34, 2.04].

**Decision.** The primary sensitivity stayed positive. The result is consistent with better song retrieval beyond familiar curators. Four exact successes offer little support for a product claim. A name identifies a training interaction row, with possible aliases and collisions. Unseen names can refer to returning people. This retrospective audit shares the original development period and does not account for tuning, refit variance or drift. Model and serving costs are unchanged. Reproduce from the private archives with `.venv/bin/python -m deployment.quality.curator_audit`. Keep the 1,563 unused validation sources sealed.

## EXP-105 · Text from unresolved playlist positions

[Prespecified comparison](../../../docs/unresolved_context_protocol.md) at e79976d and 46f1457 · [context](../../../deployment/quality/unresolved.py) · [fit](../../../deployment/quality/unresolved_fit.py) · [paired checks](../../../deployment/quality/unresolved_check.py) · [results](unresolved.json) · [tests](../../../tests/test_unresolved.py)

**Question.** Could the surrounding artist descriptions on unidentified songs reveal relationships missed by strict identity joins? Use only prefix playlists as bags of words. No new identity, sequence link, artist mapping or external data. The 56,752 prefix playlists contained 624,721 unresolved positions, of which 605,728 contributed usable artist text. Binary TF-IDF retained 20,625 full-name terms at document frequency three. A 128-component truncated SVD explained 15.82% of variance. The initial unit-or-zero check failed before training. Forty playlist projections had norms from 6.50e−8 to 5.35e−7, below the float32 normalization floor. Masking those as unavailable left 55,461 supported playlists, 73,990 of 74,520 songs and 11,891 strict artists. The release vectors were untouched.

**Comparison.** Add up to 200 different-artist candidates per slot using near and far context similarities and prefix activity. Two new fixed 80-iteration histogram boosters saw identical sampling from those unions over 3,963 earlier supervision playlists. From 8,572,952 candidates we kept every natural positive plus a seed-42 eighth of negatives, giving 1,073,295 sampled rows and 2,777 positives. The ablation omits ten context columns, including availability and rank. The restricted route uses the full new model but limits admission to the original eight lists. The archived reference used another supervision candidate source. Use the ablation to isolate the new columns. All methods retain K100, rank product and .25 artist MMR. Unavailable targets count as misses. No new validation scoring.

| Later training checks | Reachable positions / 2,644 | Reachable pairs / 1,322 | Cross hits / 1,968 | All hits at 100 | Joint | Top-ten hits | P@10 | NDCG@10 | Exact five | Artist ILD | Coverage@10 | Tail | Local p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Archived EXP-88 restricted | 806 | 195 | 294 | 459 | 96 | 137 | .00518 | .02518 | 3 | .699 | 5.87% | 5.82% | 14.91 |
| Expanded, omit text features | 875 | 208 | 287 | 452 | 98 | 112 | .00424 | .02174 | 2 | .700 | 6.06% | 5.99% | 18.90 |
| Text features, original IDs | 806 | 195 | 298 | 464 | 98 | 120 | .00454 | .02187 | 2 | .700 | 6.10% | 6.30% | 18.24 |
| Full text context | 875 | 208 | 303 | 469 | 98 | 118 | .00446 | .02164 | 2 | .701 | 6.07% | 6.27% | 18.78 |

**Primary result.** Cross-artist K100 recovery rose from 14.94% to 15.40%. We gained 44 positions and displaced 35, +.46 percentage points [−.36, +1.33]. Overall gain was ten positions, 51 rescued and 41 displaced. Joint retrieval gained nine and lost seven, +.15 points [−.45, +.76]. P@10 fell .00072 [−.00136, −.00004] and NDCG fell .00355 [−.00692, −.00022]. Exact five gained one query and lost two. **Reject the variant.**

**Why keep the finding?** Against the matched ablation, context features gained 16 cross-artist positions, +.81 points [.05, 1.60]. That secondary result cannot override the primary comparison. The new channel alone recovered 153 targets, including 69 outside the original lists. With the same new scorer, expanding the original lists rescued eight and displaced three positions. None of the 13 additional complete opportunities survived together. Joint retrieval was identical query by query between full and restricted. Additional candidates alone did not solve pair recovery.

**Limits and cost.** Two thousand paired playlist resamples, seed 42. These training screens have been examined repeatedly. Intervals omit curator dependence, representation variance, refits and multiplicity. Names can collide, contain noise or reflect playlist themes. Aggregate explanations cannot establish musical compatibility. Setup took 2.45 s, projections occupied 44,288,000 bytes, preparation and both fits took 65.84 s after common input loading and peak process RSS was 3,804,413,952 bytes. Local p95 includes shared generation plus each scorer and decoder. The archive timing came from its own run. No cloud timing.

On this machine `.venv/bin/python -m deployment.quality.unresolved_report` verifies the saved paired aggregate without model execution. In a fresh authorized workspace only, use unresolved_fit, unresolved_check and unresolved_report in that order under umask 077. Retain private models, row-level outputs and raw descriptions outside Git.

## EXP-106 · Does the retrieval gain reach the screen?

[Analysis plan](../../../docs/visible_recovery_protocol.md) at c3f84a1 · [reducer](../../../deployment/quality/visibility.py) · [aggregate](visibility.json) · [tests](../../../tests/test_visibility.py)

**Why measure it?** The app shows five pairs. The charter top ten counts distinct items per position drawn from a longer list of pairs. On the second development sample there were 110 correct positions at ten for the challenger. Only 38 appeared in the right column of an actual displayed alternative. Repeated appearances count once. The 335 unavailable positions stay in the denominator. The archive contains generated alternatives, without impression or listening data.

| Correct historical song in its own position | By first alternative | By two | By three | By four | By five | Correct positions / 2,000 | Of which tail | Wrong position only |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Frozen MMR | 10 | 16 | 18 | 24 | 26 | 26 | 2 | 11 |
| Boosted MMR | 16 | 25 | 26 | 32 | 36 | 38 | 9 | 15 |
| Boosted with fifth-pair discovery | 16 | 25 | 26 | 32 | 38 | 40 | 12 | 18 |

Columns through five count playlists out of 1,000 with at least one match so far. Two correct positions can belong to one playlist. The tail starts after the first 10,000 training songs in popularity order. The reducer checks the original model and sample bindings, per-query ordering, eligibility, aggregate top-ten and K100 totals, exact pair counts and the 396 fifth-pair changes.

**Primary result remains unresolved.** The challenger gained 24 playlists and lost 14, with 962 ties. At least one correctly positioned song appeared on 3.60% versus 2.60% of playlists, a difference of +1.00 percentage point [−0.19, +2.24]. Resample 691 curator-name clusters in pairs for 2,000 draws with seed 42. A positive retrieval interval from EXP-103 does not carry through to this display outcome. Replacing bridge five gave three gains and one loss versus boosted, +0.20 points [−0.20, +0.60]. Higher tail exposure and recovery of a historical song answer different questions.

**Could simply rearranging the five fix exact matches?** Among boosted slates, both target songs appeared anywhere on just three. Two already contained the exact ordered pair. The third contained it in reverse. Recombining within columns could add zero exact hits. Even with free reordering and oracle knowledge, the maximum is three. The frozen route had just one reverse match and zero exact. These bounds apply after songs have been selected for display. The much higher candidate-pool ceiling in EXP-92 concerns a different stage and sample.

**Cross-artist check.** On 583 playlists by 454 curator names where neither target artist matched either endpoint, six frozen and ten boosted slates contained at least one correctly placed answer. Nine gains and five losses give +0.69 points [−0.52, +2.04]. Discovery changed one each way. Across all three policies zero of those 583 slates contained both target songs anywhere. The primary decision stays unchanged. Preserve the reference and evaluate alternatives with listeners before making a claim about usefulness. No new model or timing run. Prior measures were known, names can alias, and this exploratory interval omits search over earlier research ideas.

Verify with `.venv/bin/python -m deployment.quality.visibility` in the existing private checkout. The reducer uses no scorer, service or response database.

[Interactive artist and cold-catalog results](discovery.html) · [Optional demonstration](../../../docs/sprint_demo.md#optional-cold-song-demonstration)

## EXP-109 · Did we find the right artists but pick the wrong recordings?

[Protocol](../../../docs/artist_ceiling_protocol.md) at bba7727 · [reducer](../../../deployment/quality/artist_ceiling.py) · [results](artist_ceiling.json) · [checks](../../../tests/test_artist_ceiling.py)

The previous analysis found no exact answer in 1,171 cases where both hidden artist IDs differed from both endpoint artists. If the correct artists already appear together, changing the recordings within those artists could help. Recovered the original two development samples, verifying source and catalog hashes, order, artist eligibility and prior song counts. Compare the two archived MMR policies before any discovery rule. Count a position once even when the song appears repeatedly.

| Sample and list | Playlists | Correct recordings | Artist only | Artist absent from column | At least one artist | Both artists in their columns | Both in one ordered pair |
|---|---:|---:|---:|---:|---:|---:|---:|
| First · two distinct top tens · frozen | 588 | 17 | 34 | 1,125 | 48 | 3 | Unobserved |
| First · two distinct top tens · boosted | 588 | 33 | 52 | 1,091 | 78 | 7 | Unobserved |
| Second · five bridges · frozen | 583 | 6 | 17 | 1,143 | 23 | 0 | 0 |
| Second · five bridges · boosted | 583 | 10 | 27 | 1,129 | 35 | 2 | 1 |

The three recording and artist columns partition twice the playlist count. The last three columns count playlists. The first sample records ordered lists of distinct songs, so aligning list rows would invent pairs. The second sample records actual alternatives. Neither group represents an independent test. Do not compare the groups as successive cuts of one ranking.

**Upper bound.** On the 583 second-sample playlists, even perfect recording selection within the displayed artist rows could recover at most **one** exact pair, or 0.17%. Recombining artists between rows but keeping their assigned columns permits one more. We recovered zero. A system that never changes these artists has little room to improve exact reconstruction. Future research should measure whether a route proposes plausible new artist combinations before investing in recording selection.

**Artist detection.** Correct artist in either position improved on 24 playlists and worsened on 12, a net +2.06 points [0.17, 4.10]. The first sample had 42 gains and 12 losses, +5.10 points [2.70, 7.67]. Intervals use 2,000 paired bootstrap draws over 454 and 447 curator names respectively, seed 42. The diagnostic was motivated by earlier findings. Aliases, repeated inspection and several outcomes limit interpretation. No artist credit enters recommendation accuracy.

Across all off-diagonal assignments of second-sample lists, a uniform other playlist would yield 6.35 correct artist positions for boosted and 5.58 for frozen in expectation. Observed totals were 37 and 23. First-sample expectations were 17.86 and 10.68 versus 85 and 51 observed. These controls break endpoint context and preserve the marginal artist mix. They do not adjust for genre or identify causal preference. A separate all-pairs matrix calculation confirmed the second-sample counts. The original timings still apply. No model calls. Verify with `.venv/bin/python -m deployment.quality.artist_ceiling`.

## EXP-110 · A cold recording without dropping a visible warm song

[Protocol](../../../docs/cold_discovery_protocol.md) at ff8b40c · [retrieval](../../../deployment/quality/cold_discovery.py) and [selection](../../../deployment/quality/discovery_check.py) at cfccf8a · [analysis](../../../deployment/quality/discovery_report.py) · [results](cold_discovery.json) · [optional local app](../../../app/discovery.py)

The [quota comparison](../cold_quota_v1/REPORT.md) lost warm hits when previously unseen songs competed for candidate slots. Here we keep the upstream pools and first four alternatives. In bridge five we can replace a song only if an earlier row shows it in the same column. Try the left first, then the right if the left is unique. This preserves every distinct warm position. A pair can still disappear, so we count exact wins and losses separately. This targets Day 13 discovery without changing the default ranker.

**Candidates.** Use the 913,402 strictly mapped metadata-only songs outside the 85,051 warm identities. The 65,629-dimensional training vocabulary and IDF give 416,252 searchable cold vectors with 4,673,940 nonzeros. Require positive cosine on both neighboring links. The cold artist must differ from both endpoint artists and the retained middle artist. We require strict artist IDs on all three, a verified song-to-track lookup and a named artist and title. Compare ranking by endpoint cosine alone with the harmonic mean of both adjacent cosines over this same eligible set. Ties keep catalog order. No invented collaboration, exposure, neural item vector or behavioral edge.

**Evaluation.** Start with the saved boosted outputs on the second 1,000 development playlists. Seal both choices before the audio and identity comparisons. Recover the same sources with seed 42 and the original exclusions. Match every re-encoded warm query. Of the 335 previously unavailable positions, 329 had strict cold identities and six remained outside both catalogs. Keep all 2,000 positions. This display intervention leaves the saved candidate lists untouched. It does not measure a new Recall@100 or NDCG@10.

| Outcome | Original | Adjacent endpoint | Balanced tags |
|---|---:|---:|---:|
| Slates showing one cold recording / 1,000 | 0 | 832 | 832 |
| Distinct cold recordings | 0 | 692 | 614 |
| Distinct middle songs per slate | 5.142 | 5.974 | 5.974 |
| Within-slate artist diversity | .7054 | .7716 | .7718 |
| Correct visible warm positions / 1,665 | 38 | 38 | 38 |
| Correct visible cold positions / 335 | 0 | 0 | 0 |
| Exact alternatives / 1,000 | 2 | 2 | 2 |
| Mean larger loudness jump, dB | 4.799 | 5.376 | 5.483 |
| Mean larger tempo jump, folded octaves | .3175 | .3214 | .3247 |

We retained all four leading alternatives in all 1,000 cases. Five rows had no eligible repeat. Missing artist IDs blocked 45 and missing neighbor tag support blocked 118. The two selectors picked different songs on 715 of 832 changes. Neither gained or lost an exact answer. The balanced choice increased within-list diversity but exposed 78 fewer distinct cold songs than the single-sided score. The demonstration checks support and variety. It cannot show that a listener would prefer the result.

**Acoustic check failed.** After selection, join the verified MSD audio summary on song and track. For the replaced position compare the larger absolute dB difference to its two neighbors. Tempo uses the larger absolute log2 ratio after rounding to the nearest octave. Complete-case comparisons retained 817 of 832 changes across 592 curator names. Fifteen cases lacked a complete comparison for each measure. Relative to the one-sided score the balanced method reduced the loudness jump 335 times, increased it 367 times and tied 115 times. The mean change was **+0.108 dB** [−0.167, +0.370]. It missed the prespecified reduction of at least 1 dB with upper bound below zero. The tempo change was +.0033 [−.0069, +.0132] octaves. Both cold arms had numerically larger jumps than the original warm bridges. Use 2,000 paired whole-name draws, seed 42. Audio was withheld from the selectors. This remains a retrospective, selected subset of a previously examined sample. Neither track-average loudness nor tempo measures actual transitions, playback normalization or subjective coherence.

**Cost and decision.** Mac CPU preparation took 13.10 seconds once. Sparse buffers used 52,419,728 bytes. Peak selection-process RSS including index construction and archive recovery was 1,506,000,896 bytes. Shared retrieval and both selectors together took 8.48 ms median and 13.17 ms p95 across all requests, 13.86 ms p95 on changes. This excludes original recommendations, evaluation and UI. Use the isolated example to show a real metadata-only intermediary and an explicit fallback. Keep the primary app unchanged. No accuracy or smoothness claim, model promotion, expanded cloud index or participant collection.

In this private checkout, `.venv/bin/python -m deployment.quality.discovery_report` checks the saved choices and aggregates without rerunning retrieval. Only in a fresh authorized workspace with the earlier ledgers, use `umask 077`, then the modules `deployment.quality.discovery_check --select` and `deployment.quality.discovery_report --record` in that order. Each refuses to replace its output. [Selector](../../../tests/test_cold_discovery.py) and [reconciliation](../../../tests/test_discovery_report.py) tests cover missing metadata, column repeats, identity drift, the difference between position and exact loss, audio comparisons and the recorded result.
