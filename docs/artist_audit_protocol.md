# EXP-100 · Where does the development gain come from?

December 16. Record this analysis before joining the existing EXP-84 and EXP-92 ledgers. The overall effects, artist-level hit counts and paired shortlist losses have already been inspected. This is an exploratory attribution audit. A new run on validation, protected scoring, retraining and changing model policy are outside scope.

## Questions

1. Does the wider learned union improve position Recall@100 over the frozen hybrid even on the 588 queries where both target artists differ from both known endpoint artists? The prior analysis documented the challenger's losses within this subgroup. It did not measure the paired change against the frozen reference there.
2. Could that pattern be explained by the mix of frequent and less frequent targets? Describe generation, K100 retention, distinct-slot top ten and visible hits separately by strict artist relation and training rank up to 10,000 or beyond. Report the contributions of the eight retrieval channels to finding different-artist songs. Check whether a single route can explain the reachable pairs.

## Fixed analysis

Use only the first 1,000 additional validation queries. Verify both file hashes and the per-query joins. Use the recorded artist flags and the recorded MMR metrics. The two endpoint-matching artists may differ from each other. Keep all remaining mixed and unresolved queries in a separate group. No complete-case filtering within groups.

Report position hits, joint hits, top-ten hits, NDCG@10, exact five, wins, losses and ties for each group. Contrast boost minus reference. Use percentile intervals from 2,000 paired whole-query resamples with seed 42 within each group. Retain the same sampled rows across metrics. No adjustment for repeated exploration. Do not interpret a zero interval from zero recoveries as equivalence.

For different-artist targets count hits unique to each channel, its overlap-inclusive hits, and K100, top-ten and visible survival among those unique hits. For the 588 pairs count how many reachable answers share a route across both positions. For each route report how many joint opportunities vanish if its uniquely supplied candidates are removed with no refill. Counts across routes can overlap. This is an availability bound on the archived lists. Removing a channel in a live system could change features, ordering and replacements.

Use the results to explain the value and limits of complementary modalities. No channel selection, tuning, promotion or additional evaluation follows from this audit.
