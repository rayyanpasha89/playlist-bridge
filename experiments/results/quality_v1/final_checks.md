# Playlist Bridge · What the new models changed

**December 17, 2026 · EXP-114 through EXP-119 · Rayyan Pasha**

**Decision.** Keep the frozen warm-v1 reference and the existing local ranking options. The new encoders found more songs deep in the lists but did not consistently improve early ranking. A new display option gives the editor ten different songs. It lost both earlier exact pairs and gained one different pair, so keep it optional. [Studio](../../../docs/studio.md) never needs a lyrics file.

## Which evaluation answers which question?

| Comparison | Inputs | What stayed fixed |
|---|---|---|
| EXP-114, 115 and 117 | Internal training check, 1,322 source playlists and 2,644 hidden positions | Eight retrieval sources, top 100 per gap, rank product, distinct tracks, artist MMR .25. Count 382 unavailable targets as misses. |
| EXP-116 | Original classroom development set, 450 playlists, 900 positions | All 90,000 entries from EXP-111. Count 64 unavailable targets as misses. |
| EXP-118 | Two existing development blocks, 2,000 playlists and 4,000 positions | Read both policies from the archived ledgers. Never drop a difficult request. |
| EXP-119 | First block only, 1,000 playlists and 2,000 positions | Same first pair and distinct top-ten songs per slot. Only the displayed combinations and order can change. |

The frozen [later evaluation](../protected_evaluation_v1_mps/REPORT.md) remains closed. No new validation sources, listener observations or cloud calls were needed. These samples have been inspected before. The internal cohort also contributed to an earlier full-training fit. For that reason the internal comparisons use the time-restricted EXP-88 controls. The development challenger trained on all 5,285 sources cannot be compared against its own training examples.

## EXP-114 and 115 · Lyrics and playlist walks

[Protocol 5a2b2bd](../../../docs/encoder_protocol.md) · [features](../../../deployment/quality/music_encoder.py) · [fit](../../../deployment/quality/music_fit.py) · [check](../../../deployment/quality/music_check.py) · [aggregates](music.json)

The Art of the Mix prefix supplies behavior for 56,752 playlists and 74,520 songs. Later training windows provide 3,963 supervision sources and 1,322 subsequent checks. Strict recording IDs join 35,102 of the 74,520 songs to the 210,519-record academic musiXmatch training archive. The initial full catalog inventory of 39,766 matches out of 85,051 concerns a different cutoff. The archive contains word counts. They discard order, structure and context. We fitted sublinear TF-IDF and a 64-dimensional truncated SVD only on prefix matches. The components explain 14.36% of the transformed variance. Missing endpoints and candidates have explicit availability flags. The supplier’s vocabulary and metadata are retrospective. A locally pinned digest checks subsequent copies of the HTTP download. It cannot authenticate its original source or confer commercial rights.

A separate sparse encoder walks from a song to playlists containing it and back to their distinct songs. It downweights very long playlists, removes self-return before a second round and supplies popularity-adjusted and two-sided evidence. All three new histogram gradient boosters use the same 919,524 sampled training rows, including all 2,592 naturally retrieved positives. The historical control matches the sample counts and sampling procedure. The new arms share one sample digest. Each uses 80 iterations, learning rate .08, 15 leaves, minimum leaf size 100 and L2 of 2. Total preparation and fitting took 87.62 s with peak process RSS of 2.07 GB.

| Predictor | Hits@100 / 2,644 | Both@100 / 1,322 | Hits@10 | P@10 | NDCG@10 | MRR@10 | Exact@5 / 1,322 | Cross hits@100 / 1,968 | Local p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| EXP-88 control | 437 | 88 | 111 | .00420 | .01941 | .01268 | 1 | 270 | 12.45 |
| Add lyrics | 436 | 87 | 117 | .00443 | .02108 | .01420 | 2 | 271 | 15.27 |
| Add walks | 450 | 96 | 107 | .00405 | .02027 | .01415 | 1 | 285 | 19.64 |
| Add both | 455 | 97 | 103 | .00390 | .01878 | .01273 | 1 | 287 | 19.88 |

**Primary comparison.** Adding both improved Recall@100 from 16.53% to 17.21%, a gain of +0.681 percentage points with paired 95% interval [−0.001, +1.437]. There were 52 wins, 36 losses and 1,234 ties. The gain fell below the required point, the lower bound was negative and early ranking weakened. Joint recall improved by +0.681 points [+.076, +1.286] but the two policies each displayed only one exact pair, on different playlists. The observed NDCG change was −.00063 [−.00421, +.00305].

