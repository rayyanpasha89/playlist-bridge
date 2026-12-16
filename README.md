# Playlist Bridge

Rayyan Pasha · solo recommender systems capstone · December 18, 2026

**Start with the [offline defense dashboard](experiments/results/quality_v1/defense.html)** or its [67-row CSV](experiments/results/quality_v1/tournament.csv). Download the HTML and open it locally. It needs no credentials, dataset, network or Python. The first chart follows 1,000 playlists from catalog eligibility to five displayed bridges.

The experimental ranker raised position Recall@100 from 11.00% to 15.85% and from 12.60% to 16.05% on disjoint samples from the same validation period. Each sample had **two exact pairs in 1,000 queries**. On 588 first-sample playlists where both hidden artists differed from both endpoints, recall rose from 9.01% to 12.59%. Neither approach recovered an exact pair at five in that subgroup. The [analysis](experiments/results/quality_v1/REPORT.md) explains why. Listener preference remains unmeasured. The protected release remains warm-v1.

**December 16 · Sprint 6** [Readiness and rubric](docs/sprint_readiness.md) · [New quality results](experiments/results/quality_v1/REPORT.md) · [Measured tournament](experiments/results/sprint6_v1/REPORT.md) · [Live demo](docs/sprint_demo.md) · [Defense narrative](docs/sprint_defense.md)

**15 December 2026 · Day 11.** [Instructor checklist](docs/day11_readiness.md) · [Schema](SCHEMA.md) · [Data audit and retrieval results](docs/day11_data_report.md) · [Verification and cloud gates](docs/day11_operations.md) · [Defense notes](docs/day11_defense.md)

The [warm-v1 model card](docs/model_card_warm_v1.md) describes the evaluated release. The original plan below records earlier design goals. Warm OpenSearch and Neptune ingestion passed scoped verification. The classroom search route missed the client latency target. The app uses a local graph on the Mac.

## Objective
Given an opening track A and a destination track D, recommend two intermediate tracks B and C to produce a coherent A → B → C → D sequence. Compare dual-endpoint retrieval against single-endpoint and popularity baselines.

## Implemented architecture
1. Join Art of the Mix playlists, Million Song Dataset metadata and Last.fm tags by validated identifiers. Use chronological training histories.
2. Retrieve candidates with OpenSearch BM25 and learned vectors, plus directed graph evidence. Verify the private Neptune graph separately. Combine ranks with reciprocal rank fusion.
3. Compare the neural scorer, Cornac factors, normalized blends and a fitted logistic model on the same pools. The separate eight-channel challenger changes the candidate union.
4. Rerank with artist MMR and measure exposure. Historical popularity is a proxy. Logged assignment probabilities are unavailable.
5. Serve a private Streamlit demonstration with explanations and a cold-input fallback. Joint hosting still needs a designated classroom host.

## Get started
The public aggregate check runs with Python 3.12 from the repository root. It reconstructs the dashboard and CSV in memory and refuses to overwrite changed evidence.

```bash
python3.12 -m deployment.sprint.defense
```

For model inference, use the [private demo guide](docs/sprint_demo.md) and [tested requirements](requirements-sprint.txt). The public repository excludes weights, histories, evaluation cases, personal data and service configuration. With the verified local assets, `scripts/sprint_demo.sh quality` starts the CPU demo on loopback. The [blinded study](docs/listener_study.md) is a separate, consent-gated application mode.

## Repository layout
| Directory | Responsibility |
|---|---|
| data_pipeline/ | Dataset acquisition, cleaning, ID joins, train/test split |
| retrieval/ | Frozen local candidate generation, features and reference policy |
| deployment/day11/ | Data audit, OpenSearch ingestion and private graph tools |
| deployment/sprint/ | Service integration, profiling, matched ranking and dashboard |
| deployment/quality/ | Isolated challengers, archive diagnostics and CPU portability |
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

The offline pilot is complete. AWS ingestion, the deployed ranking service, new-endpoint tests and live listener feedback are upcoming milestones.

### Research history

See the [chronological research timeline](docs/research_timeline.md) and [decision journal](docs/research_journal.md) for measured experiments, rejected hypotheses and remaining gates.

### Defense completion

[Master completion plan](docs/master_completion_plan.md) · [Readiness tracker](docs/defense_readiness.md) · [Presentation discoveries](docs/presentation_discoveries.md). Latest verified MLP snapshot and ranking run is T17b; local UI startup observed, full browser generation and cloud deployment pending. Historical pilot figures above are not current full-catalog results.

### P2 local research application
With the existing verified local datasets and T17b private seed86 snapshot, run `.venv/bin/python -m streamlit run app/app.py`. Use the model selector, candidate budget and artist MMR controls. Missing/invalid snapshot explicitly limits the app to classical models. Run `.venv/bin/python -m experiments.app_integration --device mps` for local backend parity and 200 warm requests. No browser or AWS benchmark is implied. The initial Python 3.11 setup above is historical; current runs use Python 3.12 and requirements-experiments.txt plus requirements-neural.txt and Streamlit.

### Automated UI regression

Install `.venv/bin/python -m pip install -r requirements-ui.txt` if needed. Run `.venv/bin/python -m experiments.app_ui_regression` for fixture-only UI tests, or `.venv/bin/python -m experiments.app_ui_regression --real --device mps` for the fixture suite plus actual local dataset/model test. The real case exercises seven configurations and shared ranking parity without a browser or live server. Successful aggregate reports go to `experiments/results/app_ui_regression_*`; failing runs exit nonzero and keep failure details local. This complements (not replaces) `experiments.app_integration` latency benchmarking and a final visual browser check.
