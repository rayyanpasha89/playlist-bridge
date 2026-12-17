# EXP-120 · Can the local editor show five choices within 300 ms?

**Yes, in this rehearsal.** All 300 measured builds returned five pairs on the requested route with no automatic fallback. The slowest fresh-route browser p95 was 64.7 ms on this Mac. A fresh page took 80.7 ms to show the default bridge after model startup. **This is an engineering measurement.** It says nothing about whether the choices sound good or a private cloud host would meet its budget.

[Protocol b23d52d](../../../docs/studio_protocol.md) · [browser runner 0f3527a](../../../scripts/studio_browser.cjs) · [timing rows and source hashes](browser.json) · [read-only audit](../../../deployment/studio/check.py) · [local guide](../../../docs/studio.md)

## What was measured

December 17, 2026. Separate fresh loopback process on the presentation Mac, CPython 3.12.16, CPU inference, Chrome 159.0.8154.59 with Playwright Core 1.57.0, headless, visible document state, 1,360 × 940 viewport. No existing profile or human actions. The test client restricted page requests to the local origin. Model startup, typing, choosing search suggestions and the user's reading time are excluded.

For the four song styles, 6 opening searches × 5 closing searches yielded 30 distinct selected combinations. Rotate the style order on each combination. Run each once with an uncached result and again immediately. Count 120 fresh and 120 cached song requests. Tags and Popular repeat their presets 30 times each without the song response cache. The server still holds models, indexes and popularity counts in memory. The initial navigation used another preset and is separate from the 300 builds. The benchmark and main app are separate processes.

| Route | Builds | Browser p50 | p90 | p95 | p99 | Server p95 |
|---|---:|---:|---:|---:|---:|---:|
| Balanced | 30 | 48.5 | 64.5 | 64.7 | 65.1 | 30.536 |
| Deep search | 30 | 48.2 | 49.5 | 49.9 | 64.1 | 25.877 |
| No repeats | 30 | 48.3 | 63.5 | 64.6 | 64.6 | 27.464 |
| More discovery | 30 | 48.4 | 49.6 | 49.9 | 50.0 | 26.482 |
| Moods & genres | 30 | 48.2 | 49.5 | 49.8 | 49.9 | 6.836 |
| Popular | 30 | 48.1 | 48.9 | 49.1 | 49.4 | 1.206 |
| Balanced (cached) | 30 | 48.5 | 49.0 | 49.3 | 49.3 | 1.163 |
| Deep search (cached) | 30 | 48.5 | 49.3 | 49.7 | 50.1 | 1.182 |
| No repeats (cached) | 30 | 48.5 | 48.9 | 49.0 | 49.4 | 1.117 |
| More discovery (cached) | 30 | 48.6 | 49.1 | 49.6 | 49.9 | 1.152 |

All times in milliseconds. Nearest-rank p95 is the 29th ordered value of 30. Here p99 is the maximum. The small serial samples give coarse tail estimates. Hardware load, model and disk cache warmth, automation overhead, request interception and display cadence all matter. The p95s cannot establish a platform-wide performance ranking or a concurrent service guarantee.

The **browser clock** begins on the build click. A new result marker triggers two animation frame callbacks, allowing a render between them. The check requires five rows, a selected pair, both explanation titles and a visible document. The app's on-screen update time ends before those callbacks. **Server time** starts after parsing inputs and includes the worker and response check. It stops before JSON transmission. The initial browser navigation was 80.7 ms with 35.643 ms of server computation. Neither clock measures physical screen presentation. Despite cheap cached server responses, browser repeat p95s still clustered around 49 ms.

## Functional checks and limits

- A separate Chrome run exercised keyboard selection, swapping, all styles, no-repeat first-pair parity, explanation bars, an external selection from the local catalog, custom-pair attribution removal, export, save, reload, rename, delete, duplicate endpoints and unknown tags. It checked 320, 390, 480, 768, 925 and 1,360 pixel widths for overflow.
- The runner simulated a labeled fallback, a network failure, a delayed obsolete reply, and corrupted local storage. It confirmed recovery, temporary opt-in event export and clearing. Browser-only tests used disposable storage. [HTTP and CPU tests](../../../tests/test_studio.py) exercise busy/timeout behavior, strict inputs, origin checks, catalog identity, numerical contributions and agreement with the original challenger on the preset. These checks do not measure user adoption.
- The live-search result of **531.06 ms p95** used OpenSearch and a local graph in [EXP-83](../sprint6_v1/REPORT.md). It missed the service goal. The 150 ms EC2 charter target remains unmeasured. The [Day 14 preset timing](../day14_v1/REPORT.md) used a different client and measurement boundary. No speedup claim follows from comparing those clocks.
- Original inputs and recommendations are absent from the receipt. The archive retains route, request order, completion indicators, cache status and timing only. A future measurement must use a new path. No ratings, listener study or shared resources were involved.
