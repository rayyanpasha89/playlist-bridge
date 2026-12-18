# Playlist Bridge in a ten-minute viva

Rehearse these twelve questions in four rounds. On the day, let the examiner lead. Answer in two sentences, then pause. Use the follow-up only if they ask. The slide numbers refer to the [short presentation](timed_defense.md). For more detail use the [72-question handbook](viva_handbook.md) and the [experiment stories](experiment_stories.md).

## 0:00-2:00 / The problem, data and training

### 01 / What problem does the app solve?

**Say** I might know how I want a playlist to begin and end, but spend time searching for the two tracks in between. I suggest five ordered pairs. The creator can keep one song, change the other and save the result.

**If pressed** A next-song system can ignore the destination. On 450 development playlists, substituting a comparable ending reduced Recall@100 from 17.56% to 10.56%. The seven-point difference had a 95% interval of 5.00 to 9.33 points.

**Show** Slide 2. Point from the question marks to the app goal.

### 02 / Where did the data come from? What did you clean?

**Say** Art of the Mix supplied human playlist order. I matched recording and artist IDs against the Million Song Dataset and used Last.fm tags for descriptions. When a song was unknown, I split the sequence to avoid teaching a false transition.

**If pressed** Only 622,152 of 1,393,651 training positions had IDs. A missing tag is different. I can keep a known track and mark that feature missing. Removing 1,169 duplicates from 81,330 valid four-song sequences left 80,161.

**Show** Slide 3. Sketch A, an unknown song and C. There is no observed direct link from A to C in that example.

### 03 / How did you train without leaking the answers?

**Say** I sorted 101,343 playlists by date. The oldest 70,940 taught the system. I set aside 15,201 for development and 15,202 for later testing. Only a defined sample of each supplied evaluation questions.

**If pressed** I hid the middle two songs. Training playlists supplied all behaviour features. I compressed playlist and tag patterns into 64 numbers each. A small neural network learned separate predictions for the two gaps. Some descriptions may have been added later, so the historical metadata is imperfect.

**Show** Slide 4. Point across the top. Training happens ahead of time.

## 2:00-5:00 / The three stages

### 04 / How can a song ranked 758th reach third?

**Say** In Balanced, one list uses the model’s vector score and another counts songs that followed the opener. This song came first in the second list. Reciprocal rank fusion rewards good positions in either list and lets evidence add up.

**If pressed** I add 1 ÷ (60 + rank) for every list containing it. Here 1 ÷ 818 + 1 ÷ 61 is about 0.017616. That placed it third. In the separate classroom test, adding text and graph evidence to vector search gained 33 answers but displaced 38 at a fixed cutoff.

**Show** Slides 5–6 or Lab → Retrieval. A song at merged rank 101 misses the top 100 and receives no second-stage score.

### 05 / What does ranking add? What are the five clues?

**Say** Retrieval decides which songs get a closer look. Ranking decides which of those should appear first. Scaling five signals and weighting them moved our example from third to first. Its 0.75039 is a ranking score.

**If pressed** The blend assigns 35% to neural similarity, 30% to shared creators, 15% to tags, 10% to learned preferences and 10% to prior rank. It redistributes missing weights. On identical classroom candidates, raw fusion had 31 hits at ten, simple pairing had 29 and the blend had 41.

**Show** Slide 6 or Lab → Ranking. Explain that a score of 0.75 cannot predict a 75% chance of liking a song.

### 06 / How did you choose pairs and reduce repetition?

**Say** Two lists of 100 give 10,000 combinations. For this request I removed 47 repeated-song pairs. I favour smaller rank products, then select five from the best hundred while reducing repeated artists.

**If pressed** Maximal marginal relevance uses rank-based relevance minus 0.25 times the largest artist overlap with any earlier pick. Overlap is shared artists divided by all distinct artists in the two pairs. Variety rose from 0.464 to 0.640. One fewer classroom playlist had a hit, and the overall artist exposure Gini stayed at 0.9872.

