# EXP-113 · From a click to five explained bridges

Rayyan Pasha · December 17, 2026 · Sprint 6 Day 14 · local engineering measurement

## Question and decision

Can the local CPU demo meet the instructor’s 300 ms P95 budget when every suggestion includes a reason? The earlier measurements ended before the browser showed results. This run timed both preset examples through a fresh Streamlit tab. Use this route for the walkthrough. Keep the cloud latency question open.

| Input | First click | Browser P50 | Browser P90 | Browser P95 | Browser P99 | API P95 |
|---|---:|---:|---:|---:|---:|---:|
| Known songs | 79.6 ms | 56.9 | 61.0 | 61.3 | 61.5 | 29.7 |
| Cold start | 39.4 ms | 40.5 | 48.7 | 48.8 | 49.1 | 10.1 |

All values are milliseconds. Both local examples cleared 300 ms at P95. The [projector handout](../../../output/pdf/Playlist-Bridge-Day14-Timing.pdf) shows the two traces and the source excerpts. [Raw timing rows](browser.json) contain no inputs or response IDs.

## What ran

- The [API](../../../deployment/day14/api.py) starts one [CPU engine](../../../deployment/day14/engine.py) on the presentation Mac. The [client](../../../app/day14.py) renders the [versioned response](../../../deployment/day14/contract.py). A session reuses its local HTTP connection. No result cache, cloud request, training, protected label or listener study was involved.
- For the known-song preset, exact MLP scores and directed training neighbours generate the pool. The Day 13 blend combines neural, curator, tag, Cornac BPR and original rank signals. Artist MMR reorders pairs. Each reason reports underlying evidence and the largest positive weighted score component where available. This route differs from both the archival OpenSearch fusion pools and the frozen release.
- For the new listener, each endpoint is a set of tags. Training popularity fills gaps if necessary. Missing outer transition counts stay unknown. This tests a listener without history using the warm song catalog. It cannot establish retrieval quality on unseen tracks.
- The [browser probe](../../../scripts/day14_browser.js) measured one initial click and 30 sequential follow-ups per mode. After the new response marker it waited one animation frame, checked for five bridges and route evidence and rejected a fallback or hidden tab. The gap between attempts was 100 ms. The companion API observation came from the page’s round-trip value. The measurement begins after page and model startup. Each mode has its own first observation.
- The [handout generator](../../../scripts/day14_handout.py) verifies nearest-rank P50, P90, P95 and P99 against both columns of the 30 retained rows per mode. With 30 repeats, P95 is the 29th sorted observation and P99 is the maximum. One session and one preset per mode cannot support a population confidence interval, a concurrency guarantee or a causal speedup. A prior longer attempt was interrupted without a complete trace. It is excluded.

## Boundaries and recovery

The earlier [EXP-83](../sprint6_v1/REPORT.md#exp-83--availability-caching-and-latency) live search and local graph profile took 531.06 ms P95 over 200 follow-ups and missed the separate 150 ms application goal. The paths, inputs and clocks differ. No combined OpenSearch and Neptune application latency follows. The browser marker approximates visible completion. It does not include human reading time or measure rendering of every off-screen pixel.

A busy worker or a 250 ms wait triggers a clearly labeled popularity fallback. An unknown input gives an empty result. A service failure clears earlier cards. The app accepts an optional choice only after an explicit switch, row selection and save. Leave the switch off during review. [Tests](../../../tests/test_day14.py) exercise rejection of duplicate IDs, isolated temporary event storage, the timeout branch, validation and both presets. No participant data was collected.

For another authorized rehearsal use the [operating guide](../../../docs/professor_walkthrough.md). For a new measurement only, select each preset in the visible local tab and run the saved asynchronous probe with its exact radio label and 31 clicks. Retain the first row separately and save each new trace under a different version. An approved private host and representative traffic would be needed to test the complete service.
