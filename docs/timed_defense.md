# Playlist Bridge in 15 minutes

Use the [short PowerPoint](../output/defense/Playlist-Bridge-15-Minutes.pptx) or [matching PDF](../output/defense/Playlist-Bridge-15-Minutes.pdf). The cover and ten content slides include one complete pipeline map. Start the clock when you speak. Aim to finish at **13:20**, leaving **1:40** for interruptions. Stay in the slides for the whole talk. Start a new clock for the separate [10-minute app demo](timed_demo.md), then another for [10 minutes of questions](timed_viva.md).

Read **Say** aloud in rehearsal. On the day, follow **Show** and speak naturally. If behind, use **Quick line** instead of the full speech. The **Practice** questions are for the viva. Keep the [technical results](../output/defense/Playlist-Bridge-Stage-Results.pdf) and [source guide](defense_evidence.md) for questions. Start with the [two-page prompts](timed_cues.md).

## 01 / 0:00-0:35 / Two songs in the middle

**Show** Leave the title on screen. Pause for a moment after asking the question.

**Meaning** You know the first and last songs of a four-song playlist. The project fills the two empty places in a particular order. A listener can choose a different pair.

**Say** Good afternoon. I’m Rayyan Pasha. Imagine I start a playlist with Radiohead’s Fake Plastic Trees and want to finish with Coldplay’s The Scientist. Which two songs would you put in between? That’s the question I built Playlist Bridge to answer.

**Quick line** You choose the first and last songs. My system suggests two for the middle.

**Practice** How is this different from recommending the next song?

**Answer** A next-song system can just follow the opening. Here the next song also has to lead towards a known destination, and there are two positions to fill.

## 02 / 0:35-1:45 / A creator is stuck in the middle

**Show** Point at the two question marks. Let the audience imagine a song before you reveal the goal.

**Meaning** Most of us can search by title if we know the song. Here the creator does not yet know the titles. The useful unit is a pair that leads somewhere.

**Say** Imagine I’m making a playlist for a friend. I know how I want it to start and end. I could search for one song at a time, but that leaves me guessing how the songs will fit together. I wanted to give people five complete options they could edit. My research question was whether I could recover the choices people actually made. My target was to find half the hidden songs in the first hundred suggestions for their own gap. To test that, I needed real playlists.

**Quick line** The creator knows the start and finish. We suggest five ways to connect them.

**Practice** Would another good song earn any credit?

**Answer** The historical test only credits the recorded song in its correct position. I would measure whether people keep other suggestions in a separate trial.

## 03 / 1:45-3:00 / Where the data came from

**Show** Read the three sources from left to right. Point at “Stop at unknowns” as you explain the missing song. The three source names link to the public dataset pages.

**Meaning** Art of the Mix supplies order. The Million Song Dataset helps resolve ambiguous titles. Last.fm tags are descriptions. A missing tag is fine. A missing recording breaks a sequence. Every training example is a four-song section of a playlist.

**Say** I started with Brian McFee’s Art of the Mix collection. It gives the order people chose for their songs. I matched recording IDs against the Million Song Dataset and used descriptions from Last.fm. I trained on older playlists and saved later ones for testing. Imagine an unknown track between A and C. Deleting it would invent a connection, so I stopped there. I kept four different songs in a row, removed duplicates and hid the middle two. That gave me about eighty thousand examples.

**Quick line** I split the sequence at every unknown song so the model learns real transitions.

**Practice** How did you keep future information out of training?

**Answer** I split playlists by time and learned song relationships from earlier playlists. Some tags may describe things people learned later. That remains a limitation.

## 04 / 3:00-3:50 / Our pipeline

**Show** Start at the top left. Follow the arrows to the right, back across the middle, then down to the five choices. Pause at the second row.

**Meaning** MLP means multilayer perceptron. It learns from examples using layers of weighted calculations. It makes two predictions because the song after the opener and the song before the ending play different roles. Balanced is the setting used in the demo.

**Say** Here’s the pipeline. The top row happened before the demo. I turned playlist patterns and tags into numbers. I trained a small neural network called an MLP. For each example, it saw the two ends, guessed the middle songs, then learned from how far off it was. I repeated that process for ten passes through the training set. Now follow the arrows from Radiohead to Coldplay. We find possible songs, rank them and form pairs. We then reduce repeated artists to give the listener five choices. Let’s follow the first gap.

