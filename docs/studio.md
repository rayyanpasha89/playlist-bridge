# Playlist Bridge Studio

The primary December 18 experience is [Discover and Lab](acceptance.md) on 8508. This guide covers the two preserved alternatives.

**[Open the editor](http://127.0.0.1:8506/) · [Saved mixes](http://127.0.0.1:8506/#saved) · [How it works](http://127.0.0.1:8506/#evidence)**

Studio is a local tool for someone building a playlist. Pick an opening and closing track and compare five two-song bridges. The catalog contains 85,051 songs from historical playlists. Studio exports a text track list. Audio, streaming account access and cloud sync are outside the prototype.

Anyone with a browser can [try the separate web editor](https://rayyanpasha89.github.io/playlist-bridge/). It has 72 hand-selected examples, local additions, saved mixes, a calculator and research charts. Its [browser-side scoring rule](web_edition.md) is separate from Studio inference.

## Local comparison

For the comparison backup, open the [comparison edition](http://127.0.0.1:8507/) on the prepared Mac. Double-click [Start-Workshop.command](../scripts/Start-Workshop.command) if it is offline. It checks the process and port before reuse. Leave the launcher window open. Each server uses a different port and has separate browser saves. Keep the 8506 editor ready as a backup.

1. Start with **Balanced**. The preset runs automatically. Choose **Why these songs?** for each song’s rank before and after scoring, then the pair’s place before and after artist diversity. A smaller rank number means an earlier result. The first pair stays first on the preset. Choose row 05 to see a pair move from ninth to fifth.
2. Return to row 01 and choose **Compare & remix**. In **Deep search**, choose **Second pick** in row 01. You can keep the other song or choose another first pick. The two songs must differ. **Show ten distinct picks** offers the optional No repeats result. **Reset picks** restores your selection.
3. Choose **Use this mix**, **Save mix** and **Saved**. A new combination has no model score. Under **Create**, choose **Moods & genres** and **Build my bridges** for the two preset tag sets. **Popular** needs no inputs.
4. If a comparison fails, **Try again** once. The current pair stays in place. A missing rank trace leaves the original contributions visible. For a stopped service, use the launcher or the 8506 fallback. The **Make a mix** link in the extracted offline package uses the separate browser algorithm.

The [comparison server](../deployment/studio/workshop.py) replays Balanced using the same worker, checks identities and scores for all five rows, then reports just the extra ranks. It has a separate cache of up to 128 traces. The 8506 timings do not cover this additional work. The [browser test](../scripts/workshop_browser.cjs) runs in disposable profiles with external requests blocked. See the [delivery checks](acceptance.md#local-demonstration) and [short speaking guide](presenter_guide.md).

## Start and recover

On the prepared Mac, double-click [Start-Studio.command](../scripts/Start-Studio.command). It reuses a healthy copy or loads the CPU models and opens the editor. Keep its Terminal window open. Control-C stops only the process launched there. Use the numeric loopback address so the same browser profile sees its saved mixes. Opening another profile or changing ports creates a separate storage area.

- **Start with the example.** The default mix appears automatically. Select **Why these songs?** to see both score breakdowns and the observed transitions. A shared playlist tells you that the start and end songs occurred somewhere in the same list. They could be many positions apart. Each adjacent count represents a separately observed transition.
- **Try another direction.** Type at least two letters of a title or artist. Choose a catalog entry by click or the arrow keys and Enter. Select **Swap direction** to reverse it. **Build my bridges** returns five pairs. **Reset** restores the preset. It leaves saved mixes alone.
- **Compare choices.** Try **Deep search** and **No repeats** with the same endpoints. The first pair stays fixed. The second option supplies ten different songs. **More discovery** can replace the fifth pair if all visible songs were among the 10,000 most popular. **Moods & genres** accepts up to six comma-separated tags per side. Unsupported tags prompt a retry. **Popular** works without any inputs.
- **Make it yours.** Select a row, click **Edit mix**, name the mix and use either pick list or **Add a different song**. Custom pairs have no model explanation. Select **Apply changes**, then **Save mix**. Open **Saved** to edit again, export or remove it. A four-song edit keeps the endpoints. A tag-only or popular mix saves just the two suggestions.
- **Show the evidence.** In **How it works**, select **Pipeline** for preprocessing and Stages 1–3, **Models** for the lyric and neural trials, or **Outcomes** for shared history, no repeats and the separate frozen test. **Read the scores** explains the metrics. **Would this pay for itself?** has editable assumptions. See the [business case and evaluation design](studio_value.md).

If the worker is busy or takes more than 250 ms, Studio labels the popular alternatives. Retry for personalized inputs. A connection or verification error clears the previous choices. Keep the tab open, restart the launcher and use **Reset**. If the verified private bundle is unavailable, use the [saved results](../experiments/results/studio_v1/REPORT.md). The [Day 14 demo](http://127.0.0.1:8505/), [reference](http://127.0.0.1:8501/) and [archived classroom walkthrough](http://127.0.0.1:8502/) have a separate [launcher](../scripts/Start-Walkthrough.command). The optional live classroom route is unnecessary.

## Current Balanced implementation

The launcher uses [exact partial selection](../deployment/studio/selection.py). It keeps the full catalog and changes how the first 1,000 neural candidates are selected and fused. [EXP-122](../experiments/results/studio_v1/selection.md) checked every candidate list and all five pairs on 200 requests. Run `.venv/bin/python -m deployment.studio.profile_selection` to verify the saved clocks without inference. If the new adapter is unavailable, run `scripts/studio.sh --original --port 8516` and open [the original editor](http://127.0.0.1:8516/). Browser saves are specific to the port. Return to 8506 for existing saves.

## What the app serves

| Selection | Actual algorithm | Evidence boundaries |
|---|---|---|
| Balanced | Local MLP and directed training neighbors. Normalize neural, curator, tag, Cornac BPR and rank scores, then decode pairs and apply artist MMR. | Bars show contributions for that gap. Studio makes no remote search. The classroom table used recorded three-source lists. |
| Deep search | EXP-84 eight-channel union, histogram gradient boosting over 46 features, 100 songs per gap, rank product and artist MMR. | Retrieval channels explain where the track came from. The rank is before pairing. Neither is a causal attribution for the tree model. |
| No repeats | EXP-119 takes the first ten distinct songs per column from Deep search and uses ten unique picks overall. | Variety on request. On 1,000 development playlists visible success increased from 40 to 55 and exact matches fell from two to one. |
| More discovery | EXP-85 checks the first 100 ranked pairs for a less popular fifth alternative if needed. | An exposure experiment. It cannot establish novelty to a particular listener. |
| Moods & genres | Training-vocabulary tag similarity with popularity fill, followed by pair selection. | A new listener can use warm songs. This does not demonstrate recommendation of previously unseen recordings. |
| Popular | Historical training membership counts. Timeout fallback also excludes known selected endpoints. | No inferred taste. Missing endpoint links are unavailable. |

All live inference is separate from [frozen warm-v1](model_card_warm_v1.md). [Training-only comparisons](../experiments/results/quality_v1/final_checks.md) explain why Studio serves neither lyrics nor the new listwise ensemble.

## Privacy and dependencies

- Search and scoring run only on this Mac. The bounded in-memory cache holds up to 128 model and ordered-song requests until eviction or process exit. There is no persistence of searches on the server. This unauthenticated loopback app is for one trusted machine. Do not share its port or expose it publicly.
- Saved mixes use this browser's local storage, up to 100 entries. People using the same profile can see them. Export first if you intend to clear browser data. Activity logging starts off. **Privacy & activity** can keep up to 500 timing and action events for new requests in this tab. Turning the switch off or reloading clears them. Downloaded files remain on disk. No song IDs, search strings or mix names enter the activity export. Leave it off during public demonstrations. The log cannot estimate unbiased click-through or an online treatment effect.
- The prepared environment uses Python 3.12, the checked CPU release bundle, warm catalog, sprint ranking assets, verified EXP-84 model and binary membership file. See the [CPU rehearsal](cpu_rehearsal.md) for the earlier installation scope. Studio also reads aggregate reports in the checkout. It needs no raw lyric archive at runtime. A public clone omits private assets. There is no clean-install or Linux claim for this new editor.

## Verification

Run from the checkout root. These checks read existing reports. The private flag checks the original file hashes and reconciles the saved results for all 1,322 internal training checks. It aligns each row with its control, verifies all nine model variants including the individual neural seeds, and recomputes the two primary paired intervals from the archived scores. No model is loaded or fitted. It reads no participant responses or protected labels. The server flag checks only Studio on loopback.

```sh
scripts/Start-Studio.command --check
.venv/bin/python -m deployment.studio.check --private --server
scripts/Start-Walkthrough.command --check
.venv/bin/python -m deployment.sprint.defense_check --servers
PYTHONPATH=artifacts/interim-review/tools PLAYLIST_BRIDGE_UI_REAL=1 .venv/bin/python -m pytest -q --disable-warnings --tb=short
```

The [Chrome check](../scripts/studio_browser.cjs) uses Node, Playwright Core 1.57.0 and the installed Google Chrome application. Set `NODE_PATH` to the prepared tools directory containing `playwright-core`, then run `node scripts/studio_browser.cjs --check 8506`. Set `PB_CHROME` to change the executable path. The test uses a disposable browser profile and synthetic actions. No participant log or saved mix is read.

The existing [EXP-120 receipt](../experiments/results/studio_v1/browser.json) is complete. For a genuinely new measurement on a changed build, use a separate fresh process via `scripts/studio.sh --port 8526` on a free port. Before sending any requests to it, use `node scripts/studio_browser.cjs --measure 8526 <new-private-file>`. The runner refuses replacement. Preserve incomplete traces. Review timing rows before any publication. No live AWS call is part of these steps.

The [per-stage profile](../experiments/results/studio_v1/REPORT.md#exp-121--where-does-the-time-go) is also complete. Its [runner](../scripts/studio_phases.cjs) accepts a separate fresh server port and an unused private output path. Use the read-only checker above for rehearsal. The timing and stage scripts are for new measurements only.
