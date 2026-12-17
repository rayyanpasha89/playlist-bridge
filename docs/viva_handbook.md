# Playlist Bridge · Technical viva handbook

## Lead with the decision | Slides 1–2, 13
### Give me the project in twenty seconds.
A creator chooses the first and last songs. My system suggests five ordered pairs for the middle. I tested how often it recovers the historical choices, and I let people inspect and edit the alternatives. My recommendation is a small private trial once rights are clear.

### Which score should I quote first?
For the frozen later check, 199 of 2,000 positions were recovered at 100, or 9.95%. Both answers survived for 33 of 1,000 playlists. Zero of those playlists got an exact pair in five rows. My strongest matched development gain was a separate +4.15 percentage points. I keep those statements separate.

### Why is the score so low?
There is one recorded answer per gap among tens of thousands of tracks. Some answers are absent, many lack enough context and the two songs must also land in the right order. Even a plausible alternative receives zero. That explains the difficulty. I still have to take the measured misses seriously.

### What is original about the work?
I conditioned on a destination as well as an opening, kept two positions distinct, measured losses all the way to the visible rows and made a request inspectable. I tested the tension between better individual ranks, diversity and finishing the whole pair. The underlying algorithms have established names and prior uses.

### What would change your conclusion?
Independent later data could show better ordered recovery. A consented, randomized test could show that more creators finish useful mixes. Either could also show harm. I would stop if rights, latency, errors or concentrated exposure failed their agreed limits.

### How do I navigate questions quickly?
Use slides 14–16 for losses, metrics and representations. Use 17 and 21–22 for unsuccessful challengers, 18–20 for services and targets, 23 for the concrete song trace and 24 for deployment. Return to 13 to wrap up.

## Where the data came from | Slides 3–4
### What does a row mean?
Art of the Mix supplies ordered, human-created playlists. A position is one occurrence in a playlist. The Million Song Dataset supplies recording and artist identities and some descriptors. Last.fm supplies tags. A playlist inclusion is implicit positive evidence. Missing songs and unchosen alternatives are not recorded dislikes.

### How much survived cleaning?
Of 1,393,651 training positions, 622,152 had known IDs (44.64%), 613,454 had strict metadata matches and 540,366 had tags. Only 28,417 of the 70,940 training playlists contained a complete four-song window. We counted 81,330 windows and 80,161 unique sequences. Positions, windows, playlists and distinct songs have different denominators.

### Why not drop unknown songs and join the rest?
If A, unknown, C becomes A, C, I have invented an edge. I split the run at the unknown. Membership can still say A and C were on the same playlist. It cannot say they were adjacent. The training audit found zero mismatches against the supplied contiguous segments.

### What did exploration reveal about rare tracks?
Every one of the most supported 2,500 tracks appeared in a four-song training window. For ranks 50,001–85,051 only 7,498 of 35,051 did. The historical catalogue is very uneven. This motivates simpler fallbacks and separate cross-artist and cold-start checks.

### How do you handle different editions?
I preserve exact catalogue identifiers and strict joins for descriptors. I do not match a recording using only similar title text. Search can suggest a spelling, but the user chooses a specific record. The two Apple editions were verified independently. The preset’s album names differ, so they are offered separately.

### How do you treat missing modalities?
Retain the candidate and mark missing evidence. For example, blank tempo or invalid nonpositive duration is unavailable. A blend can redistribute weight over supported components. A learned model can handle missing values. Treating every missing descriptor as a measured zero would change distances.

## Protecting the evaluation | Slides 4, 8–9
### Why use time order?
A random split can teach the model about later behavior. I used 101,343 playlists ordered as 70,940 training, 15,201 validation and 15,202 test. Popularity, memberships, graph edges, behavioral representations and training-only weights come from eligible history. I check repeated windows and separate the release evaluation. Metadata can still contain later knowledge.

### How does the task avoid leakage?
Only opening A and destination D are inference inputs. B and C are hidden. I never insert the true targets into a candidate set to make scoring easier. I keep unavailable targets in the denominator. Multiple windows from a playlist can be correlated, so I use source-aware sampling and paired comparisons.

### Which populations can I compare?
The original 450 development queries have popular endpoints. Separate validation samples of 1,000 each compare the reference and Wider search. The historical frozen check has 1,000 later playlists. V2 uses an internal training period with 1,322 checks. Each comparison holds its population and budget fixed. Do not sort those headline percentages into a single leaderboard.