**Quick line** Prepare once. Find songs for each gap, rank them, then choose five pairs.

**Practice** Does each click train the model again?

**Answer** No. The local app loads saved features, model weights and links. It scores the selected endpoints. Lab checks the original calculation so I can explain the same request.

## 05 / 3:50-5:20 / Stage 1 finds possible songs

**Show** Trace the two arrows into the middle. Pause at the cutoff. Give the classroom result only after the app example.

**Meaning** An embedding is a list of numbers. The network compares those lists. A directed graph records what followed what. Reciprocal rank fusion adds votes based on list position, so different search methods can work together. A song outside the cutoff cannot move up later.

**Say** In the app, Balanced uses two lists. One comes from the network. It looks for songs that fit both ends. The other comes from real links. Which songs followed Radiohead’s track, and which ones came just before Coldplay’s? I give a song more credit when it ranks high on either list. For the first gap, over a thousand different songs competed for a hundred places. In a separate classroom test, I added text search and song links to vector search. I gained 33 correct answers but pushed out 38 others. With only a hundred places, I lost five hits overall.

**Quick line** Balanced merges learned matches and real song links. Only the best hundred per gap move on.

**Practice** What do BM25, HNSW and a graph do?

**Answer** BM25 finds matching words. HNSW takes shortcuts between nearby vectors to find similar songs quickly. A graph links songs and can tell us which track followed another. The Balanced demo uses local vector scores and links. It leaves out BM25 and the approximate index.

## 06 / 5:20-6:40 / Stage 2 orders the shortlist

**Show** Trace the three steps. Point to the sentence about the first pick, then the two bars. Say what counts as a hit.

**Meaning** The five clues are the neural match, shared playlist creators, tags, preferences learned from selections and the earlier rank. The score orders songs. It cannot tell us how likely someone is to enjoy one.

**Say** Once we have a shortlist, we can spend more effort on each song. I combine five clues, including whether the same people chose the songs and whether their descriptive tags match. The clues have different scales, so I rescale them and give each one a weight. For example, the model gave more weight to the neural match than to tags. Our first pick moved from third to first. Now look at the classroom test. A hit means finding a hidden song in the first ten. On the same candidates we went from 31 hits to 41. That is a useful gain in this sample.

**Quick line** The first pick moved from third to first. On the classroom lists, ranking recovered ten more songs near the top.

**Practice** Why is precision so small if there were 41 hits?

**Answer** Hit rate divides 41 by 900 gaps, giving 4.56%. Precision divides 41 by 9,000 top-ten places, giving 0.456%. Each gap has just one recorded answer.

## 07 / 6:40-7:50 / Stage 3 chooses five different pairs

**Show** Follow the arrows across the slide. Show how a pair can move up when the earlier picks already share artists.

**Meaning** Ranks two and three give six, which beats two times four. Maximal marginal relevance, or MMR, balances a strong rank against repeating earlier artists. It can still choose a repeated song. Variety on one screen says little about exposure across all screens.

**Say** I take one song from each ranked list and reject any pair that repeats the same song. I multiply the two ranks and prefer smaller products. Second and third give me six. Second and fourth give me eight, so I prefer the first pair. Then I use a rule called MMR. It gives a small penalty when a pair repeats artists we’ve already offered. That moved our ninth pair into fifth place. In the classroom test, the five options became more varied, but one fewer playlist showed a correct song. That trade-off is why I let the listener edit.

**Quick line** The five pairs became more varied, but one fewer playlist showed a correct song.

**Practice** Why did diversity improve while Gini stayed the same?

**Answer** Diversity compares the five pairs on one page. Gini counts exposure in the top ten per gap across the whole sample. A change in one page’s variety can leave those overall counts unchanged.

## 08 / 7:50-9:35 / Which models earned a place?

**Show** Read each row as an idea, an outcome and a decision. Finish by pointing at Balanced. Skip the third row if time is short.

**Meaning** The MLP is the smaller network used for the demo. Wider search uses boosted decision trees to score more candidates. V2 is a separate research experiment. A complete match needs both original songs on the same row in order.