**Show** Slide 7 or Lab → Diversity → Pick 5. The ninth pair became fifth.

## 5:00-8:00 / Performance and difficult questions

### 07 / Why do precision, recall and NDCG look so different?

**Say** We hid one song per gap. Out of 900 gaps, 41 had the right song in the first ten. That gives 4.56% hit rate at ten. Precision divides those same hits by 9,000 evaluated positions, giving 0.456%.

**If pressed** One hit at rank three earns 1/3 for reciprocal rank and 1 divided by log base two of 4, or 0.5, for NDCG. With one answer per gap, MAP and MRR coincide. The blend reached 0.01831 on both at ten. The NDCG gain of 0.00373 had a 95% interval from −0.00227 to +0.00994. It could go either way.

**Show** Slide 6. The top ten per gap are an offline ranking measure. The actual interface offers five pairs.

### 08 / Is 9.95% a poor result? Did you reach 50%?

**Say** I missed 50%. The frozen model found 199 of 2,000 songs in their own top 100. Both songs survived in 33 of 1,000 playlists. None of those displays reproduced the complete pair in order. That is a real limitation.

**If pressed** I counted all 513 songs outside the catalogue as misses. On the same later sample, using the opening alone gave 3.05%. One recorded pair is a strict historical test. Whether listeners like alternatives needs separate evidence. I have no listener results.

**Show** Slide 9, right side. Wider search reached 15.95% on separate development playlists. Keep those populations separate.

### 09 / Why did you reject V2 if it found more songs?

**Say** The training check found 461 of 2,644 versus 443 for its matched control. The 95% interval for the gain ran from −0.22 to +1.54 percentage points. Exact displayed pairs fell from five to zero in 1,322 cases.

**If pressed** The full pool held 1,451 answers, or 54.88%, before the cutoff. Sorting lost 990. I would train on close competitors near rank 100 and reward ordered pairs. I would register the next test in advance on new independent data. The frozen panel and 1,563 reserved sources stay closed.

**Show** Slide 8, middle row. The comparison used stored audio features and academic lyric counts. It does not identify the effect of either one alone.

## 8:00-10:00 / Product, cloud and business

### 10 / Does Lab show the real model? Can it play songs?

**Say** Yes. Lab checks the original calculation, and the two modes share a request. If I edit a song, the new choice stays separate. I can play a permitted local file or open two verified public Apple Music samples.

**If pressed** The sleeves are illustrations. The sample albums differ from the local preset, so I keep them separate. For the original bridge, Lab shows 4, 0 and 2 observed transitions. The middle connection is an inference. The QR editor uses 72 examples and style rules.

**Show** Slide 10 or Lab → Output. If a provider fails, close it. The model works offline.

### 11 / What really ran on AWS? Is it fast enough?

**Say** Today’s demo runs on this Mac. OpenSearch held 85,051 vectors. A separate Neptune check matched 900 neighbour lists against the local graph. I have no measured latency for a service running both together.

**If pressed** The browser p95 was 49.1 ms across 24 fresh local builds. That was the 23rd fastest of 24. A remote search test with a local graph took 531.06 ms at p95 and missed 150 ms. On December 18 the search check passed. The graph evidence is saved. A future private service needs approval, monitoring and rollback.

**Show** Lab → Architecture or the Stage Results deck, slide 10. Keep the cloud console closed.

### 12 / Who would pay, and how would you prove value?

**Say** A music platform might license this feature to help creators finish more playlists. With rights and consent, I’d randomly assign creators to the same editor with or without suggestions and compare confirmed saves within thirty minutes.

**If pressed** Count failed sessions too. At ₹1,000 per month and ₹5 in assumed value per extra save, break-even needs 200 extra saves. Over 10,000 sessions that is a rise from 10% to 12%. Saves have to lead to measurable value, such as retained subscriptions or editorial time saved. No commercial lift has been observed.

**Show** Slide 11. If asked about safeguards, mention errors, speed, removals and artist exposure. A save alone cannot prove musical fit.
