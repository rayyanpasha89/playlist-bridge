# Research quality gates — evidence, not percentages

Owner: Rayyan Pasha. Dec 9 research reset. All gates are measurable, not promises of high accuracy. AWS provisioning/full uploads on hold. The existing pb1 graph remains an engineering snapshot, not a final feature policy.

| Area | Evidence needed to close gate | Current status |
|---|---|---|
| EDA | Source integrity, missingness, curator activity, repeated sequences, popularity concentration, order-vs-context contrasts, endpoint ambiguity | Identity/graph and behavioral contrasts measured; deeper drift analysis pending |
| Preprocessing | Deterministic chronological splits, no gap joining, exact identities, missing masks, tag filtering, reproducible hashes, independent cohort definitions and versioned feature contract | Core pipeline verified; disjoint validation cohort hashes fixed |
| Feature engineering | Quantify support and paired effects for tempo, loudness, artist, tags; distinguish sequence-specific effects from co-occurrence; compare content vs ID-only embeddings | Controlled validity and neural ablations measured; feature policy not final |
| Statistical evaluation | Paired query/playlist units, support denominators, uncertainty, strong controls, no repeated test tuning; preregister primary comparison before fresh confirmation | Frozen primary supplementary comparison positive; final independent confirmation pending |
| Retrieval | Full-catalog same K, strong popularity/tag/AA controls; head/tail/isolated recall, fill, joint recall, exact ordered hits, actual timing | Curator AA+tags incremental broad joint gain +2.33 pp [1.00,3.67]; absolute and exact recovery inadequate |
| Model development | Train directly on valid historical windows, compare shallow and neural models on shared evaluation; freeze winner only after evidence | Initial models failed; latent-feature MLP fusion improves reused development; independent confirmation pending |
| Cold start | Separate unknown behavior and low-support known IDs; construct fresh validation cohorts and metadata-available unseen-item universe; explicitly test generalization | Expanded tags retrieve 6/64 genuine unseen; quota mitigates displacement but recovery remains weak; retrospective metadata |
| Deployment | Versioned snapshot, authorized private upload, parity, cost/latency, rollback | pb1 local verified, cloud pending |

## Literature and model choice

- Barkan & Koenigstein, Item2Vec (2016): https://arxiv.org/abs/1603.04259 — neural embeddings from item co-occurrence. Adapt window/playlist context, compare order-aware features against order-agnostic controls.
- Sun et al., BERT4Rec (2019): https://arxiv.org/abs/1904.06690 — bidirectional masked item prediction. Our two masked slots and known endpoints fit the motivation; initial MLP is deliberately smaller and is NOT BERT4Rec.
- Spotify RecSys Challenge (2018): https://research.atspotify.com/publications/recsys-challenge-2018-automatic-music-playlist-continuation and https://arxiv.org/abs/1810.01520 — playlist continuation benchmark and comparative methods, not directly comparable to our ordered two-gap historical reconstruction.
- Vall et al., Feature-combination hybrid recommender systems for automated music playlist continuation: https://doi.org/10.1007/s11257-018-9215-8 — motivates hybrid representations and testing whether order matters rather than assuming it.
- Further challengers: Item2Vec, playlist-level nearest neighbors, sparse collaborative embeddings, LightGCN, masked transformer, joint conditional decoder. Do not imply state-of-the-art results or implement all methods without justification.

## T16c validity experiment
Training only, one eligible contrast per playlist, same anchor and forward adjacent vs forward nonadjacent within same matched segment. Also popularity-rank-band catalog alternative excluding all tracks in that playlist. These are controls, not confirmed dislikes; rank matching is coarse. Report paired differences on common support, bootstrap playlist units, no multiplicity-adjusted claims. Repeated endpoint pair ambiguity is observed training ambiguity, not an irreducible error bound. Report distinct tracks participating in valid windows and exposure counts, not just catalog size.

## T16d neural experiment
Fixed seeds and epochs; sample candidate classification using uniform alternatives across catalog, exclude target/known endpoints/other hidden positive; unobserved alternatives not dislikes. Full distinct windows, no existing-pool filtering; deduplicate exact ordered windows. Compare ID embeddings vs hybrid ID + fixed normalized truncated-SVD tag embeddings (DF>=3; fit on training catalog, retrospective). Mask ID-only unsupported items; hybrid permits tag-supported window-unseen items. Both slots predicted independently conditional on same endpoints; pair decoding is not a fully joint neural likelihood. Report loss as sampled training objective, not calibrated probabilities. Exact full-catalog retrieval at K100/500, compare simple controls and joint/ordered outcomes. Cold-start subgroup window-unseen is not true catalog-unseen; genuine unseen targets excluded from universe, counted as misses. No final test. One seed is exploratory; replicate selected candidate before independent confirmation. Do not adopt NN on training loss alone.

For weighted presentation readiness (planning only), see [defense readiness](defense_readiness.md). Gate closure still requires evidence, not a numeric threshold.

P2/P2b: actual local functional UI and backend parity verified (10/10 and84/84); deployed service still unverified. P3a temporal drift and fixed-weight internal evaluation code ready, results pending.

## Frozen P8 review
Model/data freeze verified and 1000-query later-period evaluation measured. Four measured signed targets met, NDCG and Gini missed, deployed latency pending. Neural retrieval gains over AA+tags, ranking gain inconclusive. Exact top5 zero; warm-catalog-unseen513/2000 all misses. See [model card](model_card_warm_v1.md). Historical exposure caveat remains; do not tune or claim external validation, listening quality or causal fairness. Deployment and final defense remain open.
