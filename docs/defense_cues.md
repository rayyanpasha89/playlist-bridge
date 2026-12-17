# Playlist Bridge · Presenter cue cards

## 01 · The question | 0:00–0:25
**Show** the record sleeve. Keep the browser hidden.

**Say** I know I want to start with Fake Plastic Trees and finish with The Scientist. Which two songs would you put between them?

**Remember** Two fixed ends. Two open spaces.

**Next** Advance to the editor picture.

## 02 · Why give a choice? | 0:25–1:15
**Show** the question marks. Point to the four exact hits.

**Say** A creator can have a clear start and finish and still get stuck in the middle. I offer five pairs they can edit. In one development comparison, only four of 2,000 playlists got their exact pair back.

**Remember** I recommend a small creator trial.

**Next** Where did the examples come from?

## 03 · Missing songs | 1:15–2:20
**Show** the first two bars. Point out 44.64%.

**Say** I trained on the oldest 70,940 playlists. Less than half the positions had a known song ID. When a song is unknown, I break the sequence there.

**Remember** Joining across a gap would invent a transition.

**Next** How do I turn four consecutive songs into a test?

## 04 · Two different gaps | 2:20–3:20
**Show** the two gaps between Radiohead and Coldplay. Follow the three rows.

**Say** I hide two songs and ask for them in the same order. The classroom comparison had 450 playlists, so there were 900 chances. All 64 unavailable songs still count as misses.

**Remember** The title pair illustrates the task. It is separate from the evaluation labels.

**Next** Search must find a song before ranking can help.

## 05 · The search trade-off | 3:20–4:45
**Show** the 112 and 107 bars. Then point to 158.

**Say** I searched words, learned vectors and playlist neighbors. Combining all three rescued 33 songs but pushed out 38. A different local mix of neural, creator and tag signals found 158.

**Remember** The same 100 places have to fit every signal.

**Next** Hold the candidate lists fixed and change the order.

## 06 · Better order? | 4:45–6:05
**Show** raw 31, paired 29, blend 41. Pause on the interval.

**Say** Pairing alone changed the top ten. With the same candidates the five-signal blend reached 41 hits. The uncertainty range for the ranking gain still crosses zero.

**Remember** 41 divided by 9,000 gives precision. Earlier hits earn more NDCG credit.

**Next** A ranked list can repeat the same artists.

## 07 · Give people alternatives | 6:05–7:15
**Show** artist diversity and visible hits. Point to the unchanged Gini.

**Say** I reduced a pair’s score when it reused artists from an earlier choice. Diversity rose from 0.464 to 0.640. One fewer playlist showed a correct song.

**Remember** More variety within a page can coexist with concentrated exposure.

**Next** Can a wider search find more of the missing songs?

## 08 · The strongest measured gain | 7:15–8:30
**Show** 472 versus 638. Leave the separate V2 line visible.

**Say** Wider search found 166 more songs in 4,000 positions. The gain was 4.15 percentage points, but only four full pairs came back. A separate V2 test with music features missed its targets.

**Remember** The 95% interval was +3.17 to +5.24 points for Wider search only.

**Next** What happened on later data?

## 09 · The honest result | 8:30–9:25
**Show** 9.95% and zero. Let those numbers land.

**Say** I froze the original model before this later check. It recovered 199 of 2,000 songs and kept both answers 33 times. None appeared together on a final row.

**Remember** The 50% target remains open. Matching history and enjoying a playlist are different questions.

**Next** Let me show what a creator can do today.

## 10 · One live request | 9:25–11:05
**Click** Discover → Make a bridge → Lab → Ranking → Gap 2 → Rejected song → Diversity. Return to Discover → Edit → Replace → Done → Save.

**Say** I kept the same result when I changed views. The two winners moved from third and tenth to first. I can replace one and keep my own version.

**Remember** Show the request code. If delayed, stay on the screenshots.

**Next** Return to the deck. Advance once.

## 11 · A version you can try | 11:05–11:25
**Show** the QR code. Skip scanning if the room is offline.

**Say** This opens a small browser editor with 72 examples. Try the same endpoints and switch the middle style.

**Remember** The public rule has its own catalogue and no private model.

**Next** What would count as a useful result for a platform?