**Say** The bigger model didn’t automatically win. A Transformer found more songs by itself. When I added the same creator and tag signals to both networks, the smaller MLP did better. I kept it. I also tested whether training with more confusing alternatives would help. It didn’t give a clear improvement. In a separate training check, I tried V2 with song order, audio descriptions and lyric word counts. It found more individual songs, but all five exact pair matches disappeared. The gain was small enough that I couldn’t rule out chance. That version stayed experimental. A separate wider search learned to combine eight lists and improved recovery during development. I offer it as an option. I use Balanced today because I can explain its decisions.

**Quick line** I kept the smaller network. Wider search is optional. The version with audio and lyric features is still experimental.

**Practice** Did you actually listen to recordings or train on raw lyrics?

**Answer** I used existing audio descriptors such as tempo and loudness, and academic word counts. Only 35,102 of 74,520 songs in that earlier catalogue had lyric vectors. I did not train a new audio encoder on recordings.

## 09 / 9:35-10:50 / The result I can defend

**Show** Point to both bars. Say “the frozen model” before quoting the percentage. Pause after the missed goal.

**Meaning** The frozen model combines a neural network, shared playlist creators and tags. It has its own evaluation. The demo uses Balanced. The frozen result cannot be assigned to Balanced or V2. I counted unavailable songs as misses.

**Say** I kept one version fixed before testing it on later playlists. That’s what frozen means. I hid two songs per playlist and asked whether each song made its own top hundred. Looking only at the opening found 61 songs. The frozen model found 199 of two thousand. That’s 9.95 percent, about one in ten. My goal was fifty percent. I missed it. In only 33 of a thousand playlists did both songs make their shortlists. No displayed pair matched both original songs in order. So I can measure historical recovery, but I still need to find out whether creators like the alternatives.

**Quick line** The frozen model recovered about one in ten hidden songs. It missed the target and had no exact pair in the five choices.

**Practice** Why can’t you quote 17.44% as the final result?

**Answer** That came from a different, internal training check. It found 461 of 2,644 versus 443 for its matched baseline. The uncertainty interval for the gain included zero. A V2 release needs new independent data and a plan fixed in advance.

## 10 / 10:50-12:05 / Who would use it and who might pay?

**Show** Point to the playlist and then the Lab trace. Look at the audience when you explain who might pay. Keep the browser off screen for now.

**Meaning** Discover and Lab share one recommendation. The private service is local. The screenshot hides the two private titles. An editor team might pay for saved time or repeat use. Those benefits still need testing.

**Say** Here’s the product. In Discover, a creator can compare five pairs and replace a song. Lab explains the original choice without changing it. Both views run on this Mac. Once the model was loaded, at least 23 of 24 builds in a local browser test took under 50 milliseconds. I tested OpenSearch for search and Neptune for song links separately on AWS. I still need to measure them together. The potential buyer is a music platform. It could license the feature inside its editor if creators finish more mixes and come back more often. How would we check that?

**Quick line** Creators get help finishing a mix. A music platform might pay if that helps people keep using its editor.

**Practice** What do the timings mean, and did Neptune work today?

**Answer** The browser p95 was 49.1 ms on 24 local builds. A different test with remote search and a local graph took 531.06 ms at p95. OpenSearch passed at 9:06 AM. The morning check verified saved graph evidence only.

## 11 / 12:05-13:20 / How would we test the business case?

**Show** Follow the two branches of the proposed trial. Keep the QR code visible as you finish. Switch to Discover only after the talk.

**Meaning** A business needs evidence that creators finish more playlists. For illustration, a monthly cost of 1,000 rupees divided by five rupees per extra save needs 200 extra saves. With 10,000 sessions that would mean two percentage points of improvement. These are assumptions.

**Say** With consent and music rights in place, I’d randomly give half the creators suggestions. The other half would use the same editor without them. I’d compare how many save a playlist within thirty minutes, counting failed attempts too. For example, if an extra save were worth five rupees and the feature cost a thousand rupees a month, we would need two hundred extra saves to break even. Those are assumptions. The QR code opens a smaller public editor. My conclusion is simple. The system offers choices and the creator has the final say. Thank you.

**Quick line** Compare saves with and without suggestions. The platform needs evidence of value, and the creator keeps the final choice.

**Practice** Can you claim commercial success or user satisfaction?

**Answer** No. The cost example is hypothetical. I would need rights, consent, a controlled trial, real costs and evidence that saves represent useful mixes. The QR editor uses its own style and energy rules.
