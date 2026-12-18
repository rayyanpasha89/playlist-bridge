# December 18 · What was verified

## Local demonstration

[Open Discover and Lab](http://127.0.0.1:8508/) on the prepared Mac. The [launcher](../scripts/Start-Bridge.command) checks ownership and health before starting a loopback server. Select **Discover → Make a bridge → Lab**. Use **Library → Recent bridges** to restore an earlier request. Eight requests remain in the current tab’s memory and the most recent result can be reopened from session storage. Votes and explicitly saved tracks persist locally if browser storage is enabled. Audio files expire with the tab. There is no listener collection. For a shared machine, use a separate browser profile and close it afterwards.

- The preset uses two public example titles from the [standalone catalogue](../web/music.js), Fake Plastic Trees and The Scientist. The displayed middle labels are local only. No private example IDs or evaluation records are required in the slides. Both modes keep the same request object. Edited songs are separate and the original score stays with the model result.
- **Balanced** scores neural projections and directed neighbors, fuses with reciprocal rank, scores the top hundred using five signals, forms pairs and applies artist MMR. For the opening gap, 1,000 neural and 234 graph candidates give 1,167 unique. The destination gap has 1,000 and 191, giving 1,124. Removing 47 self-pairs leaves 9,953 possibilities. MMR chooses five from 100.
- For bridge 1 the first song has ranks 758 and 1. 1/818 + 1/61 ≈ .017616. Fused ranks 3 and 10 become 1 and 1. The two blend scores are .75039 and .66339. The three directed transition counts are 4, 0 and 2. No claim of an observed complete path. The opening gap’s first rejected candidate was neural rank 44, absent from graph hits and fusion rank 101. The last displayed pair was ninth before MMR.
- **Wider search** scores the eight-list union with a learned tree. No additive attribution is shown for it. **No repeats** recombines distinct columns. **More discovery** may change the fifth choice. The preset sometimes has no eligible reserve. These are real serving routes, separate from the EXP-123–125 training work. A custom replacement cycles through other offered songs. To search outside those, save and use **Library → Edit songs**.
- The [instrumentation](../deployment/experience/tracing.py) replays the current local model under a lock, validates ranks, identities, explanations and counts against the original and separates replay cost from build time. Cached recommendations retain original model timing. The funnel animates the completed data. Its six selectable steps show the two endpoint exclusions, channel union, 100 per gap, valid pairs, MMR pool and final rows. Inspect either gap, individual list ranks, overlap, raw score parts, retained and rejected candidates, the full pair shortlist, each greedy penalty and the local PCA projection. The song map approximates distance in a two-axis projection and omits raw vectors. Unretrieved catalogue songs have no channel rank. Transition evidence is aggregate, with no curator identities.

The live comparison table lets you compare any candidate with the first-ranked alternative, or the runner-up if the winner is selected. Diversity exposes the traced song’s best pair and each recorded greedy decision until selection or round five. Current cache-hit time includes the shared-playlist lookup. Build-stage bars use the sum of the original measured stages, separately from replay time. The Evaluation curve uses four discrete cutoffs with gaps for unmeasured budgets. The registry lists 126 entries. Twenty-four have additional research questions, comparisons and decisions. Earlier planned items retain their archived status.

## Rehearsal evidence

The [Chrome regression](../scripts/experience_browser.cjs) passed at 1360, 820, 390 and 320 pixels with reduced motion. It checks both entry paths, state switching without a second build, opening and destination ranks, all five MMR winners, selected and rejected song traces, map, charts, registry filtering, architecture, four warm routes, history, shuffle, local voting, replacement with one lock, saved-copy editing, name changes and JSON export. It exercises search pagination, typo correction, tag, decade, ordering, shared-playlist results, recent picks, unknown and duplicate entries. A forced 503 retained a good bridge. A broken audio file was replaced with a generated test signal. A denied frame left the provider link available. Real provider checks are separate in the [listening record](playback.md).

Six additional pairs drawn from beyond the first 10,000 catalogue entries were tested under all four song policies. All 24 returned five verified rows with four distinct tracks per row. The last catalogue page returned 19 songs. These are functional checks without evaluation labels.

Malformed duplicate and out-of-range song builds and a one-character query returned 400. A cross-origin request returned 403 and a private path returned 404. The static app sends no external requests during this exercise. The separate browser editor passed all 15,336 ordered library builds across three styles and its four-width Chrome test. Its HTTPS landing page loaded the four-track lineup with same-origin resources. No public deployment was changed.

|24 additional uncached Balanced requests|Median ms|p95 ms|
|---|---:|---:|
|CPU retrieval|3.978|4.424|
|Model computation|7.356|7.954|
|Verified trace replay|13.810|15.004|
|Server including replay, before encoding|22.316|24.021|
|Click to two animation frames after rows appeared|48.6|49.1|

[Measurement](../experiments/results/experience_v1/browser.json) · [Runner](../scripts/experience_timing.cjs). Loaded models, catalogue page three, alternating endpoints, Chrome at 1360 × 880, no cached responses or fallbacks. Nearest ranks 12 and 23. Percentiles need not add. These observations exclude launch, typing, provider playback, network deployment and the optional decorative reveal. Browser timing is frame-quantized. The small sample does not define an SLA. This measures the builder, separate from a later saved-library editing convenience change.

The first full real-UI run passed 361 tests in 92.18 seconds. The [Studio verification](studio.md#verification) passed six checks and the earlier walkthrough passed nineteen. The 8507 comparison edition also passed four widths. The [V2 verification](../deployment/v2/verify.py) checked the 15 frozen hashes, every check row, aggregate results and paired bootstrap bounds without new inference. All earlier evidence remains in its original scope.

## Boundaries

The live app requires the prepared Mac. The [public editor](https://rayyanpasha89.github.io/playlist-bridge/) and offline folder use 72 examples and a browser rule. They contain no private API or inference data. The [course audit](final_stage_audit.md) distinguishes archived service checks from proposed joint hosting. The [morning service check](deployment_window_runbook.md#december-18--narrow-classroom-check) followed this local rehearsal. Publishing the source and slides does not deploy the private models, validate a new release or establish listener preferences. Quality, legal rights, the classroom sound system, human speaking time and native PowerPoint playback need separate evidence.
