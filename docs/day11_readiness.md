# Instructor checklist · Day 11

> **December 16 update.** The [current checklist](sprint_readiness.md), [measured results](../experiments/results/sprint6_v1/REPORT.md) and [demo guide](sprint_demo.md) supersede earlier status and next steps below. Warm search and scoped Neptune ingestion have passed. Do not repeat uploads, load submission, model fitting or protected scoring. GitHub publication and deployment remain separate gates.

## Current Day 11 evidence

| Requirement | State on December 16 | What can be shown |
|---|---|---|
| Solo repository and reproducibility | Implemented and locally verified | [Schema](../SCHEMA.md), [requirements](../requirements.txt), [environment example](../.env.example), [audit](day11_data_report.md), [retro](day11_retro.md), [verification](../verify_day11.py), [tests](../tests/test_day11.py). Five raw and three derived hashes, strict times, no null retained IDs, no unknown-gap transitions, 913,402 cold songs excluded from training |
| Hybrid index and load | Cloud verified | [Search report](../experiments/results/sprint6_v1/REPORT.md). OpenSearch 2.19.0. Synthetic, representative and warm counts 4, 21,409 and 85,051. A–D BM25 and filtered 128D FAISS HNSW inner product. 99.90% ANN overlap at 100 |
| Sample retrieval latency | Cloud executed · target missed | Zero of 55 warm-index smoke calls below 20 ms on the client. Artist/title and vector warm smoke p95 were 51.78 and 54.69 ms. Local OpenSearch had no listening service |
| Training graph | Cloud verified | Nine converted CSVs, successful loader with zero reported errors, 175,722 vertices and 2,868,316 edges. Label counts, three bounded paths, six fixtures and 900 ordered weighted directions verified in private Workbench |
| Remaining dependencies | Pending or blocked | Submission and acceptance are instructor decisions. No expanded ingestion approval. Joint application latency requires a [designated host](deployment_window_runbook.md#joint-profile-approval-boundary). No further ingestion is required for the existing demonstration |

The [current matrix](sprint_readiness.md) records the latest test result, later ranking work and deployment boundaries. The status below describes December 15 only.

## Historical checkpoint

Rayyan Pasha · solo · 15 December 2026 · defense December 18

**Day 11 remains open at live ingestion and submission.** The attached Day 11 brief (SHA-256 3d2e5feb990f0367fc7515746ef6e1d5b6f309afcf4b1f7d6905f539298f5d6c, pages 5–9) gives shared-service naming patterns and the solo rubric. The solo brief prioritizes repository documentation, data engineering and Stage 1 search/graph ingestion. Cornac sweeps, new rankers, lyrics, additional sources and UI work are deferred.

Implemented means a concrete entry point exists. Locally executed means it ran with an observed outcome. Locally verified requires a checked expectation. Cloud verified requires evidence from the instructor environment. Pending denotes outstanding work. Blocked names a dependency. Cloud verification covers authentication, engine version and console state only.

| Requirement | State | Prior evidence and new check | Result and remaining dependency |
|---|---|---|---|
| Handoff and P9a | Locally verified | Implementation 66eee58, [rehearsal](../experiments/results/deployment_rehearsal_v1/REPORT.md) at 9b58d57 | Downloads patch absent. 200/200 identical candidate and display orders, 24 score comparisons with maximum absolute error 4.17e-7. Per device 24 API comparisons, nine rejections, full fill, zero warm errors. Synthetic rollback passed |
| Service objective | Locally executed · Cloud blocked | Serial reference server, 200 sequential requests and 40 under contention per device | CPU/MPS sequential p95 44.84/49.97 ms, four-client p95 165.05/187.91 ms. Deployed 200-request p95 needs approved hosting and measurement |
| Repository and schema | Locally verified | [Schema](../SCHEMA.md), [.gitignore](../.gitignore), [.env.example](../.env.example), [requirements](../requirements.txt), [tests](../tests/test_day11.py) | Ignored private files and staged 50 MB gate checked. Python 3.12.16 on M4 Pro, 24 GiB unified memory, 115 GiB disk available at inspection, MPS usable. Clean-machine installation remains unverified |
| Raw data and joins | Locally verified | P3c hashes and [audit](../deployment/day11/audit.py) | 5 raw + 3 derived hash matches, 84,758 strict warm, 67,606 positive tags, 84,643 core acoustic. Retrospective time caveat |
| Split, IDs and missingness | Locally verified | Raw positions vs supplied segments, membership digest and time inequalities | 101,343 unique timestamped playlists, 70,940 / 15,201 / 15,202, zero null retained keys, duplicate playlist IDs or gap discrepancies |
| Statistics, SVD and cold isolation | Locally verified | Training membership digest, popularity, sparse reconstructions and strict cold anti-join | 621,027 binary memberships, 65,629 DF3 dimensions, 913,402 disjoint cold IDs. Learned weights protected |
| Classroom access | Cloud verified · read only | [Read-only preflight](../experiments/results/day11_stage1_v1/classroom_preflight.json), 15 December 2026 | OpenSearch 2.19.0 and authenticated identity confirmed. Role definition HTTP 403. The Mumbai console showed the assigned cluster and writer available and the Workbench stopped. No prefix assignments established |
| OpenSearch mappings and ingestion | Implemented · Locally verified for payloads | [REST adapter](../deployment/day11/search.py), [catalog streams](../deployment/day11/catalog.py), mock retries, count and transport tests | 4/21,409/85,051/998,453 documents validated. Live PUT, bulk responses, store size and counts require assigned scope, permissions, quota and approval |
| BM25 A–D and ANN | Implemented · Cloud blocked | [Mapping](../experiments/results/day11_stage1_v1/mapping.json), engine references, synthetic fixture | 128D FAISS inner product. GET / version guard, sample queries and timing code ready. Plugin settings readback, search quality and <20 ms outcomes pending |
| Local OpenSearch | Locally executed · Blocked | Loopback requests and independent curl exit 7, no listener, executable or installed local runtime found | Connection refused before HTTP. Mock HTTP passed. Requires compatible local server or approved lab |
| Vector parity and ANN | Locally verified | [Vector audit](../deployment/day11/vector_audit.py), CPU exact vs independent FAISS | 76,545,900 scores identical with inner product. Local ANN recall@500 vs exact 99.81%. Cloud ANN pending |
| Neptune export and conversion | Locally verified | Original pb1 manifest, [streaming converter](../deployment/day11/graph.py) and corruption tests | 9/9 files, every edge checked, 175,722 V / 2,868,316 E. Local scope only. Confirm assigned graph and staging prefixes |
| Workbench and loader | Implemented · Locally verified on fixtures | [Standalone notebook](../notebooks/Day11_Neptune_Workbench.ipynb), private manifest, [runner](../deployment/day11/workbench.py) | Notebook schema, nine byte-identical synthetic files, SDK input shapes, mock staging, timeouts, failed loads, count, path and parity checks. Requires authorized S3 objects, private Workbench and role |
| Live Neptune | Blocked | Six local NEXT_TRACK and AA fixtures | Await loader receipt, zero errors, scoped totals by label, three paths and bounded neighbour score parity |
| Retrieval tournament | Locally executed and verified for local routes | [Comparison and trade-offs](day11_data_report.md), [all cutoffs](../experiments/results/day11_stage1_v1/retrieval.csv) | 450 development queries, 900 targets. Frozen K100 158, diagnostic K500 302. Cloud routes and combined benchmark require separately approved requests |
| Automation | Locally verified | [Verifier](../verify_day11.py) and full suite with real AppTest | 110 passed, zero skipped. [Mode evidence](../experiments/results/day11_stage1_v1/integration_gates.json). Offline and synthetic completed. Local integration blocked. Cloud gate returned BLOCKED with approval unset. No live score inferred |
| Git, walkthrough and reflection | Local commits and [retro](day11_retro.md) complete · Pending | Local scoped commits and review | Public push requires owner approval. The local history meets the three-commit threshold. Delivery to GitHub main by the 14:00 deadline, a substantive peer PR comment or solo exception, and the three-minute oral check remain unverified. No backdated claim |
| Defense | Pending | [Technical notes](day11_defense.md), [model card](model_card_warm_v1.md) | Local evidence ready. Live proof, instructor acceptance and oral rehearsal remain open |

## Review record

Reviewed the data audit, document generator, search adapter, graph converter, Workbench code and notebook, tournament, vector diagnostic, verifier and tests. The [schema](../SCHEMA.md) maps the frozen source folders to the isolated deployment equivalents. Review found a partial-retry ledger that could lose earlier permanent failures, a mutable synthetic manifest on resume, and insufficient binding between graph verification and a later combined benchmark. Commit 85869da addresses these, checks response indexes and representation versions, and exercises filtered ANN and cold lexical search on fixtures. Verification receipts are local safeguards, not external attestations.

The temporary SDK’s own tests initially interfered with pytest collection. Isolating that directory restored project discovery. Final project pytest with real AppTest passed 110 tests. Ruff passed on the new modules, entry point and tests. pip check and offline notebook schema validation passed. The live mapping, index permissions, GraphSON response format and request latency still need direct tests. The historic presentation dashboard stays attached to its original evidence.

## Decision by area

1. **Instructor checklist.** Local solo deliverables are available. The live scorecard and GitHub push gate remain open.
2. **OpenSearch.** Payloads and failure handling are tested. The sandbox reports 2.19.0. Synthetic ingestion requires a confirmed namespace and index rights.
3. **Neptune.** The original export is verified and conversion is ready. The supplied Workbench folder permissions are independent of the team ID assignment.
4. **Retrieval infrastructure.** The local tournament and operational adapters exist. The low standalone graph fill argues for preserving fallbacks. Service fusions await matched measurements.
5. **Scientific rigor.** Release and protected evidence preserved. Development results are exploratory, tags retrospective, exact historical recovery weak, and no controlled listening data exists.
6. **Deployment.** Ingestion awaits the [scope and capacity checks](day11_operations.md). Local contention exceeds the application target. The serial loopback reference is unsuitable for public exposure.
7. **Technical defense.** Data lineage, decisions, limitations and anticipated questions have measured answers. A live demo claim requires service evidence or an explicit instructor exception.
