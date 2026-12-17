# Playlist Bridge on the web

[Make a mix](https://rayyanpasha89.github.io/playlist-bridge/) · [Explore the research](https://rayyanpasha89.github.io/playlist-bridge/#research) · [Use the full local Studio](studio.md) · [Check the evidence for Stages 1–3](final_stage_audit.md)

The public editor lets someone try the playlist idea on a phone or laptop. It ships as seven static files, including a marker for GitHub Pages. Its JavaScript ranks suggestions on the device. The separate Studio service uses the full historical catalog, neural features and trained models on the prepared Mac. Only the results of those research experiments belong in the project scorecard.

## Try it

1. Choose **Start** or **End**. Search for a title or artist, or select **Add your own song** and enter a title, artist, style and energy from 1 to 5. Changing an endpoint updates all five choices. Select the arrows to reverse the direction.
2. Choose **Smooth**, **Lift it up** or **Wind down**. Select any pair. **Why this pair?** explains the requested and actual energy levels, shared styles, repeated artist credits and total cost. The cassette label shows the selected mix number.
3. Use **Save mix** to keep the four tracks in this browser. **Export .txt** downloads an ordered track list. Selecting an individual title opens a Spotify search in a new tab. A search can return multiple recordings or none. This app does not play audio or change any streaming account.
4. **Research** separates pipeline, model and outcome comparisons. Expand **How to read the scores** for Recall@100, Precision@10, NDCG@10, exact pairs, diversity and p95. In **Would more finished mixes cover the cost?** change a save-rate or expense assumption. For 10,000 eligible sessions, ₹5 per additional save and ₹1,000 cost, 200 extra saving sessions would cover the cost. No uptake or profit has been observed.

## How a suggestion is made

The [library and scorer](../web/music.js) contain 72 independently chosen examples with hand-assigned style and energy labels. No training rows, listening histories, lyric counts, measured audio values or predictions were exported from the research catalog. This is a small, transparent rule for exploring the product.

- **Candidates.** Remove both endpoints. The initial library leaves 70 possible songs for the first gap and 69 for the second. Enumerate 4,830 ordered pairs with different songs. A typed song can become a candidate again if it is no longer an endpoint. Up to 200 songs can be present in one tab.
- **Ranking.** Interpolate one-third and two-thirds of the way from the opening energy to the closing energy. Add 0, +1 or −1 for the three controls and clip each target to [1, 5]. Add absolute differences from those targets, 0.75 for each adjacent transition without a shared style and 1.5 per repeated artist credit after its first appearance. An artist credit represents the full displayed string, including collaborations. Lower cost ranks first. Library order resolves ties. The weights are design choices without a learned calibration.
- **Diversity.** Walk that order, skipping a pair if either of its middle songs already appeared. Stop after five pairs. New listeners can explore without sharing an account or importing listening history.

**Privacy.** Searches, custom tracks and scoring run in the tab. There is no analytics code, login or application database. GitHub Pages receives ordinary requests for the site files. A Spotify link sends the selected artist and title to Spotify only when followed. Saved mixes retain song metadata in local storage, which is shared by the browser profile on that origin. The app accepts at most 100 saved mixes. Remove them under Saved. Export before clearing browser data. New songs outside saved mixes disappear on reload. Treat browser storage as a convenience, especially for file URLs and private browsing.

## Verification and reproduction

On 17 December, [the exhaustive check](../scripts/web_pairs.cjs) tested all 72 × 71 ordered endpoints under three settings. All 15,336 builds returned five valid, cost-ordered pairs with ten distinct middle songs. This checks structure, without measuring recommendation relevance. The [browser test](../scripts/web_check.cjs) ran at 320, 390, 800 and 1,360 pixels with outside requests blocked. It exercised song entry, keyboard search, direction, duplicate handling, storage, removal, downloads, the research cards and calculator. A separate blocked-storage context still exported a mix. The six served assets matched the reviewed source bytes over HTTPS. The same browser checks passed on a copy downloaded from Pages.

Open the [web entry point](../web/index.html) from an extracted copy. No server, private data or Node installation is needed for use. The browser regression requires Node, Playwright Core 1.57.0 and Chrome. Set `PB_CHROME` if the executable differs from the default macOS location.

```sh
node scripts/web_pairs.cjs
node scripts/web_check.cjs
.venv/bin/python -m pytest -q tests/test_public_web.py
```

The public research cards must equal the ten aggregate cards returned by [Studio evidence](../deployment/studio/evidence.py). The [public file test](../tests/test_public_web.py) checks the file list, offline references, static content policy and card parity. Only the reviewed `web/` subtree belongs on the separate `gh-pages` branch. Keep the Python server, training inputs and cloud access off that branch.

## Offline copy

Extract the ZIP, open **Start Here.html** and keep its folder together. The offline editor, interactive dashboards, rendered Markdown reports and source listings work without a connection. Technical links to external references and localhost still need their own services. For privacy, notebook outputs are removed and server-dependent HTML templates are shown as source. A revision file and SHA-256 manifest identify the contents.

To rebuild from the reviewed public main revision, use a separate Python environment with `markdown-it-py==4.0.0` and `mdurl==0.1.2`. Run `python scripts/offline_kit.py Playlist-Bridge-Offline.zip` with an unused filename. The [builder](../scripts/offline_kit.py) reads committed files, checks relative links and anchors, refuses an existing output and reads back every ZIP member. It does not copy the working directory.
