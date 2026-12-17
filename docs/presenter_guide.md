# Playlist Bridge · Presenter guide

## Start with the question

> Before sharing, open the slides, [comparison app](http://127.0.0.1:8507/) and [backup editor](http://127.0.0.1:8506/). Keep this guide on your own screen. Times are checkpoints. Pause to point at the evidence.

### 01   0:00   Show the title

Imagine you know the first song and the last song for a playlist. **What would you play in between?** I built Playlist Bridge to help someone make that choice.

### 02   0:25   Point to the two middle tracks

The creator gets five possible pairs. They can keep one song and change the other. I want to know if that helps them finish and save a mix.

### 03   1:15   Point to 44.6%

I used about one lakh playlists. I trained on the oldest ones and kept newer ones for checking. Fewer than half the song positions had IDs. **I stopped at each gap** so I wouldn’t invent a connection.

### 04   2:20   Trace the two question marks

I hid two songs in each of 450 playlists. That gave me 900 answers to look for. I counted even the 64 songs missing from my catalog as misses.

### 05   3:20   Compare 112 with 107

Vector search found 112 answers in the top hundred. When I added text and graph search, I gained 33 and lost 38. That left **107 out of 900**. Only 24 playlists still had both songs.

## Explain the scores

> Point to one row at a time. Slides 5–7 use the same 450 playlists. Announce the change of sample on slide 8 and again on slide 9.

### 06   4:45   Follow the first and last rows

I gave each ranker the same songs. Search alone put 31 answers in the top ten. My blend put **41** there. It uses the neural model, playlist creators, tags, a preference model and the original order.

NDCG gives more credit when the answer appears earlier. It went up a little. The range includes zero, so I can’t say the gain will hold.

### 07   6:05   Point to 19 and 18

I gave a small penalty to pairs that repeated an artist. The five choices became more varied. But one fewer playlist showed a correct song. Artist exposure was still very uneven overall.

### 08   7:15   Switch to the separate development sample

On 2,000 other playlists I tried a model called Deep search. It looked in eight places and learned which candidates to keep. It found **166 more songs** than the reference, but showed the exact pair only four times.

### 09   8:30   Pause on the dark slide

I kept the original model fixed for the later test. It found 199 of 2,000 hidden songs and no complete pair in the five choices. A playlist records one person’s choice. I still need to ask listeners what they like.

## Show it, then close

> At 9:25 switch to the [comparison app](http://127.0.0.1:8507/). Leave both songs filled in. Balanced loads five rows automatically. Use Reset if you changed the example.

### 10   Click Why these songs? under the first pair

These two songs started at ranks three and ten. After scoring, each came first in its own list. The pair stayed first after the variety check.

### 10   Compare & remix → Deep search, row 01 → Second pick

I’ll keep the first pick and replace the second. This is my edit, so I’ve taken off the original score.

### 10   Click Use this mix → Save mix → Saved

There’s my four-song list. It stays in this browser. I can export it as text.

### 10   Click Create → Moods & genres → Build my bridges

I’ll keep **ambient, piano** and **indie, rock**. These two suggestions only need tags. If I have no starting information, Popular also works.

### 11   11:05   Return to slides and show the QR code

Try the [web editor](https://rayyanpasha89.github.io/playlist-bridge/) on your phone. It matches style and energy across 72 examples. The full model runs on my Mac.

### 12–13   11:25   Show the costs, then finish by 14:10

Suppose each extra save is worth five rupees. At a thousand rupees a month, I’d need 200 extra saves to cover the cost. Those are assumptions.

I’d first clear the rights. Then I’d compare the editor with and without suggestions. **Do more people save a mix in 30 minutes?** That’s the test I’d run next. Thank you.

## Viva · Data and models

> Jump to the slide number in the question. Answer once, then pause. Use the chart or table if the professor asks for more detail.

### 03   Where do the data come from?

Art of the Mix gives song order. The Million Song Dataset helps identify recordings. Last.fm gives labels like piano. Those tags may reflect things people added later.

### 14   Where did most pairs disappear?

Both songs existed for 390 playlists. Only 83 pairs made it into the combined search lists. A ranker cannot rescue missing songs. I’d improve search first.

### 15   What’s the difference between recall and precision?

Recall asks how many answers I found. At ten, that was 41 out of 900. Precision asks how many places I got right. Ten per gap means **41 out of 9,000**.

### 15   Why use NDCG and reciprocal rank?

Both reward early answers. A song at rank four earns a quarter for reciprocal rank and about 0.43 for NDCG. Missing the top ten earns zero on both.

### 16   Why the smaller neural model?

A multilayer perceptron learns from both ends of the playlist. The Transformer did a little better alone. With creator history and tags, the smaller model found 158 answers against 155.

### 17   Do you use lyrics?

I tested word counts, which lose word order. They added six hits at ten but lost one at a hundred. The ranking gain was uncertain. I left lyrics out of the app.

## Viva · Systems and fallback

> If time is short, give the one-minute version below. If the app stops, use the backup once and keep presenting.

### 05   How did you combine the search lists?

BM25 matches words. HNSW searches for similar song vectors. The graph looks before or after a song. I combined the ranks because the raw scores use different scales.

### 06–07   Why are there three different hit counts?

Raw search had 31 hits at ten. Forming pairs changed the order and gave 29. The blend gave 41. The five visible pairs are a shorter list. Both answers must share one row, in order, for exact credit.

### 18   Is this running on AWS?

I checked OpenSearch and Neptune separately. All 900 graph lists matched. My demo runs locally. The remote search with a local graph took 531 milliseconds at p95.

### 19–20   What got faster? What’s still missing?

I sorted fewer scores. All 200 results matched. In the CPU comparison, 95% of retrievals took about 3.58 milliseconds or less. The new comparison view is untimed. I still need listener feedback.

### If the screen freezes

> Click Try again once. Switch to [Studio](http://127.0.0.1:8506/) for Why these songs? and Edit mix. If both fail, open Start Here.html → Make a mix. Explain that the offline editor uses the smaller example library.

### One minute · Show slides 2, 5, 8 and 13

I choose the first and last songs. My system finds candidates, ranks them and gives me five pairs with some variety. Deep search found more songs, but it rarely got both right together. That’s why I let the creator change either pick. My next test is whether that helps more people finish a playlist.
