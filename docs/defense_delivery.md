# December 18 defense · delivery receipt

## Present from one file

Use the [complete PowerPoint](../output/Playlist-Bridge.pptx). In LibreOffice Impress, choose **View → Notes** to rehearse. Use Slide Show for the audience. On slides 1–12 the script comes first, then optional questions and evidence. The 15-minute talk aims for 13:35. The app gets a fresh 10 minutes. Slide 13 contains the launch link and a short route through the demo. Switch to Lab at 2:20, inspect pairs at 5:15, then edit and save at 8:10. Return to slide 16 by 10:00 for a separate 10-minute viva.

Use the prepared Mac for the full demo. If needed, show the saved screens on slides 13–15 and explain that they show a previous request. The QR code on slide 16 opens the separate public editor. The private runtime and AWS services are unnecessary for the saved walkthrough.

All 16 slides and notes pages rendered in LibreOffice Impress. The [checks](../tests/test_timed_defense.py) cover the notes, schedule, working chart data, editable diagrams and saved results. The [instructor matrix](instructor_matrix.md) maps the current slide numbers. Native Microsoft PowerPoint, venue equipment and actual speaking pace remain unverified.

## Archived 11-slide edition and presenter guides

Project the [editable PowerPoint](../output/defense/Playlist-Bridge-15-Minutes.pptx) or [matching PDF](../output/defense/Playlist-Bridge-15-Minutes.pdf). Keep the [bookmarked presenter guide](../output/defense/Playlist-Bridge-Presenter.pdf) on a second screen or print the [two-sided prompts](../output/defense/Playlist-Bridge-Desk-Cues.pdf). The 15-minute [script](timed_defense.md) aims for 13:20. The [ten-minute demonstration](timed_demo.md) follows on a fresh clock, then [ten minutes of questions](timed_viva.md). These are practice targets.

Use [Discover and Lab](http://127.0.0.1:8508/) on the prepared Mac. The [launcher](../scripts/Start-Bridge.command) restores the loopback service. The [comparison edition](http://127.0.0.1:8507/) and [Studio](http://127.0.0.1:8506/) are separate backups. If needed, show saved screens and the diagram on slides 2, 4 and 10. The QR code opens the independent public editor.

The [technical slide set](../output/defense/Playlist-Bridge-Stage-Results.pdf), [instructor matrix](instructor_matrix.md), [source guide](defense_evidence.md) and [experiment stories](experiment_stories.md) support follow-up questions. The [timed presentation checks](../tests/test_timed_defense.py) compare the spoken text with native notes, chart values with saved results and embedded workbooks, and diagram arrows with editable shapes. The matching PDFs were rendered with LibreOffice. Native PowerPoint and room equipment still need a venue check.

The local presenter ZIP is `artifacts/Playlist-Bridge-Presenter/Playlist-Bridge-2PM.zip`. It contains only presentation documents. The original offline application package below stays separate.

## Archived package for the 24-slide reference edition

The local folder is `artifacts/Playlist-Bridge-Defense-Final`. Extract `Playlist-Bridge-Defense.zip` and open `Playlist Bridge/Start Here.html`. An extracted copy is already beside the ZIP. The editor in that folder is the 72-example offline edition. An independent check found 928 archive members, 150 HTML pages, 2,411 relative links and zero unresolved files or anchors. The browser opened all twelve HTML destinations linked from the start page with external requests blocked. The five presentation and guide files matched the final source bytes. Chrome exercised the offline editor at four widths. The assembled ZIP is outside Git.

|Input|Identity|
|---|---|
|Earlier public source|00ab2bca91c2595ccf00e9d333636ffd6ae2c168|
|Public offline ZIP, SHA-256|095b627f5b384b2342c16e7f0f9a64c7416319880c2806345c107d1a9b97bd0c|
|Reviewed local content revision|ab353902c62a8389dc7f509962290cf5d3d50feb|
|Final ZIP, SHA-256|1d3a93b70609c7f0f638450722bf6f2d706b9a9a23e6d05aff805eb41d856f23|

The [assembler](../scripts/final_submission.py) and [presentation regression tests](../tests/test_defense_delivery.py) are tooling outside that content snapshot. The assembler reads the earlier immutable archive, checks the exact change list, reads approved regular files from Git, escapes server-only HTML templates, rebuilds markdown pages, validates links and emits checksums. It will not replace a directory. Two independent builds on the prepared machine were byte-identical. The ZIP stays outside Git. The public source and five presentation files can be reviewed separately from the private runtime.

### Reproduce the archived package on the prepared machine

The build needs the two local revisions and the verified earlier offline ZIP. Use Python 3.12 with markdown-it-py 4.0.0. The browser checks use Playwright Core and installed Chrome. Use a new output directory for any rebuild.

```sh
export PYTHONPATH="$PWD/artifacts/interim-review/tools:$PWD/artifacts/release.pN6IL8Ji/renderer"
export NODE_PATH="$PWD/artifacts/final-check.R73X6LYJ/browser/node_modules"
.venv/bin/python -m scripts.final_submission artifacts/defense-reproduction
shasum -a 256 artifacts/defense-reproduction/Playlist-Bridge-Defense.zip
node scripts/web_check.cjs "artifacts/defense-reproduction/Playlist Bridge/web"
.venv/bin/python -m pytest -q tests/test_defense_delivery.py
```

The [document generator](../scripts/print_defense.cjs) creates the three supporting PDFs from their Markdown sources. Run it with a previously unused folder. The editable presentation itself is the master for slide revisions. Check notes, links, rendered geometry and chart workbooks after any changes.

### Earlier rehearsal checks

The prepared run exercised keyboard operation, both motion preferences, selected and rejected traces, the penalty path for a traced pair, unavailable retrieval cutoffs and the EXP-124 record. A direct rehearsal from the mode chooser through saving an edit issued one model build. The two winners moved from 3 and 10 to 1 and 1. The final displayed pair moved from ninth to fifth. The two Apple clocks were checked separately. Venue audio and delivery time still need a human room check.

The final real-UI Python run passed all 363 tests in 91.91 seconds, including the new deck and workbook assertions. All 15 frozen source bindings still matched. No protected inference was run for this work.