### Why not try the V2 winner on the old test?
Seeing performance changes model decisions. Repeated access would turn that test into development data. The old release and 15 bound code files remain frozen. I kept 1,563 unused validation sources closed. This V2 work cannot support a release decision.

### What exactly would a V2 release require?
Before any new evaluation, register a new independent period, sampling rules, estimand, minimum useful effect, sample size, confidence method, product guardrails and stopping rule. Freeze artifacts and candidate budgets. Evaluate once and retain failed cases. The training comparison already used earlier research data.

### What risk remains after chronological splitting?
A later tag or retrospective descriptor could make an earlier song look easier to identify. Creator names can alias or collide. A dataset of volunteered playlists favors particular people and eras. A prospective, rights-cleared catalogue and observed impressions would address different parts of that problem.

## Representing a song | Slides 5, 16–17
### What is an embedding?
An embedding is a learned list of numbers. Items with similar evidence can have nearby vectors even when their titles share no words. The playlist view comes from co-membership. The tag view comes from descriptions. In the warm reference each contributes 64 dimensions before a 128-dimensional learned item projection.

### What are TF-IDF and SVD?
Term frequency measures how much a tag describes one song. Inverse document frequency downweights tags common across songs. I fit the tag vocabulary on training tracks with at least three occurrences across documents. Truncated singular value decomposition approximates a sparse matrix by a low-rank product UΣVᵀ. This keeps the strongest shared patterns while compressing the data.

### What does the neural network learn?
A multilayer perceptron (MLP) uses both endpoint representations to predict two different query vectors. The score for song i in gap j is qⱼ · vᵢ. Sampled cross-entropy minimizes −log(exp(s⁺)/Σ exp(s)) among the positive and sampled alternatives. The frozen run used seed 86, ten epochs and batches of 512. A score is not a calibrated probability.

### Why use inner product instead of cosine?
Cosine divides the dot product by both lengths. They give the same order for equal positive item lengths. A small group of 260 tracks had norms affected by the normalization floor, so the two searches changed some rankings. I serve the scoring rule that was evaluated.

### Why not the Transformer?
The masked model had 298,752 parameters versus 164,352 for the MLP. Alone it found 116 versus 112 of 900 at 100. With creator and tag fusion it found 155 versus 158. A gain in one component did not transfer to the full pipeline. The difference is descriptive.

### What does the map mean?
The Lab centers the item vectors for the union of both gaps plus the endpoints. Principal component analysis chooses orthogonal directions of greatest variance. The two displayed axes retain only part of that variance. Distances on the map are approximate, local to that request, and do not determine the ranking.

## Stage 1 · finding candidates | Slides 5, 14
### How do the methods differ?
MostPop orders by training playlist support. BM25 scores token overlap, with rare words worth more, saturation for repeated terms and adjustment for document length. The classroom service used k1 = 1.2 and b = 0.75. Searching title and artist found 64 of 900 at 100. Text is useful for identity lookup but titles can miss musically related tracks.

### What are HNSW, FAISS and OpenSearch?
Hierarchical navigable small world search walks a graph of nearby vectors. Sparse upper layers jump across the space and denser layers refine the neighborhood. FAISS is a vector indexing engine. The recorded OpenSearch configuration used inner product, M = 16, construction breadth 128 and search breadth 1,024. Wider exploration spends more time to miss fewer neighbors.

### Did approximate search cause the quality problem?
At 100 the recorded HNSW and exact vector routes both had 112 hits. Neighbor overlap was 99.90%. Index fidelity measures agreement with exact search. Recommendation recall measures recovery of the recorded song. A highly faithful index can still serve a weak representation.

### How do you use a graph?
A directed edge counts observed next songs. For the first gap I follow edges from A. For the second I look backward into D. A shared playlist is weaker evidence than direct adjacency. Adamic–Adar discounts common neighbors by inverse log activity, so a prolific curator contributes less than a selective one. Personalised PageRank diffuses evidence with returns to the seeds. The earlier gain in joint hits was uncertain and cost more time.

### What is reciprocal rank fusion?
RRF adds 1/(60 + rank) for each list containing a candidate. An absent song contributes zero. This combines lists on different score scales. Three-way classroom fusion lost 38 of 112 vector hits and gained 33, leaving 107. Only 24 playlists retained both targets. A fixed budget turns some extra evidence into displacement.

### Which retrieval path is live?
Balanced uses exact local neural search and transitions. Wider search combines neural, shared creators, tags, playlist overlap, artist patterns, directed transitions, one-song gaps and popularity. BM25, hosted HNSW and Neptune results in Evaluation are archived.