- **What lyrics contributed.** Adding lyrics alone lost one position at 100 while gaining six at ten. Its NDCG change was +.00168 [−.00040, +.00385]. Adding them on top of the walks gained five positions at 100, +.189 points [−.189, +.567]. No dependable incremental gain follows. As a separate search, positive lyric similarities found only 7/2,644 positions, two outside the original union, and zero complete pairs. Only 1,038 positions had both a covered target and at least one covered endpoint. That smaller number never replaces the denominator.
- **Exposure.** Control to combined changed artist diversity at five from .706 to .701, tail share at ten from 6.80% to 6.69%, catalog coverage from 6.46% to 6.34% and artist exposure Gini from .9714 to .9744. Private embeddings, word counts and models stay outside the repository.

## EXP-116 · Would the stronger ranker rescue the classroom lists?

[Protocol 6d63271](../../../docs/transfer_protocol.md) · [implementation](../../../deployment/quality/transfer.py) · [aggregates](transfer.json)

The EXP-84 predictor could score 78,727 of 90,000 entries using its eight-channel features. All other entries kept their precise position in the blend. The original 107 retrievable positions and 24 jointly reachable playlists thus remained fixed. The extra local ranker measured 13.82 ms p95 and decoding with diversity 1.15 ms p95, separate from retrieval service latency.

| Policy | Hits@10 / 900 | NDCG@10 | Visible playlists / 450 | Exact@5 | Artist diversity | Tail share@10 |
|---|---:|---:|---:|---:|---:|---:|
| Blend | 41 | .02465 | 19 | 0 | .464 | 2.82% |
| Transfer | 41 | .02337 | 19 | 1 | .619 | 1.27% |
| Blend with MMR | 41 | .02429 | 18 | 0 | .640 | 2.82% |
| Transfer with MMR | 41 | .02330 | 16 | 1 | .705 | 1.27% |

Before MMR the primary NDCG change was −.00127 [−.00665, +.00410] with 19 wins, 21 losses and 410 ties. The one exact pair did not improve the number of successful playlists. After MMR the change in visible success was −.44 points [−1.64, +.70]. In the 327 different-artist cases early hits went from 16 to 18 but visible playlists after MMR fell from seven to six. Use the original classroom ranking comparison. Its raw fusion baseline had 31 early hits, versus 29 after simple pairing and 41 for the blend.

## EXP-117 · Learning the whole list

[Protocol c73156e](../../../docs/listwise_protocol.md) · [training](../../../deployment/quality/listwise_fit.py) · [evaluation](../../../deployment/quality/listwise_check.py) · [aggregates](listwise.json)

Learn one score per candidate with a softmax over all natural competitors for its gap. Training used 2,373,011 entries from 2,592 retrieved-positive slots. Mask padding before normalization. Apply the fixed transforms and standardize on supervision rows only. The 90 inputs combine context and playlist walks, without lyrics. The 64 and 32 hidden units use SiLU and .1 dropout after the first hidden layer. Three fixed seeds each ran eight AdamW epochs at .002 on MPS. Average the logits. The full process took 78.71 s, including 72.34 s preparation, with peak process RSS 2.83 GB. The control here is the stronger EXP-88 restricted context tree, distinct from the EXP-114 control.

| Run | Hits@100 / 2,644 | Both@100 / 1,322 | Hits@10 | NDCG@10 | Exact@5 / 1,322 | Cross hits@100 / 1,968 | Local p95 ms |
|---|---:|---:|---:|---:|---:|---:|---:|
| Context tree | 459 | 96 | 137 | .02518 | 3 | 294 | 14.91 |
| Seed 42 | 454 | 91 | 136 | .02596 | 2 | 297 | 21.09 |
| Seed 43 | 464 | 103 | 128 | .02319 | 1 | 298 | 20.82 |
| Seed 44 | 464 | 99 | 145 | .02571 | 3 | 299 | 20.98 |
| Mean logits | 466 | 98 | 134 | .02487 | 4 | 303 | 21.80 |

The primary NDCG change was −.00031 [−.00436, +.00359], with 73 wins, 76 losses and 1,173 ties. This missed the +.002 improvement and positive lower bound requirements. Recall changed by +.265 points [−.492, +1.059]. Artist diversity changed from .699 to .697, tail share from 5.82% to 7.32%, coverage from 5.87% to 6.16% and Gini from .9728 to .9720. Keep the ensemble decision. Selecting the best seed after inspecting these outcomes would invalidate the comparison. The loss, architecture, and feature set changed together.

