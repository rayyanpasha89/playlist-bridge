# EXP-85 · locked before second validation pass · December 16

EXP-84 improved retrieval but reduced tail exposure. Can the **display** show more lower-support music while preserving the first four alternatives? Freeze EXP-84's trained model and all settings. Do not select parameters from its scores. No training, protected evaluation or promotion.

Use the next 1,000 sources from the same seed-42 permutation after the 1,000 used in EXP-84. Verify the prior three cohort hashes and EXP-84's hash and disjoint source IDs before scoring. Preserve unknowns, failures and one query per playlist. This remains same-period validation. Also report one fixed replication of the EXP-84 recall contrast with warm-v1 on these previously unscored sources.

Control is the unmodified EXP-84 top 100 per position, rank product and .25 MMR. Intervention holds both pools and first four displayed pairs fixed. Only when the first five pairs have no track ranked beyond 10,000 by training popularity, move the first such pair in positions 6 through 100 to fifth. Preserve remaining relative order. Relax when unavailable. No expansion or additional model. No inference about demographics or preferences.

Primary effect is paired change in the fraction of queries with any tail track among ten displayed middle slots. Report actual displayed tail share, artist Gini over all artists, coverage, artist ILD, interventions, misses and displacement. Also report distinct-slot P@10, NDCG@10, exact top-five pair recovery and timing. Bootstrap whole queries 2,000 times with seed 42. No noninferiority claim. Keep changes optional and disclose losses.