## Stage 2 · ranking and explanations | Slides 6, 16, 23
### Why use a second stage?
Expensive features are more practical on a small list. In the classroom comparison I kept 450 × 2 × 100 = 90,000 entries fixed. An improved ordering then says something about the ranker. Wider search is a different intervention because it changes who enters the final hundred.

### What did the transparent blend do?
Min–max scaling uses (x − min)/(max − min) within the candidate set with guards for missing or constant evidence. The five weights are 35% neural, 30% shared creators, 15% tags, 10% Cornac pairwise ranking and 10% original rank. Missing support changes effective weights. The displayed bars are actual additive terms. They do not establish causal importance.

### What is Cornac BPR?
Cornac is a recommender library. Bayesian personalized ranking trains factors to put an observed choice above a sampled alternative. Its core loss is −log σ(score positive − score alternative), plus regularization. A sampled negative might have been an acceptable song. BPR alone reached 13 hits at ten here. A conventional SVD factor control found 10 of 900 at 100.

### What about learned ranking?
Logistic regression forms a weighted sum and maps it through a sigmoid. It reached 40 hits at ten. A histogram gradient booster bins feature values and fits small decision trees in sequence to reduce residual loss. The serving challenger uses 46 features, 80 boosting iterations, a learning rate of .08 and at most 15 leaves. The logit orders songs. I did not compute additive tree attributions.

### Why not transfer the best tree or use a listwise network?
The transfer experiment could score 78,727 of 90,000 classroom entries. Its input distribution differed from training and it did not solve ranking. The separate listwise network normalized scores over a gap’s competing candidates and masked padding. Its NDCG change was negative. Training on retrieved positives alone also changes which examples teach the model.

### What changed in the classroom results?
Raw search had 31 hits at ten. Basic pairing gave 29 in distinct columns. The blend reached 41. The NDCG gain versus raw was .00373 with a 95% interval from −.00227 to .00994. I cannot rule out no gain.

## Stage 3 · pairs and exposure | Slides 7, 14, 23
### How do two rankings become one bridge?
Take the first 100 from each gap. Cross them, exclude identical middle songs and prefer smaller rank products. The score is −ln(rB) − ln(rC). A pair ranked 2 and 3 has product 6. This baseline has no learned middle-link score. A later experiment explicitly added one.

### Explain maximal marginal relevance.
From the first 100 pairs choose five greedily. Relevance for raw rank r is 1 − (r − 1)/99. Subtract .25 times the maximum Jaccard overlap with an already selected artist set. Jaccard is intersection size divided by union size. Sharing one of three distinct artists costs about .0833. Pick the highest remaining score and update overlaps.

### Does MMR guarantee ten different songs?
No. The same artist or track can remain when relevance wins. In the example the same first song appears in all five alternatives. The optional No repeats policy recombines the top distinct columns. It raised visible playlists from 40 to 55 on a separate check but lost both previous exact pairs and gained one. The choice is explicit.

### How do you measure variety and bias?
Artist intra-list diversity (ILD) averages 1 − Jaccard over the ten combinations of five pairs. Novelty averages −log₂(training frequency share). Track coverage is unique tracks divided by catalogue size. Artist Gini measures unequal counts. For counts x sorted increasingly, it is Σ(2i − n − 1)xᵢ / (nΣxᵢ). Gini zero means equal exposure. The artist universe must stay fixed.

### What did reranking cost?
Classroom ILD rose from .464 to .640. One fewer playlist contained any correct position, 19 to 18 of 450. Top-ten artist Gini stayed .9872. Local variety does not establish fairness across the catalogue. The fifth-row discovery option increased tail-bearing pages from 225 to 621 of 1,000 in a separate check.

### Why not claim debiasing with inverse propensity scores?
We lack known probabilities that each song was shown. Dividing by popularity is only a sensitivity analysis. A causal estimate needs logged exposure probabilities, overlap and a credible design.

## Metrics and uncertainty | Slides 8–9, 15, 20
### What does Recall@100 mean?
For Q queries add the indicators that the correct B and C are in their respective first 100, then divide by 2Q. One of two gives 50% for a single query. Hit rate equals recall per position with one positive. Query hit rate instead asks whether either position survived. Recall@10, 50, 100 and 500 are different budgets.

### What is precision when there is one correct answer?
Precision@10 = hits / (2Q × 10). It cannot exceed .10 here. The classroom blend gives 41/900 = 4.56% position hits and 41/9,000 = 0.456% precision. Ten distinct songs in each ordered column can extend beyond the first five displayed rows.

