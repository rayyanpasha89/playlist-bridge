# Playlist Bridge

Rayyan Pasha · solo recommender systems capstone · December 18, 2026

**[Try the live web app](https://rayyanpasha89.github.io/playlist-bridge/) · [Research and scores](https://rayyanpasha89.github.io/playlist-bridge/#research) · [Stages 1–3 and instructor requirements](docs/final_stage_audit.md) · [Technical report](docs/technical_report.md)**

Choose the first and last songs. Playlist Bridge offers five pairs for the middle. Compare the choices, inspect the reasons and save or export a four-song mix.

## December 18 defense

[Open Discover and Lab on the prepared Mac](http://127.0.0.1:8508/) · [Launcher](scripts/Start-Bridge.command) · [Verified scope](docs/acceptance.md) · [Instructor matrix](docs/instructor_matrix.md)

**[Present these 11 slides](output/defense/Playlist-Bridge-15-Minutes.pptx) · [Matching PDF](output/defense/Playlist-Bridge-15-Minutes.pdf) · [Presenter guide with clickable contents](output/defense/Playlist-Bridge-Presenter.pdf)**

|Time available|What to use|
|---|---|
|15 minutes for the talk|[Slide script and plain explanations](output/defense/Playlist-Bridge-Slide-Script.pdf) · [Two-sided desk cues](output/defense/Playlist-Bridge-Desk-Cues.pdf). Aim for 13:20.|
|10 minutes for the demo|[Clicks, words and fallback routes](output/defense/Playlist-Bridge-10-Minute-Demo.pdf). Reset the clock and finish by 9:20.|
|10 minutes for questions|[Twelve practice questions](output/defense/Playlist-Bridge-10-Minute-Viva.pdf) · [Sources and model settings](output/defense/Playlist-Bridge-Evidence.pdf) · [Fifteen experiments](output/defense/Playlist-Bridge-Experiments.pdf).|

Keep the detailed stage results ([PowerPoint](output/defense/Playlist-Bridge-Stage-Results.pptx) or [PDF](output/defense/Playlist-Bridge-Stage-Results.pdf)) for questions. They follow the same topic order. The [72-question handbook](output/defense/Playlist-Bridge-Viva-Handbook.pdf) uses the slide numbers of the [long reference edition](output/defense/Playlist-Bridge-Final.pdf).

Start with **Discover → Make a bridge → Lab**. The local app preserves one result and its trace across both modes. [Playback and recording identity](docs/playback.md) explains the opt-in sampler and local file queue. Studio on 8506 and the comparison edition on 8507 remain separate backups.

[EXP-123–125](experiments/results/v2_123/REPORT.md) found 461 of 2,644 internal training targets at 100 versus 443 for matched context. The gain was uncertain and exact recovery fell. The 50% goal remains open. GitHub contains the source, aggregate results and presentation. The trained models and private data stay on the prepared Mac. The public web edition uses 72 independent examples.

| Where to start | What it runs |
|---|---|
| [Public web edition](docs/web_edition.md) | 72 independently selected songs, your own entries and browser-side style and energy matching. Works offline by opening the [web folder](web/) entry point in an extracted copy. |
| [Discover and Lab](docs/timed_demo.md) | Use the [local launcher](scripts/Start-Bridge.command) on the prepared Mac. After the talk, follow one pair from the five recommendations to the ranking trace. [Classroom service checks](docs/deployment_window_runbook.md#december-18--narrow-classroom-check) are separate. |
| [Studio on the prepared Mac](http://127.0.0.1:8506/) | The full 85,051-song editor, trained models, six routes, edits and explanations. [Start and recover](docs/studio.md). Private assets stay off GitHub. |
| [Evidence and business case](docs/studio_value.md) | The research results use the historical playlists. The web edition has its own scoring rule. The editable calculator illustrates assumptions about additional saves and cost. |

**Studio speed comparison.** [EXP-122](experiments/results/studio_v1/selection.md) reduced Balanced retrieval p95 from 17.47 to 3.58 ms on 200 paired requests. Every candidate list, displayed pair and contribution matched. Another 20 uncached builds took 49.3 ms p95 in the browser. [Classroom AWS](docs/deployment_window_runbook.md) remains separate. Joint private hosting is unverified.

**What changed in EXP-114–121.** [Lyrics, playlist walks and two new ranking trials](experiments/results/quality_v1/final_checks.md) failed to improve early results reliably. Keep the frozen release separate. Studio offers **Balanced** for transparent scoring, **Deep search** for the wider candidate pool and **No repeats** for ten distinct middle songs. No repeats improved visible success on 15 more playlists per 1,000 in development but reduced exact pairs from two to one. [All 300 local builds](experiments/results/studio_v1/REPORT.md) showed five choices. Local timing excludes startup and leaves the remote latency issue open.

### Earlier classroom materials

[Professor walkthrough](docs/professor_walkthrough.md) · [Clickable presenter notes](output/pdf/Playlist-Bridge-Walkthrough.pdf) · [Classroom outcomes](experiments/results/sprint6_v1/walkthrough.html)

[Two-page defense brief](output/pdf/Playlist-Bridge-Defense-Brief.pdf) · [Technical report](docs/technical_report.md) · [What reaches the screen?](experiments/results/quality_v1/visible.html)

**For an aggregate-only review, use the [offline defense dashboard](experiments/results/quality_v1/defense.html)** or its [67-row CSV](experiments/results/quality_v1/tournament.csv). Download the HTML and open it locally. It needs no credentials, dataset, network or Python. The first chart follows 1,000 playlists from catalog eligibility to five displayed bridges.

The experimental ranker raised position Recall@100 from 11.00% to 15.85% and from 12.60% to 16.05% on disjoint samples from the same validation period. Each sample had **two exact pairs in 1,000 queries**. On 588 first-sample playlists where both hidden artists differed from both endpoints, recall rose from 9.01% to 12.59%. Neither approach recovered an exact pair at five in that subgroup. The [analysis](experiments/results/quality_v1/REPORT.md) explains why. Listener preference remains unmeasured. The protected release remains warm-v1.

[Artist recovery and cold discovery](experiments/results/quality_v1/discovery.html) examines the gap between exposure and recovery. The [optional local example](docs/sprint_demo.md#optional-cold-song-demonstration) could replace a repeated fifth-row song with an unseen recording on 832 of 1,000 playlists. It recovered zero cold targets and missed the acoustic improvement criterion. The primary demo and warm-v1 remain unchanged.

**December 17 · Sprint 6** [Readiness and rubric](docs/sprint_readiness.md) · [New quality results](experiments/results/quality_v1/REPORT.md) · [Measured tournament](experiments/results/sprint6_v1/REPORT.md) · [Live demo](docs/sprint_demo.md) · [Defense narrative](docs/sprint_defense.md)

**15 December 2026 · Day 11.** [Instructor checklist](docs/day11_readiness.md) · [Schema](SCHEMA.md) · [Data audit and retrieval results](docs/day11_data_report.md) · [Verification and cloud gates](docs/day11_operations.md) · [Defense notes](docs/day11_defense.md)

The [warm-v1 model card](docs/model_card_warm_v1.md) describes the evaluated release. The original plan below records earlier design goals. Warm OpenSearch and Neptune ingestion passed scoped verification. The classroom search route missed the client latency target. The app uses a local graph on the Mac.

## Objective
Given an opening track A and a destination track D, recommend two intermediate tracks B and C to produce a coherent A → B → C → D sequence. Compare dual-endpoint retrieval against single-endpoint and popularity baselines.

## Implemented architecture
1. Join Art of the Mix playlists, Million Song Dataset metadata and Last.fm tags by validated identifiers. Use chronological training histories.
2. Retrieve candidates with OpenSearch BM25 and learned vectors, plus directed graph evidence. Verify the private Neptune graph separately. Combine ranks with reciprocal rank fusion.
3. Compare the neural scorer, Cornac factors, normalized blends and a fitted logistic model on the same pools. The separate eight-channel challenger changes the candidate union.
4. Rerank with artist MMR and measure exposure. Historical popularity is a proxy. Logged assignment probabilities are unavailable.
5. Serve Studio locally with explanations, tag and popularity options, and a labeled timeout fallback. Preserve the Day 14 API and original Streamlit app separately. Joint hosting still needs a designated classroom host.

## Get started
The public aggregate check runs with Python 3.12 from the repository root. It reconstructs the dashboard and CSV in memory and refuses to overwrite changed evidence.

```bash
python3.12 -m deployment.sprint.defense
```

For the main demonstration on the prepared Mac, double-click [Start-Bridge.command](scripts/Start-Bridge.command). For the Studio backup, double-click [Start-Studio.command](scripts/Start-Studio.command). The [verification guide](docs/studio.md#verification) checks the local server, saved timing rows, model evidence and frozen source hashes without rerunning experiments.

For the earlier application, use the [private demo guide](docs/sprint_demo.md) and [tested requirements](requirements-sprint.txt). The public repository excludes weights, histories, evaluation cases, personal data and service configuration. With the verified local assets, `scripts/sprint_demo.sh quality` starts the CPU demo on loopback. The [blinded study](docs/listener_study.md) is a separate, consent-gated application mode.

## Repository layout
| Directory | Responsibility |
|---|---|
| data_pipeline/ | Dataset acquisition, cleaning, ID joins, train/test split |
| retrieval/ | Frozen local candidate generation, features and reference policy |
| deployment/day11/ | Data audit, OpenSearch ingestion and private graph tools |
| deployment/sprint/ | Service integration, profiling, matched ranking and dashboard |
| deployment/quality/ | Isolated challengers, archive diagnostics and CPU portability |
| deployment/studio/ | Local editor, catalog search, model adapters, browser assets and evidence checks |
| deployment/study/ | Blinded comparisons and private participant-level analysis |
| models/ | Cornac models, sequence scoring and cold start |
| reranking/ | MMR, novelty, propensity logging, bias analysis |
| app/ | Streamlit UI and explanation/feedback integration |
| evaluation/ | Baselines, held-out sequence recovery, accuracy and beyond-accuracy metrics |
| notebooks/ | Exploratory experiments |
| tests/ | Unit and integration tests |
| docs/ | Architecture and project milestones |

## Experiment journal

The [Day 5 charter](notebooks/Playlist_Bridge_Day5_Charter.ipynb) records the original question and targets. The [executed Day 6 comparison notebook](notebooks/Playlist_Bridge_Day6_Comparisons.ipynb) follows the project from popularity and transition counts through collaborative filtering and diversity reranking. It includes a side-by-side example for one real playlist.

| Question | What the first 1,000 test playlists showed | What to try next |
|---|---|---|
| Does knowing the destination help? | The opener found 6.9% of hidden tracks in 100 guesses per position. Both endpoints found 7.7%. The paired interval for the gain includes zero. | Expand the catalog and compare text retrieval, graph retrieval and their fusion under one candidate budget. |
| What do latent factors add? | Shrunk ItemKNN led on validation. On test, it scored 0.0192 on NDCG@10 and covered 70.1% of the pilot catalog. Implicit ALS scored 0.0191 and covered 90.8%. | Keep ItemKNN as the ranking reference and ALS as a challenger for broader discovery. |
| Does the listener see a wider range of artists? | MMR lifted artist diversity across ItemKNN’s five suggested bridges from 0.6706 to 0.6995. | Compare diversity settings on validation and log listener feedback in the app. |

The local pilot uses a catalog of 2,500 frequent training songs and tests known endpoints. The notebook reports misses for hidden songs outside that catalog, exact ordered-pair recovery, coverage, exposure concentration and local timing.

## Status

The classroom warm index and private graph passed separate live checks. The combined private application host remains unverified. Studio accepts catalog endpoints or descriptive tags. A separate prototype tested genuinely unseen endpoints. No listening study has started.

Across 2,000 development playlists, Recall@100 increased from 11.80% to 15.95%, with a curator-clustered gain of 4.15 percentage points [3.17, 5.24]. The display gain is less certain. On the second 1,000 playlists the challenger showed a correct song in its assigned position on 36 displays versus 26 for the reference. The [paired interval](experiments/results/quality_v1/visibility.json) includes zero. The five alternatives reproduced the exact historical pair just four times across all 2,000 cases.

### Research history

See the [chronological research timeline](docs/research_timeline.md) and [decision journal](docs/research_journal.md) for measured experiments, rejected hypotheses and remaining gates.

### Defense completion

[Master completion plan](docs/master_completion_plan.md) · [Days 1–14 checklist](docs/sprint_readiness.md) · [Presentation discoveries](docs/presentation_discoveries.md). The 2,500-song pilot above is historical. See the [full release card](docs/model_card_warm_v1.md) for the later 85,051-song evaluation. Keep the private demonstration on loopback.

### Local verification

Use Python 3.12 and the existing verified environment. The [demo guide](docs/sprint_demo.md#read-only-rehearsal) lists offline checks and startup modes. The real UI tests use label-free catalog endpoints. The resource-cache comparison, retrieval studies and protected evaluation already have saved results. Preserve them. Do not rerun training or live collection during a walkthrough.

On the prepared Mac, `.venv/bin/python -m deployment.sprint.defense_check --servers` verifies the saved results, private assets and two running local demos. The [offline CPU installation](docs/cpu_rehearsal.md) matched all 17 baseline cases on Apple Silicon with [55 pinned packages](requirements-cpu-macos-arm64.lock). A public checkout can verify the aggregate tournament and dashboard with `python3.12 -S -m deployment.sprint.defense`.

The [handout generator](scripts/defense_brief.py) uses optional ReportLab 5.1.3 in a separate tools environment. It reads public aggregate files and verifies an existing PDF byte for byte. The serving environment does not need a PDF library.
