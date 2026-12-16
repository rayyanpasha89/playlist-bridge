# EXP-102 · When the opening or destination has no history

December 16, 2026. Record before inspecting outcomes. The existing cold-start demonstration returns ten warm neighbors. A playlist creator still needs five ordered bridges. Earlier [cold retrieval](../experiments/results/cold_retrieval_v1/REPORT.md) examined unseen **middle songs**. This test asks about unseen **endpoints**. No change to warm-v1, its panels, the listening packs or model selection.

## Chronology

Use the same 56,752 prefix playlists and verified 74,520-song order as EXP-88. Keep all behavior, popularity, text vocabulary, tag vocabulary and IDF within that prefix. No neural fit. Use the later part of training, from the EXP-88 internal check boundary up to the original training cutoff. Exclude source playlists used for any of the 5,285 EXP-88 supervision or check windows and windows already observed earlier. Use one uniformly drawn eligible contiguous window of four distinct known source identities per remaining playlist, seed 42. Suppress duplicate windows in chronological order. Require one or both endpoint identities absent from the prefix. Never select on the middle answers, artist, tags or metadata coverage. Retain every out-of-prefix middle song as a miss. Use strict external metadata fields only for absent endpoints. Never read later interaction counts, fallback labels, artist statistics or transition features for those identities.

This is a retrospective **training** diagnostic. The original warm release used the whole training period. The internal data cannot provide independent confirmation. No use of validation or protected evaluation. Missing modality and tag timing limitations remain.

## Prespecified serving rules

Use the same candidate catalog, two slots of 100, endpoint exclusions, rank product with depth 100 and artist MMR .25. Each active list provides at most 200 positive matches. Combine via reciprocal rank fusion with constant 60, extending underfilled pools by training popularity. Earlier catalog order resolves ties. Show a warm-only middle pair. An endpoint absent from training cannot contribute interaction or neural evidence.

- Popularity provides a non-personalized floor.
- The known-endpoint control uses curator Adamic–Adar and training-vocabulary tag cosine for the known endpoint alone. With two unknown endpoints it uses popularity.
- The text ablation adds a 2 to 1 near/far weighted artist and title unigram and bigram TF-IDF list from unseen endpoints. Maintain the same known-endpoint evidence.
- The full route also includes any unseen endpoint tags in the 2 to 1 near/far tag query. Use only exact normalized tag names retained on at least three prefix songs. No vector imputation. If no evidence survives, use popularity.

**Primary comparison.** Full route minus known-endpoint control in position Recall@100 across all eligible playlists. Report surviving hits, paired gains and losses, joint retrieval, Precision@10, NDCG@10, exact ordered five, artist diversity, tail exposure, coverage, complete output rate and local time. Include separate one- and two-unseen-endpoint outcomes, near-cold versus near-warm recovery, missing metadata and an ablation for text alone. Resample whole playlists 2,000 times with seed 42. A positive 95% lower bound plus at least one percentage point estimated recall gain with no observed reductions in joint recovery or NDCG warrants a follow-up only. Otherwise retain it only as an explicit fallback demonstration. Never tune on this cohort. Keep identical settings whatever the result. Validate serving separately with label-free examples of real metadata-only identities and missing input. No cloud use or transfers.