### Explain MAP, MRR and NDCG in one example.
A hit at rank four earns reciprocal rank 1/4. Average precision is precision at the sole positive, also 1/4. Their means are MRR and MAP. Discounted gain is 1/log₂(1 + 4) ≈ .431. The ideal gain is one, so normalized discounted cumulative gain is the same here. A rank beyond the cutoff earns zero.

### When is a playlist recovered?
Joint retrieval needs both answers in their own pools. Visible success needs at least one correct slot anywhere in five rows. Exact@5 needs the ordered pair together on the same row. These last two use Q as denominator. A correct first song alone earns a visible success and fails exact recovery.

### Why use a paired cluster bootstrap?
Compare both systems on the same playlist before resampling. For repeated creators, draw creator-name clusters with replacement and include their playlists together. Recompute the weighted difference each time. Use the 2.5th and 97.5th percentiles of 2,000 draws. The original classroom uncertainty used paired queries. A confidence interval is conditional on this method, sample and assumptions.

### What does zero out of 1,000 mean?
It is a measured zero. Under independent Bernoulli trials the rough 95% upper rule is 3/n, here 0.3%. Repeated creators weaken independence, so that illustration is not a formal clustered bound. Zero successes also make an ordinary empirical bootstrap uninformative.

## V2 · what really changed | Slides 17, 21–22
### What did the preregistered training experiment test?
The prefix used 56,752 playlists and 74,520 tracks. One window per source supplied 3,963 supervision cases in four time blocks. Rolling snapshots used only earlier interactions. The next 1,322 cases supplied all 2,644 targets, including 382 outside the catalogue. The primary comparison was combined features against matched context.

### Why refresh the history?
Recent activity and one- and two-step evidence might capture new sequences. I added directional track and artist backoff, recent counts, two-sided support and playlist diffusion. The original lists reached 806 positions, expansion 854, directed evidence 1,134 and the final union 1,451. The broad lists were available to all arms.

### How did you include lyrics and audio?
The earlier academic word-count representation used TF-IDF and 64-dimensional SVD on prefix data. It covered 35,102 tracks. V2 added lyric similarities and differences in tempo, loudness, duration, key and mode. Tempo comparison accounts for double-time relationships. These are existing acoustic descriptors. I had no licensed waveform corpus or ordered lyric text for new encoders.

### Was training fair between models?
All arms used the same naturally retrieved positives and one-in-32 sampled negatives, seed 42. The trees used 80, 105 and 121 features. Fitting used 1,101,714 examples with 4,552 positives. I scored every candidate at checking. I did not use sampled negatives as the evaluation universe.

### Did the improvement justify adoption?
Context retained 443, sequence 455 and multimodal 461 of 2,644. The primary gain was +0.68 percentage points [−0.22, +1.54]. It missed the one-point margin and the positive lower bound. Exact@5 fell from five to zero. This is a useful negative result and no reason to change the release.

### Why is 54.88% not the target score?
It is the union before truncation, averaging 4,420 candidates per position. Of 2,644 targets, 382 were unavailable, 811 more never entered that union and 990 were lost at the cut. We needed 1,322 hits and retained 461. The next hypothesis is to train on harder competitors near the boundary.

## Joint prediction and the example | Slides 10, 21–23
### Did the pair decoder help?
I added ln(1 + forward count) and half ln(1 + shared playlists) to the negative log rank product. The multimodal pools were unchanged. Visible recovery rose from 45 to 49 of 1,322, a gain of 0.30 points [−0.15, +0.79]. Exact stayed zero. Diversity rose from .703 to .735, while coverage fell from 6.78% to 5.97%. It missed the gate.

### Where did both songs disappear?
In the V2 combined arm 453 complete answers were present before the cut. Only 91 stayed in both hundreds. Eleven reached the pair shortlist, one was in the raw first five and zero reached the diversified screen. In the earlier 450-query classroom run the separate funnel was 390 → 83 → 24 → 5 → 0.

### Can you show a real calculation?
For Fake Plastic Trees to The Scientist in Balanced, the first pick ranked 758th by neural search and first by directed neighbors. Its RRF score is 1/818 + 1/61 ≈ .017616. It ranked third by fusion. The five weighted terms were about .20552, .30000, .15000, .00000 and .09487. They add to .75039 and place it first.

### What about the second or a rejected song?
The second winner moved from tenth to first, scoring .66339. The first and second lists contained 1,167 and 1,124 distinct candidates. In gap one a song at neural rank 44 had no graph vote and finished 101st in fusion. It received no blend score. Missing evidence is shown as unavailable.

