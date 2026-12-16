# Sprint 6 · current instructor checklist

Rayyan Pasha · solo · December 16, 2026 · defense December 18

**Decision.** Demonstrate the frozen reference and the three-stage research prototype. Both classroom data stores passed scoped verification. The measured search route misses the latency objectives. The Mac demonstration calls live OpenSearch and uses a local graph snapshot. Neptune ran separately in the authorized Workbench. A jointly hosted service, presentation delivery and instructor acceptance remain open. The reviewed baseline reached GitHub at d686916. The [optional challenger](../experiments/results/quality_v1/REPORT.md) and its documentation remain local.

[Complete scorecard](../experiments/results/sprint6_v1/REPORT.md) · [Machine-readable evidence](../experiments/results/sprint6_v1/evidence.json) · [Walkthrough](sprint_demo.md) · [Speaking notes](sprint_defense.md) · [Retrospective](sprint_retro.md)

## Rubric interpretation

The [instructor folder](https://drive.google.com/drive/folders/1gNmIgIcrsVARfreaZYsEH0LeKAGLW5o2) contains a 40-mark **sample AEC exam**, a separate 15+8 presentation template and day-specific requirements. Day 10 page 2 identifies four 8% defense dimensions. Day 9 separately mentions an 8% evaluation and trade-off assignment. These materials do not establish a separate definitive 40-point capstone scoring key. No points have been assigned here. The following traces evidence against the available criteria.

| Grading dimension | What to show | Weakness to volunteer |
|---|---|---|
| Multimodal integration | Same index for lexical and learned vectors, scoped graph joins, curator and tag evidence, Cornac controls and rank features | Private graph exercised separately. No joint in-VPC app deployment |
| Algorithmic rigor and bias | Fixed chronological training, exact scorer audit, common pools, calibration, paired intervals, MMR and exposure analysis | Propensity proxy only, no randomized exposure or demographic data |
| Architecture and trade-offs | Live and local profiles, scoped capacity gate, startup and warm times, bounded failure and fallback paths | Live route above both latency budgets. No multi-user deployment profile |
| UI and explainability | Running app, ranking contributions, actual transition counts, anonymous switch, private impression IDs and optional reactions | No listener evaluation or causal explanation. Workbench path proof separate from UI |
| Evaluation and defense | Pre-existing frozen test evidence, development ladder, limitations, speaker timings and technical backup | Live oral performance and final marking remain instructor decisions |

## Days 1–13

Implemented means source exists. Locally executed records an observed outcome. Locally verified denotes an assertion checked on the Mac. Cloud verified requires measured classroom responses. Pending and blocked indicate outstanding work and its dependency. Status is per check, not a production readiness score.

| Day and requirement | Status | Existing evidence, new implementation and result | Gap or dependency |
|---|---|---|---|
| 1 · task, EDA, ranking metrics | Locally verified | [Registry](../experiments/registry.csv), [data audit](day11_data_report.md). Two hidden positions with 64 unknown development targets preserved | No ratings. Historical order is partial relevance |
| 2 · content and metadata | Locally verified | [Baseline controls](../models/sprint_baselines.py). 84,758 strict metadata matches and 67,606 positive tag rows. Metadata TF-IDF 64/900 at 100 | Static tags are retrospective |
| 3 · vector search | Cloud verified | [Mapping and client](../deployment/day11/search.py). 85,051 learned 128D items, 99.90% K100 ANN overlap, 10/10 warm sample | Lower latency unverified on a private app host |
| 4 · neighborhood CF | Locally and cloud verified | [Historical evaluation](../experiments/results/masked_bridge_full_q450_e10_s86_mps_b512/REPORT.md). Curator AA recall .12111. Six bounded AA fixtures matched in Neptune | Fixture parity does not prove all graph CF scores |
| 5 · bias, MMR and architecture | Locally executed and verified | [Policy](../reranking/sprint.py). Blend ILD .464 to .640 after MMR. Gini .9872 both times. Frequency floor .0005 checked | No real impression propensities. No causal IPS or bandit reward claim |
| 6 · latent factors | Locally verified | [Model card](model_card_warm_v1.md). 64D playlist and 64D tag factors. Cornac SVD 10/900 with curator-count control | Model-specific negative result |
| 7 · hybrid scoring | Locally verified | [Scoring](../deployment/sprint/scorecard.py), [logistic model](../models/sprint_calibration.py). RRF 60, normalized blend, switch and prefix-fit stack | Reused validation, lexical and ANN proxy shift |
| 8 · graph CF and paths | Cloud verified | [Workbench](../notebooks/Day11_Neptune_Workbench.ipynb). Nine CSVs, 175,722 scoped vertices, 2,868,316 edges, three path types, 900/900 direct digests matched | Workbench route only. Query-specific high-degree caps can reject expansion |
| 9 · temporal and neural comparison | Locally verified | Neural study above and [protected card](model_card_warm_v1.md). Fused Transformer .17222 versus MLP .17556 recall at 100 | No new protected comparison. No future tuning without new protocol |
| 10 · application, caching, explanation and telemetry | Implemented, locally verified and cloud search exercised | [App](../app/app.py), [UI](../deployment/sprint/ui.py), [telemetry](../deployment/sprint/telemetry.py). Real AppTest, live Streamlit exercise and secure local JSONL | No public endpoint, no logged user study. Deployment blocked on authorized host and transfer |
| 11 · solo repository | Locally verified | [Schema](../SCHEMA.md), [.gitignore](../.gitignore), [.env.example](../.env.example), [requirements](../requirements-sprint.txt), [retro](day11_retro.md), [entry point](../verify_day11.py). Original P9a 200/200 orders matched | Clean-machine installation pending |
| 11 · zero leakage | Locally verified | [Audit](../deployment/day11/audit.py). Five raw and three derived hashes, 101,343 playlists, 70,940/15,201/15,202. Both strict inequalities, zero null retained IDs. 913,402 cold IDs excluded. Every original edge checked | No claim that retrospective external metadata is time-causal |
| 11 · search ingestion | Cloud verified, latency missed | Four synthetic, 21,409 sample and 85,051 warm documents. BM25 A–D and filtered vector results. 0/55 warm-index smoke requests below 20 ms client time | Loopback OpenSearch unavailable. Expanded ingestion requires separate capacity and approval |
| 11 · Neptune ingestion | Cloud verified | Independent approved scopes. One warm job, no parsing, datatype or insertion errors. All labels match original snapshot. [Reader](../deployment/day11/workbench.py) handles typed GraphSON | Classroom availability expires. Preserve receipts and coordinate retention with instructor |
| 12 · tournament | Locally and cloud verified | [Collection](../deployment/sprint/collect.py), [probe](../deployment/sprint/graph_probe.py). 4,500 completed live search keys. ANN 112 hits, three-way fusion 107, frozen 158 at K100. Direct graph p95 44.43 ms per request | Cross-service join by parity. No synchronized combined time inference |
| 13 · ranking | Locally executed and verified | [Comparison](../experiments/results/sprint6_v1/ranking.csv). Identical 90,000 pool positions. Raw 31, blend 41, logistic 40 top-ten hits. Logistic P@10 improvement .001, 95% interval [.000111, .002] | Both NDCG lift intervals include zero. All exact top-five pair results zero |
| 13 · cold switching and availability | Locally verified | [Router](../deployment/sprint/serve.py). 200/200 complete metadata-input slates. 50 low-support endpoint requests switched, three unknown inputs fell back | Tests routing only. Cold recommendations are warm neighbors |
| Stage 3 · diversity, exposure, caps | Locally verified | Full ranking CSV includes coverage, Gini, tail share, ILD and time. Cap used 900 backfills out of 2,250 display positions | Relaxation disclosed. Exposure concentration unresolved |
| SLA and deployment | Locally executed, blocked for joint deployment | [Profiles](../deployment/sprint/latency.py). Two 201-request profiles, zero errors. Local p95 37.07 ms, live search with local graph 531.06 ms | Neither a deployed p95 nor an availability guarantee. Private host, licenses, access controls and cost coverage required |
| New retrieval quality | Implemented, locally executed and verified | [EXP-84](../experiments/results/quality_v1/evidence.json) found 317 vs 220 of 2,000 at K100. [EXP-85](../experiments/results/quality_v1/exposure.json) found 321 vs 252 on the next 2,000. Both NDCG gain intervals above zero | Same validation period. No independent confirmation or cloud timing for this option |
| Optional discovery | Locally verified | Fifth-pair rule lifted slates showing a tail track from 225 to 621 of 1,000. First four preserved. Loopback agent and real app test passed | Small ILD drop, 379 unavailable, no listener judgments |
| Git and oral deliverables | Earlier publication verified, later work and oral delivery pending | [15+8 narrative](sprint_defense.md). No generated slides | Confirm scope before publishing further commits. Historical 14:00 submission, peer review or solo exception, oral checks and grading cannot be claimed |

## Current local verification

The additional [quality tests](../tests/test_quality.py) brought the full suite to **141 passed in 25.41 s** with the real UI enabled. The ledger reduction reproduced the numeric CSV and JSON byte for byte. Type checks passed on the changed UI and demo. Two Ruff style suggestions (C401 and C408) remain in the exact hash-bound cohort source from 4c13fcc. The transitive freeze guard and package compatibility check passed. The private host remains unidentified after the restricted student role denied instance discovery. No model was transferred.

## Earlier local verification

`PLAYLIST_BRIDGE_UI_REAL=1 .venv/bin/python -m pytest -q` passed **133 tests** in 23.33 seconds with no skips, including [the sprint regressions](../tests/test_sprint.py) and [the public proof reconciliation](../tests/test_sprint_evidence.py). Ruff, Streamlit type checks, pip check, notebook schema validation and the transitive freeze guard passed. The temporary loopback agent driver initially interfered with test collection and was renamed outside pytest discovery. No project test was excluded. The UI passed ten runtime checks on a loopback server with live read-only search. The [public comparison](../experiments/results/sprint6_v1/comparison.html) shows only development aggregates.

## Review and next decisions

The release guard compares the complete protected source set to the original baseline, verifies the pinned freeze manifest, then reloads pinned artifacts. The experiments used development data and training-prefix supervision only. Review found a typed-response mismatch, an interrupted ledger, a list score coercion bug and a Streamlit module-name collision. Corrective checks cover duplicate or corrupt ledger rows, malformed GraphSON, graph comparison drift, missing signals, model ordering, cold routing, incomplete graph evidence, fallback on serving failure and consented local telemetry. Test logs use temporary directories. The live collector predates the stronger binding of resumed checkpoints. The runner's post-run logging and guard changes did not trigger repeat experiments.

1. **Day 11** has live ingestion evidence and a missed latency target. Submission and oral validation remain external.
2. **OpenSearch** is verified on the warm index. The active capacity decision excludes expansion.
3. **Neptune** is verified through the private Workbench. Do not reload it.
4. **Retrieval** has aligned candidates, separate service timings and poor direct-edge fill. Keep warm-v1 as the reference. Use the optional challenger to demonstrate the development gains.
5. **Scientific rigor** includes documented failure modes and uncertainty. New evaluation data is needed for confirmatory claims.
6. **Deployment** has a working private demonstration. A jointly hosted release is blocked.
7. **Technical defense** has a timed narrative and evidence. Live delivery and instructor acceptance are pending.

No new spending or infrastructure is recommended for this defense. Keep the instructor-owned lab within its approved schedule. The owner confirmed classroom coverage. No billing inspection establishes a zero-cost invoice. Do not transfer private models, publish records, alter access, start other services or delete classroom resources.

### December 16 · Additional quality checks

[EXP-86 through EXP-88](../experiments/results/quality_v1/REPORT.md) are locally verified. The internal artist and title experiment failed its primary criterion. No new validation or protected evaluation was used. Full suite with the real app enabled passed 152 tests in 25.44 s. Independent ledger checks reconciled 1,322 queries across three routes. Both loopback health checks responded. These checks give no new evidence of AWS availability or joint hosting.