## 12 · The business test | 11:25–12:45
**Show** the 200 extra saves and the 10% to 12% example.

**Say** I would compare creators with and without suggestions. At an assumed five rupees per extra save, a thousand rupees of monthly cost needs 200 more saves. We have no measured lift yet.

**Remember** Count first sessions and keep failures in the denominator.

**Next** Which conditions should come before launch?

## 13 · Recommendation | 12:45–14:10
**Show** the four decisions. Stop here for questions.

**Say** I would start with a rights-cleared private trial. I found more individual songs, and getting the pair right is still hard. I would keep the final choice with the creator.

**Remember** Aim to finish by 14:30. Leave eight minutes for questions.

**Next** Ask what would make them keep a pair. Jump to an appendix only on request.

## 14 · Where pairs disappear | Q&A
**Show** the drop from 390 to 83. Use slide 14 directly.

**Say** Both answers existed for 390 playlists. Only 83 reached the combined lists together and 24 survived the budget. Five reached the pair shortlist.

**Remember** This is the 450-playlist classroom run.

**Next** Go to 15 for scoring or back to 13.

## 15 · Rank four | Q&A
**Show** the last two rows.

**Say** A fourth-place song counts as a hit. Reciprocal rank gives it one quarter. Discounted gain gives about 0.431.

**Remember** There is one recorded positive per gap.

**Next** Return to 6 for the measured scores.

## 16 · The model choice | Q&A
**Show** the parameter column and the two fusion counts.

**Say** The Transformer found four more songs alone. After fusion the smaller network found three more. I cared about the whole pipeline.

**Remember** The comparison used the same 900 positions.

**Next** Jump to 17 for missing modalities.

## 17 · Words and walks | Q&A
**Show** both cutoff columns. Do not skip the control.

**Say** I could use word counts for fewer than half the songs. Adding walks and words found 18 more at 100 and lost eight at ten. I kept it experimental.

**Remember** This earlier test used a different candidate set from V2.

**Next** Go to 22 for the new comparison.

## 18 · AWS scope | Q&A
**Show** both service counts and the remote profile.

**Say** I verified search and graph services separately. All 900 graph lists matched the reference. Remote search with a local graph took about 531 milliseconds at p95.

**Remember** The full private deployment remains unmeasured.

**Next** Go to 24 to show the proposed system.

## 19 · The speed gain | Q&A
**Show** the two retrieval times.

**Say** I scored every track and sorted fewer scores. All 200 paired results matched. These timings describe the earlier local Studio.

**Remember** The new Discover timing uses a separate set of 24.

**Next** Return to 10 for current timing.

## 20 · Commitments | Q&A
**Show** the two missed rows and the unmeasured goal.

**Say** Four of six measured targets passed. Ranking gain and artist concentration fell short. Deployed speed still needs a joint test.

**Remember** A missing measurement cannot count as a pass.

**Next** Go to 21 for the next research question.

## 21 · The 50% goal | Q&A
**Show** 1,451 in the full pool and 461 at the cutoff.

**Say** The wider pool reached enough answers in principle. To hit 50% I needed 1,322 within the top hundred per gap. The model retained 461.

**Remember** The broad pool is an upper bound.

**Next** Go to 22 for the matched control.

## 22 · Why V2 stayed experimental | Q&A
**Show** 443 versus 461 and five exact versus zero.

**Say** The gain was 0.68 points and the interval included zero. I also lost five exact matches. The joint decoder did not restore them.

**Remember** 1,322 checks within training. No new release.

**Next** Go to 23 for an individual explanation.

## 23 · One song’s journey | Q&A
**Show** 3 → 1 and 10 → 1. Point to the zero middle edge.

**Say** The first song was 758th by vector and first in the graph. Together those votes put it third. There is no recorded direct transition between the two middle picks.

**Remember** The evidence supports a suggestion, not a claim about sound.

**Next** Go to 24 or return to the live trace.

## 24 · System boundary | Q&A
**Show** offline, local and proposed paths separately.

**Say** The models are prepared before the request. The local API builds and checks five pairs. Joining the private services needs permissions, cost coverage and a fresh test.

**Remember** The working demonstration has a local fallback.

**Next** Return to slide 13 and close.
