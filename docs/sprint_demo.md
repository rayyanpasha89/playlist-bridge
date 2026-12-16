# Defense demonstration and operating guide

Use the existing Python 3.12 environment from the checkout root. The tested Streamlit version is in [requirements-sprint.txt](../requirements-sprint.txt). Full local mode reads the private training archive. The CPU modes below work without it. A public clone contains aggregate evidence only. Keep both the demo and reference HTTP service on loopback.

## Tabs for the defense

1. **Recommendations** at [8501](http://127.0.0.1:8501). Preload a reference request. Keep the same endpoints for the challenger. Local modes make no AWS calls.
2. **Course walkthrough** at [8502](http://127.0.0.1:8502). Use its saved evidence mode for chronology, BM25, vector indexing and graph proof. See the [walkthrough](interim_walkthrough.md) and [PDF backup](../output/pdf/Playlist-Bridge-Interim-Review.pdf).
3. **Results** in the [offline dashboard](../experiments/results/quality_v1/defense.html). Use Recall, Pair losses and Artist gap. Expand the comparison table. Select Original · Retrieval then Original · Same pools before switching to the wider-union results. Show the separate [artist analysis](../experiments/results/quality_v1/REPORT.md#exp-100--does-the-improvement-extend-beyond-familiar-artists).
4. **Source** in the [GitHub repository](https://github.com/rayyanpasha89/playlist-bridge) and the local editor. Identify the reviewed remote baseline and later local changes. Keep terminals with environment values, account pages, assignment IDs and personal records off the projector.
5. **Optional classroom evidence** only in the authorized window. Use the already loaded warm scope, exclusively in the approved private Workbench for Neptune. If unavailable, show the [completed service report](../experiments/results/sprint6_v1/REPORT.md). Identify all saved evidence as such. Never use Run All.

Check the two health URLs ending in `/_stcore/health` before launching. A response of `ok` means the process is up. Complete a request to verify its models. If absent and ports are free, start `scripts/sprint_demo.sh local` and `scripts/interim_review.sh offline` in separate sessions. If MPS or the archive is unavailable, use `scripts/sprint_demo.sh quality` for the first session. Select a free loopback port with PB_DEMO_PORT if the usual port is occupied. Leave the [listener study](listener_study.md) off during the recommendation demo. Preview only in a separate supervised session.

## Live walkthrough

1. Run `scripts/sprint_demo.sh local` and open `http://127.0.0.1:8501`. The default reference follows the measured seed-86 implementation. Pick two distinct catalog tracks by artist or song. Use 100 candidates and 0.25 diversity. Check **Compare with opening-track baseline** and generate. Expand the evidence under a bridge. Point out the difference between a retrieved song, a candidate rank and a valid two-song bridge. A zero in a transition count is an unobserved link.
2. In **Sprint cascade**, select the endpoints again if the controls reset. Choose **mmr**, click **Rank bridges** and open **Ranking evidence**. Show the pre-diversity score and the numerical MLP, curator, tag, Cornac and RRF contributions. **logistic_mmr** uses the fitted 13-feature model. **capped** attempts unique middle tracks and a two-appearance artist cap on the shortlist, disclosing relaxed slots. **switch** routes low-support endpoints. **debias_mmr** applies the popularity penalty. These are exploratory policies. Local mode combines exact neural and directed training retrieval. It omits lexical retrieval and differs from the classroom benchmark.
3. **Cold start** in full local mode begins with metadata for a catalog song excluded from training. CPU modes accept typed metadata. Click **Find tracks**, then choose **Use popularity only** and click again. The result is a warm recommendation list for a cold input. No cold embedding is invented. Thumbs are optional. Do not solicit feedback without consent.
4. For the measured live search variant, use the private classroom environment file and the existing verified run. This checkout has both PB_SEARCH_PREFIX and PB_RUN in an ignored, owner-only scope file. On a fresh machine export the approved values. Run `scripts/sprint_demo.sh search`. This enables read-only OpenSearch BM25 and ANN on button clicks with local directed edges. No index creation, service start or S3 action occurs. Show the search and graph source labels. If an adapter fails the demo flags a popularity fallback. Stop with Control-C. Restart local mode when access expires.
5. For live Neptune proof, open only the assigned Workbench project folder. Show the two scoped verification summaries and the warm probe summary, keeping infrastructure details and individual records private. Use the read-only verification cell of [the notebook](../notebooks/Day11_Neptune_Workbench.ipynb) with the original manifest, load receipt, approved scope and VPC environment if a fresh count is explicitly needed. **Never rerun staging or submission to demonstrate counts.** A mounted matching receipt and explicit graph benchmark scope are required by the optional in-VPC adapter. No model bundle was uploaded to Workbench.

The application loads models once per process, caches the content index and the example, and retains only the current result in session state. Private JSONL under the ignored artifacts directory contains timing, slate size, policy, warmth and an opaque impression ID. A reaction links only to that ID. No profile, search input, catalog identity or target enters the log. The single hybrid weight field is null for multi-channel policies. The device log is for diagnosis only. It lacks item-level impressions, serving propensities and attribution, so it cannot support a CTR or causal fairness claim. Records from automated exercises must never count as listener research. The app does no training.

## Quality experiment · optional local comparison

Choose **Quality experiment** in the sidebar. Search two distinct known songs. Select **Find bridges** before the talk so the private model and training membership are cached. The first request checks the pinned bytes and catalog order. Expand **Evidence for bridge 1** to show slot rank, retrieval sources, co-membership with the nearer endpoint and three directed counts. Sources identify how each candidate entered the union. They do not explain the magnitude of a tree prediction.

Enable **Use the fifth bridge for discovery when possible** and select **Find bridges** again. Compare the first four orders. The fifth can change if none of the original five includes a song beyond training rank 10,000. Read the status even when the rule cannot make a change. Return to **Reference** to leave the experiment. No cloud request is made in this mode. The result depends on the existing local EXP-84 fit and verified warm bundle. If either is unavailable, use Reference and show the [aggregate comparison](../experiments/results/quality_v1/comparison.html).

## Reproduction contract

### Read-only rehearsal

From the root of the complete private checkout, these commands check the saved evidence and the two running services. They never fit or score a model. The dashboard command recreates missing derived views from public evidence and verifies existing files. The study command reads assignments only. Each health request should return `ok`.

```bash
.venv/bin/python -S -m deployment.sprint.defense
.venv/bin/python -m deployment.quality.artist_audit
.venv/bin/python -m deployment.study.design
curl --fail --silent --show-error --max-time 3 http://127.0.0.1:8501/_stcore/health
curl --fail --silent --show-error --max-time 3 http://127.0.0.1:8502/_stcore/health
```

Run `PLAYLIST_BRIDGE_UI_REAL=1 .venv/bin/python -m pytest -q` for a regression rehearsal on the Mac. The UI tests use label-free endpoints and private assets. Tests exercise database writes only against temporary study fixtures. The real study requires its own approval and session.

### Existing experiment recipes

These are independent recipes for a fresh authorized workspace. Completed runs are immutable. First inspect [the release evidence](../experiments/results/release_freeze_v1/run_metadata.json) and [the Day 11 controls](day11_operations.md). Preserve the current results. The CLI commands below use `.venv/bin/python -m` before each module.

| Module | Input and output |
|---|---|
| `models.sprint_baselines` | Verified train matrices to Cornac MostPop, curator SVD and metadata TF-IDF metrics |
| `models.sprint_bpr` | Training interactions to private item factors and row-aligned metadata |
| `models.sprint_calibration` | Archived prefix86 with original chronological cut to private logistic coefficients. MPS required |
| `deployment.sprint.collect` | Scoped search authorization, named benchmark index and run to private JSONL and completion digest. Two read workers. Resume only a matching unfinished ledger |
| `deployment.sprint.graph_probe` | Local training transitions and development anchors to private direction-sensitive digests. No target labels |
| `deployment.sprint.scorecard <private-search-directory>` | Candidate ledger plus local graph to first cascade report. Optional `--graph <benchmark-json>` checks live parity at reduction time |
| `deployment.sprint.calibrated <private-search-directory> <cascade-json>` | Score the trained challenger, requiring byte-identical ordered pools. Preserve the control |
| `deployment.sprint.cold` | Local metadata and low-support safety checks. Private clipped frequencies |
| `deployment.sprint.latency` | MPS and local graph. The explicit `--live-search` option adds 201 × 4 remote searches and requires the assigned index environment |
| `deployment.sprint.evidence <fresh-output-directory>` | Offline join of completed search, graph and ranking evidence. Requires exactly one selected run of each kind. No model scoring or requests |

The runner [lab.py](../deployment/sprint/lab.py) is a portable companion for an approved Workbench only. Place it beside copies of [workbench.py](../deployment/day11/workbench.py) and [graph_probe.py](../deployment/sprint/graph_probe.py). For a fresh deployment, create separate synthetic and warm directories containing the checked manifest, csv folder and a private target file named `target.private`. Its JSON keys are the eight checked environment names in the runner. No password belongs in this file. Bind the manifest digest independently on the Mac. Verify archive sizes and hashes at the destination before using any file. Set PB_IN_VPC=yes and the exact PB_APPROVE value `<action>/<mode>/<scope>/<staging-prefix>` for each approved invocation of `python lab.py <mode> <action>`. Use stage, load, verify, then benchmark in sequence. The last operation additionally needs PB_GRAPH_BENCHMARK and the matching warm anchors file. This is a future deployment recipe, not a request to repeat the active job. The live run used a private wrapper before explicit environment checks were moved into this companion. The core loader still checks action, role, region and namespace. A monitor timeout means inspect the same job. An ambiguous submission must be reconciled with the instructor.

A combined app host needs authorization for the existing VPC compute, private bundle distribution, networking, access control, quotas and cleanup. No such deployment is claimed. The serial reference server is for local tests only. Preserve private receipts before classroom shutdown. Do not delete shared data.

### EXP-90 · Private CPU path

On the existing checkout, `.venv/bin/python -m deployment.sprint.host` verifies the CPU inference assets and prints a private inventory. `scripts/sprint_demo.sh bundle` uses these assets on loopback without the raw archive, validation queries or additional metadata catalog. This mode supports Reference, Sprint cascade and a typed cold input. The original full local EXP-84 route still reads training histories.

The [EXP-99 CPU challenger](../experiments/results/quality_v1/cpu_portability.json) adds the existing fit, model and 68,312 nonempty training membership rows. The 621,027 memberships match the Day 11 digest. Total private files occupy 189,416,352 bytes. The `quality` launcher includes all three CPU modes above plus Quality experiment. The bundled challenger matched the archive path on all 129 label-free requests, including 64 with discovery enabled. Keep these additional data on the Mac. If the trained artifacts fail verification, choose Reference. Do not rebuild during the talk.

For live search only, PB_DEMO_CACHE=yes permits one validated pair of search results for up to 30 seconds. Only exact matches on the named index and ordered endpoints qualify. The graph and policy run again. Leave cache reuse off for the latency profile. The saved 27.90 ms p95 involved six immediate repeats.

For an authorized existing host only, retain the Git history required by the transitive guard, installed dependencies and the verified private files in their original relative paths. The 14 files total 183,705,971 bytes and include weights, derived interactions and the warm catalog. Treat as private. No transfer has occurred. Exclude raw sources, private evaluation ledgers, participant data and credentials. Code, interpreter, packages and three graph receipts require separate space. The instructor must confirm the host, private route, data rights, transfer method and coverage before transfer.

The `joint` launcher consumes explicit environment variables. PB_RUN identifies the graph run. If search used a different run set PB_SEARCH_RUN separately. PB_SEARCH_PREFIX, PB_SEARCH_BENCHMARK and PB_APPROVE must match the named warm index and its search-only scope. Supply the OpenSearch variables privately. Set PB_DEMO_GRAPH_ROOT to an authorized private directory containing manifest.json, load.private and verified.private. Bind PB_GRAPH_PREFIX, PB_GRAPH_BENCHMARK, PB_MANIFEST_SHA256, PB_BUCKET, PB_S3_PREFIX, NEPTUNE_ENDPOINT, AWS_REGION and PB_IN_VPC to the original approved verification. No loader role is needed for reads. Never set the VPC flag on a Mac outside the VPC.

The joint route checks both directed weighted lists against the local graph, including omitted and duplicate edges. Streamlit falls back to popularity if verification fails. The three displayed transition counts always use the local training snapshot. Verify the UI source before describing a connection as live.

Local profile command is `.venv/bin/python -m deployment.sprint.latency --device cpu`. Only after scoped approval for 804 search requests, 402 graph traversals and index checks on the covered host, add `--live-search --graph-root "$PB_DEMO_GRAPH_ROOT"`. The output directory is ignored and separate from the original tournament. Any failure leaves the target unscored and returns nonzero. Cold failures cannot become warm successes.