### Why did a bridge with no middle transition win?
The endpoint transitions appeared four and two times. The middle transition had zero observations. The independent rank product uses two first-place songs. Neither this fact nor a shared artist proves smooth audio. The fifth option rose from ninth under the artist rule.

### How well do you generalize across artists?
Across 1,171 additional development playlists where both hidden artists differed from the endpoints, recall rose from 9.78% to 13.62%. Joint hits rose from 31 to 43. Neither method recovered an exact pair. That is a central product risk.

## Architecture, speed and operations | Slides 10, 18–20, 24
### What executes when I click?
The local browser sends two catalogue keys and a policy. A loopback-only server validates them, admits one inference worker and returns five checked pairs. The trace inspector replays the same request under a lock and verifies the winners against the response. Cached model timings belong to the original build. The browser changes views without a new inference request.

### What if a component fails?
Busy or timed-out inference returns labelled popular choices. Those have no pretend ranking trace. A failed request preserves the previous result when rebuilding the same pair. The separate Studio offers tag search when the user has no known songs. The public and offline editors use a separate browser scorer. No private hosting is needed for them.

### What did AWS actually verify?
OpenSearch held 85,051 documents with vector flags. Neptune held 175,722 vertices and 2,868,316 directed edges. All 900 checked adjacency lists matched. Remote search with a local graph snapshot measured 531.06 ms p95. These separate checks do not establish a joint in-network deployment, current uptime, cost or production latency.

### How did you make retrieval faster?
Score the whole warm catalogue, find the cutoff and sort the survivors with deterministic catalogue tie handling. In 200 paired runs the ordered choices and explanations matched. Retrieval p95 went from 17.47 to 3.58 ms. Speed parity cannot establish recommendation quality.

### What did the user see?
On 24 different uncached Balanced builds, the new app measured 48.6 ms median and 49.1 ms p95 to two animation frames after the rows appeared. Model p95 was 7.954 ms, verified replay 15.004 and handler 24.021. Percentiles cannot be added. This excludes loading models, network deployment, provider playback and the decorative reveal. No full-service latency claim follows.

### What passed the signed goals?
The frozen model passed recall gain, track coverage, artist diversity gain and the ranking-loss guard after diversity. NDCG gain and artist Gini reduction missed. Deployed p95 under 150 ms is unmeasured. Four of six measured checks passed, with a seventh open.

## Product, rights and future work | Slides 11–13, 24
### Who might pay for it?
A playlist platform, radio producer or editorial team could pay for an authoring tool or integrate a recommendation API. A curator might value time saved and control over transitions. A licensed catalogue, inference cost and willingness to pay all need verification. The current public editor demonstrates a workflow.

### What is the real success metric?
I would randomize consented creators to suggestions or the same manual editor. Use the first eligible session and a confirmed four-song save within 30 minutes. Include timeouts and abandonment. Watch completion time, edits, repeat use, error rate, exposure and rights complaints. Decide the minimum lift and stopping rule before enrollment. There are no participant results.

### How does the financial example work?
Required extra saves = monthly incremental cost / value per extra saving session. Under the assumptions ₹1,000 / ₹5 = 200 saves. Among 10,000 eligible sessions that is a two-point absolute increase, for example 10% to 12%. Savings could be zero. Do not equate a save to revenue without evidence.

### What can I play?
An official Apple Music frame offers two verified public studio editions by explicit choice. Both preview clocks advanced during testing. The preset albums differ. I do not silently substitute versions. Other tracks use a user-confirmed authorized local file or an external search without sending song details. No bundled recordings, commercial clearance or full catalogue streaming.

### How would you scale and monitor it?
Version the model, vocabulary and indexes together. Load worker replicas behind a private API. Use bounded parallel search and graph reads, short timeouts and versioned cache keys. Monitor p50, p95, errors, missing features, candidate fill, exposure and drift. Shadow a candidate, canary after approval and roll back on regressions. Memory, replicas, index refreshes, network and rights all affect cost.

### What would you do first after the defense?
Resolve catalogue and playback rights. Collect independent evaluation data under an approved protocol. Test hard negatives, cross-artist retrieval and a pair-aware objective with visible and diversity guardrails. Only then consider a small consented trial. The frozen model and the reserved sources stay untouched.

**Evidence map** See the instructor matrix, technical report, playback record, EXP-123–125 report and the local verification record in the offline package.