## EXP-118 · How much history do the endpoints share?

[Protocol a14079b](../../../docs/endpoint_support_protocol.md) · [archive analysis](../../../deployment/quality/endpoint_support.py) · [both samples and full metrics](endpoint_support.json)

Use only binary training membership to decide whether the two chosen songs appeared in any playlist together. This ignores order and distance. Count each training playlist once. The indicator is available before inference.

| Endpoint history | Playlists | Known targets | Reference hits@100 | Deep hits@100 | Deep both@100 | Deep P@10 | Deep NDCG@10 | Deep exact@5 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Shared | 220 | 378/440 | 122/440 | 158/440 | 51/220 | .01318 | .06002 | 3/220 |
| No shared playlist | 1,780 | 2,940/3,560 | 350/3,560 | 480/3,560 | 90/1,780 | .00441 | .02168 | 1/1,780 |
| All | 2,000 | 3,318/4,000 | 472/4,000 | 638/4,000 | 141/2,000 | .00538 | .02590 | 4/2,000 |

The Deep search recall gap was +26.49 points on the first block and +18.43 on the second. Pooled recall was 35.91% versus 13.48%, a difference of +22.43 points [+16.35, +28.17]. This clears the directional diagnostic. Shared cases were only 11% of requests. Their endpoints averaged 94.83 playlist occurrences versus 39.93. Both endpoints had the same known artist on 49/220 versus 79/1,780. Both were in the top 2,500 on 80/220 versus 69/1,780. Popularity, artist and missingness differ. Show the factual count. Do not filter the sample, attach a probability to a live pair or use this as a causal explanation.

## EXP-119 · Can ten slots offer ten different songs?

[Protocol b23d52d](../../../docs/distinct_protocol.md) · [shared rule](../../../deployment/quality/distinct.py) · [archive check](../../../deployment/quality/distinct_check.py) · [results](distinct.json)

Keep the first Deep search pair. For each remaining row use the highest unused songs from the archived distinct top tens. If both gaps request the same song, give it to the side with the larger rank drop to its next unused song. The opening side wins ties. This requires no additional model call. Both top-ten sets remain unchanged. The original 317 hits at 100 out of 2,000 stay fixed.

| First development block | Deep search | No repeats |
|---|---:|---:|
| Playlists with a visible correct position | 40/1,000 | 55/1,000 |
| Visible positions | 42/2,000 | 59/2,000 |
| Visible different-artist positions | 14/1,433 | 23/1,433 |
| Exact ordered pairs | 2/1,000 | 1/1,000 |
| Unique tracks per five rows | 5.124 | 10.000 |
| Artist diversity at five | .69188 | .87060 |
| NDCG@10 | .02522 | .02537 |

Primary gain +1.50 points [+.60, +2.50], 19 playlist wins, four losses and 977 ties. Both previous exact pairs disappeared. One new exact pair appeared. The exact-match guard failed. NDCG changed +.00015 [−.00074, +.00091]. The constraint held on every request, with .0083 ms p95 for selection alone. The display exposed 3,273 different songs, with 9.66% tail slots and artist Gini .9733. The original display archive lacks full IDs for a matched exposure comparison. EXP-96's [column-only control](assignment.json) had 59 visible positions and two exact matches with 7.742 unique songs on average. Its different constraint prevents any claim that ten distinct songs maximize recovery. Offer No repeats by explicit choice for variety.

## Interpretation and verification

All intervals here are paired or grouped percentile bootstrap intervals with 2,000 draws and seed 42. The training trials and EXP-119 use whole playlists. EXP-116 uses whole creator groups. EXP-118 resamples whole creator groups jointly across both strata, recomputing each denominator. The last two preserve dependence among playlists with the same recorded creator name. They cannot resolve identity ambiguity or prior exposure. Rare exact counts, exploratory secondary comparisons and repeatedly used cohorts limit the conclusions. All local model timing columns exclude the browser and shared services. [EXP-120](../studio_v1/REPORT.md) measures the editor separately.

Run the [read-only verification](../../../docs/studio.md#verification) to check source bindings, model files, ledger hashes and the browser rows. The earlier run files are write-once. Existing weights and private ledgers are unnecessary for reading the aggregate tables. No raw lyrics, track-level results, participant data or cloud identifiers belong here.
