# Sprint 6 · current instructor checklist

## December 18 · Local defense package through EXP-125

[Run the demonstration](live_demo.md) · [Acceptance evidence](acceptance.md) · [Instructor matrix and deck](instructor_matrix.md) · [Technical answers](viva_handbook.md)

Use [Discover and Lab](http://127.0.0.1:8508/) first. Keep the [comparison](http://127.0.0.1:8507/) and [Studio](http://127.0.0.1:8506/) backups. The new [training checks](../experiments/results/v2_123/REPORT.md) did not pass the advancement gates. Verify with the read-only ledger checker. Preserve the frozen release, protected panel and 1,563 reserved sources. GitHub publication covers source, aggregate results and presentation files. Keep the models and private records local. The [December 18 search check](deployment_window_runbook.md#december-18--narrow-classroom-check) is complete. Do not repeat it. Joint cloud hosting remains unapproved. Earlier instructions about deferring slides or using Studio first are historical.

## Previous checkpoint · December 17

Rayyan Pasha · solo · December 17, 2026 · defense December 18

**[Studio editor](studio.md) · [Days 1–14 course audit](final_stage_audit.md) · [What the new models changed](../experiments/results/quality_v1/final_checks.md) · [Serving measurements](../experiments/results/studio_v1/REPORT.md) · [Business decision](studio_value.md)**

**Decision.** Demonstrate Studio locally. Use warm-v1 for the frozen evaluation and identify the classroom comparison separately. Both classroom data stores passed scoped verification. The measured remote route used live OpenSearch and a local graph snapshot. It missed the latency objectives. Neptune ran separately in the authorized Workbench. The December 17 walkthrough took place. Joint hosting, the December 18 defense and instructor acceptance remain open. The source release includes Studio, the [optional challenger](../experiments/results/quality_v1/REPORT.md) and the Day 14 client. Inference requires private assets.

[Interactive defense dashboard](../experiments/results/quality_v1/defense.html) · [67 comparison rows](../experiments/results/quality_v1/tournament.csv) · [Artist and channel analysis](../experiments/results/quality_v1/artist_audit.json) · [Listener protocol](listener_study.md)

[Complete scorecard](../experiments/results/sprint6_v1/REPORT.md) · [Machine-readable evidence](../experiments/results/sprint6_v1/evidence.json) · [Walkthrough](sprint_demo.md) · [Speaking notes](sprint_defense.md) · [Retrospective](sprint_retro.md)

[Technical report](technical_report.md) · [Printable defense brief](../output/pdf/Playlist-Bridge-Defense-Brief.pdf) · [Display-level findings](../experiments/results/quality_v1/visible.html) · [Read-only preflight](../deployment/sprint/defense_check.py)

## Rubric interpretation

The [instructor folder](https://drive.google.com/drive/folders/1gNmIgIcrsVARfreaZYsEH0LeKAGLW5o2) contains a 40-mark **sample AEC exam**, a separate 15+8 presentation template and day-specific requirements. Day 10 page 2 identifies four 8% defense dimensions. Day 9 separately mentions an 8% evaluation and trade-off assignment. These materials do not establish a separate definitive 40-point capstone scoring key. No points have been assigned here. The following traces evidence against the available criteria.

| Grading dimension | What to show | Weakness to volunteer |
|---|---|---|
| Multimodal integration | Same index for lexical and learned vectors, scoped graph joins, curator and tag evidence, Cornac controls and rank features | Private graph exercised separately. No joint in-VPC app deployment |
| Algorithmic rigor and bias | Fixed chronological training, exact scorer audit, common pools, calibration, paired intervals, MMR and exposure analysis | Propensity proxy only, no randomized exposure or demographic data |
| Architecture and trade-offs | Live and local profiles, scoped capacity gate, startup and warm times, bounded failure and fallback paths | Live route above both latency budgets. No multi-user deployment profile |
| UI and explainability | Studio contributions, transition counts, manual edits, popularity, browser saves and optional timing logs. The earlier app also supports private impressions and reactions | No listener evaluation or causal explanation. Workbench path proof separate from UI |
| Evaluation and defense | Pre-existing frozen test evidence, development ladder, limitations, speaker timings and technical backup | Live oral performance and final marking remain instructor decisions |

## Days 1–14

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
| 11 · solo repository | Locally verified | [Schema](../SCHEMA.md), [.gitignore](../.gitignore), [.env.example](../.env.example), [requirements](../requirements-sprint.txt), [retro](day11_retro.md), [entry point](../verify_day11.py). Original P9a 200/200 orders matched | Fresh Mac environment verified in EXP-108. A separate Linux machine remains pending |
| 11 · zero leakage | Locally verified | [Audit](../deployment/day11/audit.py). Five raw and three derived hashes, 101,343 playlists, 70,940/15,201/15,202. Both strict inequalities, zero null retained IDs. 913,402 cold IDs excluded. Every original edge checked | No claim that retrospective external metadata is time-causal |
| 11 · search ingestion | Cloud verified, latency missed | Four synthetic, 21,409 sample and 85,051 warm documents. BM25 A–D and filtered vector results. 0/55 warm-index smoke requests below 20 ms client time | Loopback OpenSearch unavailable. Expanded ingestion requires separate capacity and approval |
| 11 · Neptune ingestion | Cloud verified | Independent approved scopes. One warm job, no parsing, datatype or insertion errors. All labels match original snapshot. [Reader](../deployment/day11/workbench.py) handles typed GraphSON | Classroom availability expires. Preserve receipts and coordinate retention with instructor |
| 12 · tournament | Locally and cloud verified | [Collection](../deployment/sprint/collect.py), [probe](../deployment/sprint/graph_probe.py). 4,500 completed live search keys. ANN 112 hits, three-way fusion 107, frozen 158 at K100. Direct graph p95 44.43 ms per request | Cross-service join by parity. No synchronized combined time inference |
| 13 · ranking | Locally executed and verified | [Comparison](../experiments/results/sprint6_v1/ranking.csv). Identical 90,000 pool positions. Raw 31, blend 41, logistic 40 top-ten hits. Logistic P@10 improvement .001, 95% interval [.000111, .002] | Both NDCG lift intervals include zero. All 14 original policies had zero exact pairs at five. EXP-116 below is separate |
| 13 · cold switching and availability | Locally verified | [Router](../deployment/sprint/serve.py). 200/200 complete metadata-input slates. 50 low-support endpoint requests switched, three unknown inputs fell back | The main app returns warm neighbors. EXP-110 separately demonstrates an unseen intermediate song |
| 14 · live interface and explanations | Implemented and locally verified | [CPU service](../deployment/day14/api.py) and [client](../app/day14.py) returned five explained bridges in each mode. Strict schema, visible failures and timeout fallback [tested](../tests/test_day14.py) | Preset songs and new-listener tags use the warm catalog. No participant choices collected |
| 14 · browser P95 | Locally executed and verified | [EXP-113](../experiments/results/day14_v1/REPORT.md) measured 61.3 ms known and 48.8 ms cold over 30 follow-ups each. Both cleared 300 ms locally | Same presets and one Mac. These results belong to the Day 14 client. Later publication and joint hosting are pending |
| 14 · rehearsal | Locally verified, classroom services separately cloud verified | 289 tests and 19 offline checks passed. [Morning reads](deployment_window_runbook.md#december-17-morning-check) showed 85,051 indexed songs and the seven-link graph. Both graph totals and all labels matched | Confirm an active session before calling the example live |
| Stage 3 · diversity, exposure, caps | Locally verified | Full ranking CSV includes coverage, Gini, tail share, ILD and time. Cap used 900 backfills out of 2,250 display positions | Relaxation disclosed. Exposure concentration unresolved |
| SLA and deployment | Locally executed, blocked for joint deployment | [Profiles](../deployment/sprint/latency.py). Two 201-request profiles, zero errors. Local p95 37.07 ms, live search with local graph 531.06 ms | Neither a deployed p95 nor an availability guarantee. Private host, licenses, access controls and cost coverage required |
| New retrieval quality | Implemented, locally executed and verified | [EXP-84](../experiments/results/quality_v1/evidence.json) found 317 vs 220 of 2,000 at K100. [EXP-85](../experiments/results/quality_v1/exposure.json) found 321 vs 252 on the next 2,000. Both NDCG gain intervals above zero | Same validation period. No independent confirmation or cloud timing for this option |
| Optional discovery | Locally verified | Fifth-pair rule lifted slates showing a tail track from 225 to 621 of 1,000. First four preserved. Loopback agent and real app test passed | Small ILD drop, 379 unavailable, no listener judgments |
| Loss attribution and joint ranking | Locally executed and verified | [Stage audit](../experiments/results/quality_v1/stage_losses.json) tracked 707 eligible, 132 retrieved, 72 constructed, 13 shortlisted and two displayed answers. [Full joint score](../experiments/results/quality_v1/coupling.json) reproduced 1,322 training controls, lost one net shortlist hit | EXP-89, 93, 94, 96 and 98 failed their gates. No model promotion |
| Cross-artist discovery | Locally verified | [Paired ledger audit](../experiments/results/quality_v1/artist_audit.json) and [reconciliation tests](../tests/test_artist_audit.py). On 588 queries recall rose from 9.01% to 12.59%. Joint gains eight, losses one | No exact hits in this group. No visible hits among 569 less popular different-artist targets. Exploratory only |
| Listening pilot | Implemented and locally verified for rehearsal · collection pending | [Study](../deployment/study/ui.py), [allocation](../experiments/results/quality_v1/study_design.json) and [tests](../tests/test_bridge_study.py). Twenty packs of ten comparisons. Runtime preview stored no responses | Zero participants, no authorized clips. Owner and institutional approval, consent and retention terms required |
| CPU without training archive | Locally verified | [Reference](../experiments/results/sprint6_v1/cpu_serving.json) returned 201 valid slates. [Challenger](../experiments/results/quality_v1/cpu_portability.json) matched 129/129 requests. Five explained paths with and without discovery | Mac only. No Linux or remote challenger claim. Derived membership remains private |
| Runtime improvements | Locally verified · cloud search measured | [Compact CPU](../experiments/results/sprint6_v1/compact_cpu.json) p95 32.99 → 16.82 ms over 128 matched requests. [Remote comparison](../experiments/results/sprint6_v1/transport.json) showed 27.90 ms p95 on six forced cache hits | Cache misses remain slow. Batch ordering changed 110/256 lists. Joint profile blocked on [host and authority](deployment_window_runbook.md#joint-profile-approval-boundary) |
| Evidence portability | Implemented and locally verified | [Generator](../deployment/sprint/defense.py) and [tests](../tests/test_defense_evidence.py) reproduced HTML and CSV byte for byte. Only the frozen row is shown for the protected period | Public checkout supports aggregate verification. Private model assets needed to serve |
| Git and oral deliverables | Source published, oral delivery pending | [15+8 narrative](sprint_defense.md). No generated slides | Historical 14:00 submission, peer review or solo exception, oral checks and grading cannot be claimed |

### Additional acceptance checks through EXP-112

| Requirement | State | Evidence | Remaining limitation |
|---|---|---|---|
| New opening or destination | Implemented, locally executed and verified | [EXP-102](../experiments/results/quality_v1/cold_endpoint.json) and [tests](../tests/test_cold_bridge.py). Five alternatives on 252/252 internal cases. Three to eleven top-ten hits | Lost the only joint hit. No assertion of benefit for typed input |
| Repeated authors and different artists | Locally verified | [Curator check](../experiments/results/quality_v1/curator_sensitivity.json) reconciled 2,000 queries. Recall +4.15 points [3.17, 5.24]. Zero exact of 1,171 different-artist cases | Name aliases and same-period exposure. Independent data pending |
| Candidate expansion ablations | Locally executed, locally verified, rejected | [Conditional](../experiments/results/quality_v1/conditional.json) lost six different-artist hits. [Text context](../experiments/results/quality_v1/unresolved.json) gained nine with uncertainty including zero and lower NDCG | Failed selection criteria. No promotion |
| Actual displayed alternatives | Locally verified | [EXP-106](../experiments/results/quality_v1/visibility.json), [tests](../tests/test_visibility.py). Visible success 26 to 36 per 1,000. The 95% interval includes zero | No actual viewing behavior. Three boosted displays contained both songs in either order |
| Cache, disclosure and reset | Implemented, locally verified, speed targets missed | [App](../app/app.py), [tests](../tests/test_streamlit_app.py), [CPU timing](../experiments/results/sprint6_v1/resource_cache.json). One-click popularity, tab reset, 20/20 exact outputs and 7.81× median speedup | 132.15 ms cached rerun p95 missed 25 ms. No claim of regulatory compliance, six-month retention, experiment propensities or public deployment |
| Parallel retrieval | Cloud measured, local analysis verified | [EXP-91](../experiments/results/sprint6_v1/transport.json) reused serial vs parallel medians 662.94 vs 473.37 ms. [EXP-104](../experiments/results/sprint6_v1/scheduling.json) ideal server overlap p95 264.65 ms | Six paired requests in measured comparison. Ideal overlap is arithmetic only |
| Clean CPU installation and evidence | Locally executed and verified | [EXP-108](../experiments/results/sprint6_v1/clean_host.json), [install tests](../tests/test_install_check.py) and [archive tests](../tests/test_defense_check.py). 17 identical cases, 55 wheels, 14 private files. Reconciled 26 retrieval and 14 ranking rows | Same Apple Silicon Mac. Matching outputs establish reproducibility for these cases. Linux, concurrent load and joint service timing unverified |
| Cross-artist recording selection | Locally executed and verified | [EXP-109](../experiments/results/quality_v1/artist_ceiling.json) and [tests](../tests/test_artist_ceiling.py). One of 583 challenger displays kept the two correct artists together in order | Oracle ceiling conditional on preserving artist rows. No new accuracy credit |
| Day 12 new items and Day 13 discovery slot | Implemented, locally executed and verified | [EXP-110](../experiments/results/quality_v1/cold_discovery.json) and [UI checks](../tests/test_discovery_ui.py). 832/1,000 received a metadata-only song. Preserved the first four rows and both exact pairs. Diversity .7054 to .7718 | Zero cold hits. Acoustic criterion missed. Missing support or no repeat on 168 slates. Separate local CPU example, no expanded cloud load or listening evidence |
| Classroom display and provenance | Locally executed and verified | [EXP-111](../experiments/results/sprint6_v1/classroom_display.json) matched 90,000 candidate entries and checked 18,000 displayed explanations. Visible success 17 to 18 of 450, 95% interval −1.60 to +2.00 points | Saved classroom lists and scoped snapshot. No fresh joint request or listener opinion |
| Cross-artist fusion losses | Locally verified | [EXP-112](../experiments/results/sprint6_v1/displacement.json) attributed 38 displaced ANN hits. Text versus graph addition changed strict subgroup recall by −2.91 points | Exploratory diagnosis requiring labels. Keep selection closed |
| Professor walkthrough | Implemented, locally rehearsed | [Five-minute script](professor_walkthrough.md), [clickable presenter notes](../output/pdf/Playlist-Bridge-Walkthrough.pdf), [comparison](../experiments/results/sprint6_v1/walkthrough.html). Tested the local example and saved screens | Walkthrough completed according to the presenter. Current AWS availability and formal feedback unverified |
| Report and walkthrough | Implemented and locally rehearsed | [Technical report](technical_report.md), [15+8 notes](sprint_defense.md), [brief](../output/pdf/Playlist-Bridge-Defense-Brief.pdf) and [rehearsal verifier](../deployment/sprint/defense_check.py) | Final oral defense, feedback and acceptance pending. Slides deferred. Source and reviewed aggregates only |

### Studio and the final model comparisons

| Requirement | Verified outcome | Limit or decision |
|---|---|---|
| Day 5 · richer representations | [EXP-114–115](../experiments/results/quality_v1/music.json) joined 35,102/74,520 earlier songs. Lyrics plus playlist walks raised internal hits from 437 to 455/2,644 and lost eight hits at ten. | No lyric text or models in the public package. Neither signal advanced. |
| Day 13 · alternative objectives | [EXP-116](../experiments/results/quality_v1/transfer.json) tied 41 classroom hits at ten. [EXP-117](../experiments/results/quality_v1/listwise.json) improved internal retrieval by seven positions against its own control. | Both missed the ranking criterion. Preserve the original blend and Deep search. |
| Day 13 p. 5 · matching features | [Balanced parity test](../tests/test_studio.py) matched all policy scores and five contributions per entry across four unlabeled requests, two gaps and 100 candidates. Includes sparse tagless endpoints. | CPU on one machine. Retrieval quality and hosted parity need separate tests. |
| Explanation and control | [EXP-118–119](../experiments/results/quality_v1/final_checks.md) support a shared-playlist count and an opt-in ten-song variety rule. Visible successes increased from 40 to 55/1,000. | Shared endpoints were more popular. Variety lost both original exact matches and gained one. |
| Day 14 · product and speed | [Studio](studio.md) has search, edit, save, export, reasons, privacy and retry controls. [EXP-120–121](../experiments/results/studio_v1/REPORT.md) observed no fallback across 300 builds and 30 additional uncached requests. The latter gave 66.0 ms browser p95. | The earlier retrieval path missed 20 ms at 28.900 ms p95. Day 14 browser goal met locally. No service commitment. |
| [EXP-122 · current Balanced](../experiments/results/studio_v1/selection.md) | Exact answers, ranks and contributions on 200/200 paired CPU requests. Retrieval p95 **17.47 → 3.58 ms**. Separately, 20/20 fresh builds, in-app retrieval p95 **6.32 ms** and browser p95 **49.3 ms**. | Meets the local 20 ms and 300 ms comparisons. Neither a quality gain nor a joint AWS measurement. |
| Business outcome | [Save metric and break-even calculation](studio_value.md) tie an editor decision to cost, benefit and rollout checks. | Assumed economics, no participants or measured adoption. |

## Current local verification

December 17 release. The full real-UI suite passed **347 tests in 88.99 seconds**. The six Studio checks, 19 rehearsal checks, EXP-122 receipt verification and archived classroom counts passed. Source and aggregate evidence reached GitHub at 3744ddf and the [public editor](web_edition.md) followed at f1e816c. All six HTTPS assets were byte-identical to the reviewed web subtree. Public web checks covered 15,336 combinations and four browser widths. No fresh AWS measurement is included in this evening check.

### Earlier local verification through EXP-121

December 17 evening at fd521d9. All **330 tests passed in 88.74 seconds** with the real UI enabled. The [six Studio checks](../deployment/studio/check.py) and [19 earlier checks](../deployment/sprint/defense_check.py) passed. All 15 frozen source hashes and the protected run identifiers matched. The private audit reconciled the nine variants and both primary paired intervals on 1,322 internal cases without fitting or scoring a model. The [browser regression](../scripts/studio_browser.cjs) covered six widths from 320 to 1,360 pixels, stale results, failures, local storage, editing, text downloads and privacy controls. The separate Day 14 API served both examples, returned an empty result for an unknown song, rejected duplicate inputs and served the original example again. The optional live review remained off.

The [rehearsal instructions](studio.md#verification) preserve private and reserved data. Package consistency, the aggregate dashboard check and lint and format checks for the 19 Python files added in this engineering push passed. Earlier repository-wide diagnostics are recorded below. The remote head remained d686916. No cloud requests, further publication or participant collection.

### Earlier rehearsal through EXP-112

December 17 at 6418a80. The complete suite with real UI enabled passed **282 tests in 76.98 seconds**. All **19 read-only checks** passed including ports 8501 and 8502. The optional 8503 process passed separately. A temporary Streamlit test instance exercised all six walkthrough sections and three direct section links. The private helper refused to start outside classroom hours. GitHub links target files present at d686916. No service starts or requests in AWS, uploads, new credentials, listener collection or publication. The course review remains distinct from the timed defense.

### Previous rehearsal

December 17, code at 3a56a96. `PLAYLIST_BRIDGE_UI_REAL=1 .venv/bin/python -m pytest -q` passed **258 tests in 80.97 seconds** with no skips. The **17 read-only rehearsal checks** passed, including archived classroom tables, the installation receipt, both new development analyses, the figures and health on ports 8501 and 8502. The optional 8503 endpoint passed a separate health check. The temporary local Streamlit runtime completed seven interactions across original, discovery, missing artist, unmatched search, duplicate and custom endpoints. AppTest also rejected a corrupt identity lookup without exposing its private error or replacing the original.

Across the 15 Python files changed since 9da68c9, Ruff and ty passed. The broader 95-file review since d686916 retained the same three style findings and 29 type diagnostics described below. No hosted latency result or new model promotion. See the [optional cold demonstration](sprint_demo.md#optional-cold-song-demonstration) and [interactive results](../experiments/results/quality_v1/discovery.html).

### Earlier verification through EXP-108

December 17, ac003d5. The full suite with real UI enabled passed **240 tests in 41.22 seconds**. All **15 read-only checks** passed including each loopback health endpoint, the installation receipt and the classroom archive. The public dashboard check, dependency check, transitive freeze comparison and protected-result comparison passed. No new cloud call or protected inference. Across 86 changed Python paths since d686916 the broader review still reports the same 29 type diagnostics and three Ruff findings detailed below. The new installer, probe, reducer, rehearsal and tests passed targeted checks.

### Earlier verification through EXP-107

December 16, 23:54 IST, commit 69d2981. The full suite with real UI enabled passed **233 tests in 42.41 seconds**, with no skips. All **13 read-only rehearsal checks** passed, including the responses from ports 8501 and 8502. The last test deliberately truncated a temporary copy of the brief and verified that the [checker](../deployment/sprint/defense_check.py) rejected it without replacing it. The preceding run before this additional guard passed 232 tests in 40.96 seconds.

| Check | Result and boundary |
|---|---|
| [Demo rehearsal](sprint_demo.md#read-only-rehearsal) | 20 interactions with a temporary loopback CPU instance. Five warm generations, one ordered cold generation and two resets. Each generation showed five valid alternatives. The regular servers responded to health checks. This does not time browser rendering |
| Freeze and dependencies | No package conflicts. Transitive sources matched 43d3206, with no untracked additions. Protected and freeze evidence matched d686916. Verification used the saved results |
| Evidence and print | Reproduced the public tournament and dashboard with Python 3.12 and site packages disabled. Both PDF pages were rendered and reviewed. The generator reproduced all 7,061 bytes. SHA-256 `96c655c157fe7e10e82b2887daac7d98d860df144babcac8147c03d063c88449` |
| Scope | Study assignments verified. Only the private study deck was present. No response database, participants, cloud activity or joint deployment measurement in this rehearsal |

Ruff and ty passed on the rehearsal verifier, its tests and the handout generator. Across **82 Python files** changed since d686916, ty reported 29 diagnostics in eight modules. These cover mixed dictionary values, NumPy shapes and narrowing after guards in the search adapter and optional ranker. Ruff reported three style findings in two modules. Keep the sources tied to saved experiments intact. Record these as open maintenance issues even with all runtime tests passing.

### Earlier verification through EXP-100

December 16 evening. `PLAYLIST_BRIDGE_UI_REAL=1 .venv/bin/python -m pytest -q` passed **187 tests in 31.34 s** with no skips. Package compatibility, type checks on the application, study and new reporting code, the transitive Git comparison against 43d3206, and the check for new untracked frozen files passed. Protected and freeze evidence matched d686916. The [study preflight](../deployment/study/design.py) matched every allocation. The real Streamlit preview exercised consent, skip and exit on a temporary loopback process. Only isolated fixtures exercised submission and export. No new model scoring or AWS run contributed to the archive audit.

Ruff passed on the new dashboard, study and artist audit sources and tests. The broader scan retains three style suggestions in source files bound to existing experiments. Two are in cohorts.py (C401, C408) and one in directional.py (C408). Preserve those hashes. The strong checks concern model and data integrity. They provide no independent listening or concurrent-host evidence.

### Resource measurements

| Resource | Measurement | Scope |
|---|---:|---|
| Warm OpenSearch index | 576,095,037 bytes | Primary store only. 88.54 s to ingest, 960.54 documents/s. Replicas and native graph memory excluded |
| Ingestion client | 1,331,806,208 bytes | Peak Mac process RSS |
| Cascade replay | 1,683,800,064 bytes | Peak Mac process RSS for the shared ranking run |
| Cornac BPR | 10,886,528 bytes | Item factors only, fit 1.05 s |
| MLP and masked Transformer | 164,352 and 298,752 parameters | [Historical comparison](../experiments/results/masked_bridge_full_q450_e10_s86_mps_b512/diagnostics.json). Parameter counts exclude feature stores |
| CPU runtime data | 183,705,971 bytes, or 189,416,352 with the challenger | Overlapping asset totals. Interpreter, code, receipts and packages excluded |

The [aggregate service record](../experiments/results/sprint6_v1/evidence.json) supports the store and process measurements. No per-model peak memory estimate can be inferred by dividing shared RSS. No dollar estimate or classroom invoice was observed.

### Earlier verification after EXP-85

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
