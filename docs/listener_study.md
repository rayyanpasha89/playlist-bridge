# Listening study · researcher guide

**Prepared, no participants enrolled.** Keep the public demo separate. Recruitment, data collection, audio rights and any institutional approval need confirmation before starting. Run on a supervised private computer. Do not expose the server to the internet, publish a playlist or send someone the private deck. Close the rehearsal before collecting data. Show each person a fresh tab and avoid retaining any link between participants and session order.

## Design and decision

Ask whether creators would choose the experimental bridge more often than the frozen reference. Target 20 adult volunteers, ten assigned comparisons each. If fewer are available by the agreed end, report actual numbers and missing judgments. Do not stop for a favorable score. Treat fewer than ten people in a contrast as descriptive only. Obtain voluntary informed consent. Read the on-screen disclosure, agree on retention and local data handling before recruitment and make skipping or stopping easy. No audio recording, names or contact fields. Submitted anonymous entries cannot be withdrawn by name. Close the tab between people. A fresh tab creates a new allocation on consent, so a facilitator must prevent repeat enrollment.

The [builder](../deployment/study/deck.py) checks the EXP-85 validation ledger and panel digest. It randomly orders those whole cases with seed 42, retaining fully known bridges with distinct labeled alternatives, no repeated identity within a route and complete text. Nine otherwise eligible cases were skipped for label duplication or missing text before reaching 200. This estimates preference conditional on **disagreement and warm support**. It excludes identical outputs and cannot establish population-wide satisfaction. All cases were previously used for development. The previously released panel is excluded.

Each pack compares the first challenger pair with the first frozen pair four times, the opening-only baseline three times and the recorded historical pair three times. Order is randomized, challenger on each side five times. Sources and IDs stay hidden. Different people receive disjoint cases. Music familiarity can still reveal a historical order. Randomized display does not eliminate recognition, genre selection or convenience sampling bias.

### Allocation audit before enrollment

The [design check](../deployment/study/design.py) verified the [assignment summary](../experiments/results/quality_v1/study_design.json) against the saved builder, validation cohort and ledger. All 200 endpoint pairs are distinct. Each side shows four distinct identities with text. Collection, rehearsal and export verify the original deck digest. Stop on a mismatch and investigate the existing files. Never regenerate the deck to rebalance a realized comparison.

| Challenger against | Challenger A | Challenger B | Assigned comparisons |
|---|---:|---:|---:|
| Frozen reference | 46 | 34 | 80 |
| Opening only | 29 | 31 | 60 |
| Historical pair | 25 | 35 | 60 |

These are assignments. There are **zero listener observations** at this checkpoint. With full completion a consistent preference for the first side alone would give a net +0.15 in the reference contrast. Disclose actual side counts, show the four preference outcomes by side and treat disagreement between sides as a reason for caution. Keep the participant-weighted primary estimate unchanged. Do not choose a more favorable stratum after collection.

## Operation

The deck already exists locally. Verify it with `.venv/bin/python -m deployment.study.design`. This reads no responses. Only for a new authorized checkout with the matching private inputs, run `.venv/bin/python -m deployment.study.deck` once under `umask 077`. It refuses replacement.

For rehearsal from the repository root use the following command. It uses pack one, skips model loading and never opens the response database.

```bash
PB_STUDY=preview .venv/bin/python -m streamlit run app/app.py --server.address=127.0.0.1 --server.port=8503 --browser.gatherUsageStats=false
```

Only after explicit approval, set PB_STUDY to collect and PB_STUDY_APPROVED to yes for the private process, under umask 077. Keep agent API disabled. One anonymous code is generated per consent. SQLite assigns one pack under a write lock and rejects repeated positions, changed decks and a 21st allocation. Closing early leaves remaining tasks missing. A skip does not become a tie. The UI has no results view. After closing collection run `.venv/bin/python -m deployment.study.results` to create a fresh private directory under artifacts/listening with anonymized judgments.csv and summary.json. The deck, database and CSV must stay private. Never merge automated fixtures or general demo reactions with this study.

Only independently authorized MP3 previews may be supplied in artifacts/listening/audio. Name each file by the corresponding local catalog row followed by .mp3. The rights.private JSON maps that decimal row string to an object with permitted set to true, sha256 of the authorized bytes and a transcript or accessible description. Confirm license, expiry, playback context and uniform duration before the session. All tracks on both sides must be covered. Missing coverage suppresses both sets of players. Changed files stop the comparison. There is no preview collection on this Mac. Participants can use their own licensed player for both sequences or judge the song information. Record self-reported listening separately. No published clips, scraping or playback tracking.

## Analysis

Primary descriptive outcome is net preference for challenger versus frozen among participants who report hearing both sequences. Score a challenger preference +1, comparator −1, tie or neither 0. Report all four counts. Average within person then equally across people. Use participant bootstrap percentile intervals with 5,000 draws and seed 42 for groups of at least ten people. Zero-width resamples do not prove certainty. Report skips, unanswered tasks, consented people, completed comparisons, side balance and the number contributing per contrast.

Also report paired 1–5 differences for coherence, smoothness, novelty, discovery and willingness to save. These ordinal scores and comparisons against the opener and historical pair are exploratory. Metadata and partial listening are a separate stratum. A reported preference is neither a save event nor evidence of retention. No model change or population claim follows from this pilot.
