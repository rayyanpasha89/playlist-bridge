# P9 deployment window runbook — warm v1 research release

## December 18 · Narrow classroom check

The [checker](../deployment/sprint/classroom_check.py) distinguishes a historical receipt from one live service. No mode changes, uploads, service starts or deletions. [Tests](../tests/test_classroom_check.py) simulate requests, missing permissions, an expired window, partial responses and count drift. The Mac confirmed the saved counts and rejected the live launcher outside hours on December 17. Keep the live and saved results separate.

**December 18, 2026 at 09:06:01 IST.** The single authorized OpenSearch probe passed. The index had 85,051 documents and 85,051 warm vectors. BM25 and vector search each returned five hits. This observation establishes availability at that time only. Do not repeat the scheduled probe.

**Neptune at the morning check.** No signed-in Workbench session was available for a fresh graph read. The [saved evidence](../experiments/results/sprint6_v1/REPORT.md#exp-78--private-graph) confirms the completed load of 175,722 vertices and 2,868,316 edges and the comparison of 900 directional lists. Use slide 18 or [the saved graph](http://127.0.0.1:8502/?section=Neptune). Leave the existing load intact. A joint cloud deployment remains unverified.

- **Offline at any time.** Run `scripts/classroom_check.sh` from the project root. It reads the saved mapping, vector count, scoped graph totals, load status, six fixtures and 900 matched directional lists. Expect `source` to say `saved`. This checks receipt consistency only.
- **OpenSearch, completed.** The single run of `scripts/classroom_check.sh search` used the prepared Mac during covered classroom hours. It uses the same private settings as the existing classroom launcher. At most seven HTTPS reads check version, mapping, count, two five-hit lexical searches, one five-hit vector search and one filtered count. The final count requires an actual embedding, a positive availability flag and a false cold flag for each document. Errors reveal no request, index or song details. Exit 2 means the preflight is unavailable, including a closed window. Exit 1 means the check failed. Do not substitute a saved count for a failed fresh read.
- **Neptune.** In the already running, signed-in private Workbench use the prepared bounded graph cell once. Expect three directed track edges, one artist and three tags. Avoid a full recount. If a separate approved runtime already has the matching warm receipts and VPC environment, the optional `python -m deployment.sprint.classroom_check --graph PRIVATE_RECEIPT_DIRECTORY` performs a single bounded aggregate read instead. It requires the [existing receipt checks](../deployment/day11/workbench.py), the exact assigned graph benchmark scope and separate `PB_APPROVE=graph-read/<scope>` in the process. Never put this setting in source or use it on the Mac. A small path check cannot refresh the full totals.
- **If unavailable.** Keep [Studio](studio.md) running. Show [saved search](http://127.0.0.1:8502/?section=OpenSearch) and [saved graph](http://127.0.0.1:8502/?section=Neptune) with their historical dates. Each successful live check is point-in-time only. Separate checks do not establish a joint deployment.

## Joint profile approval boundary

**December 16 evening.** Existing OpenSearch and Neptune loads are complete. The [separate-service evidence](../experiments/results/sprint6_v1/REPORT.md) and the [offline CPU demonstration](sprint_demo.md) are sufficient for a fallback. No operational need for additional infrastructure, expanded indexing or service starts.

If a joint profile is required, use the following single bounded scope with the instructor. Keep service names and credentials in private configuration. Rotate any previously shared temporary secrets through the instructor before reuse.

| Gate | Exact scope |
|---|---|
| Existing host | Obtain the designated, already-running SSM-managed host and authorized session workflow privately. Confirm classroom coverage at zero personal cost, private routing to OpenSearch HTTPS 443 and Neptune TLS 8182, and permission to handle the data. Use the [minimum session permissions](#december-16--minimum-classroom-access) below. |
| Runtime files | Approve a private transfer or mount of the 14 verified baseline assets, 183,705,971 bytes (175.20 MiB), plus approved source, Git history for the freeze check, dependencies and the three existing Workbench receipts. Confirm their exact size and hashes privately before transfer. The receipt set comprises manifest.json, load.private and verified.private. It is required for scope validation. No raw archives, held-out examples, study data or optional 5,710,381-byte challenger extension. |
| Read scope | Only the existing named warm index and corresponding project-scoped warm graph. Use the previously confirmed distinct prefixes and run IDs. Never use an account name, folder name or wildcard as a target. No S3 access or data-plane writes. |
| Workload | One CPU profile with 201 label-free endpoint requests, seed 42, no search cache. Two clients each check version, mapping and count once (six startup reads). Up to 804 searches, 402 bounded weighted graph queries and a local metadata fallback check per request. Search returns up to 1,000 hits per channel per position. The directional graph cap rejects overflow above 320. No ingestion or repeated profile on failure. |
| Verification | Validate the 85,051-document mapping and count, project scope, and live directed results against sorted local weights and IDs. Require five four-distinct-track alternatives with the requested endpoints and ten finite fallback suggestions. Report first request separately, 200 warm caller percentiles and failure rate. Any error voids the target, three stop the run. Measure against 150 ms p95. Retain only reviewed aggregates outside the private host. |
| Costs and shutdown | Requests use shared CPU, memory, storage, I/O and possible data transfer. Cost is unverified. Require confirmed coverage for all operations, a retention owner and a weekday slot within 09:00–19:00 IST through December 18. End the session promptly. No provisioning, public bindings, service state changes, IAM changes or resource deletion. |

If any prerequisite is missing, leave joint latency unmeasured. The [profile implementation](../deployment/sprint/latency.py) uses the default sprint MMR policy. The experimental boost model is outside this profile. Classroom Workbench inactivity timeout is reported as 60 minutes. Reconnect only within the approved window and confirm state before any action.

## Defense day safeguards

### December 17 morning check

At 09:00:18 IST the [read-only demo](../deployment/sprint/interim.py) validated the existing warm mapping on OpenSearch 2.19.0. The named index returned 85,051 documents. The title uses BM25 with k1 1.2 and b 0.75. The 128-dimensional field uses FAISS HNSW with inner product. At 09:07:34 a filtered count found 85,051 documents with an embedding present, embedding availability true and cold status false, with zero failed shards.

| Live example on December 17 | Hits returned | Client ms | Server ms |
|---|---:|---:|---:|
| Opening artist BM25 | 5 | 141.28 | 101 |
| First missing position HNSW | 5 | 2,324.42 | 2,289 |

These are single observations from a readiness check. Both missed 20 ms. The vector delay was largely inside the server. This check cannot establish a cause, warm percentiles or changes in quality. Preserve the [original benchmark](../experiments/results/sprint6_v1/REPORT.md). During a demo wait for the first result before touching the form again.

Around 09:22 IST the existing classroom Workbench was Ready. A separate scoped read matched all four vertex and five edge labels in [EXP-78](../experiments/results/sprint6_v1/REPORT.md#exp-78--private-graph), totaling 175,722 vertices and 2,868,316 edges. One eight-edge limit returned tags alone. Limiting each relation separately produced three directed transitions, one artist and three tags in the Graph tab. The local [query builder](../deployment/sprint/interim.py) matches that private cell. The earlier 900 neighbour comparisons remain the historical parity evidence. No loader submission, upload or service start occurred during this check.

At 09:36 IST the read-only OpenSearch form displayed its verified timestamp and both five-row results. These checks are point-in-time observations. For a subsequent talk, confirm a current result before calling it live. Workbench may idle out after 60 minutes. Privately choose the assigned Ready instance and **Actions → Open JupyterLab**. If unavailable, go to [saved evidence](http://127.0.0.1:8502/?section=Neptune). Do not restart a service, ingest data or run a loader as part of this demonstration.

The [Day 14 presenter guide](../scripts/walkthrough_live.py) supersedes the earlier PDF. Share only the [three-page handout](../output/pdf/Playlist-Bridge-Day14-Timing.pdf). The [older walkthrough generator](../scripts/presenter_guide.py) uses the archived result tables and opens no connections. It produces a private, Git-ignored presenter PDF. The [short script](open_and_show.md) remains available without ReportLab. Keep the assigned notebook name, folder and private query off the projector.

### Local fallback

The [optional cold-song demo](sprint_demo.md#optional-cold-song-demonstration) is a separate local process on 8503. Its private tag database, cold catalog, challenger, selection log and metadata files are outside the host transfer request. No change to the warm index scope or shared graph. The default two-server rehearsal remains independent of this process.

**December 17.** [EXP-108](cpu_rehearsal.md) matched all 17 baseline outputs in a fresh CPython 3.12 environment on the same Mac. The [wheel lock](../requirements-cpu-macos-arm64.lock) targets Apple Silicon. Prepare and check a separate wheel set for any approved Linux target. The local environment occupied 1,409,743,801 bytes plus runtime assets. All planned outgoing and incoming degrees fit the 320 limit on the verified snapshot. Keep the runtime guard and check the live host independently if authorized.

The [private rehearsal check](sprint_demo.md#read-only-rehearsal) reads existing evidence and can check the two loopback health pages. It performs no fresh classroom operations. Prefer this route when the instructor window is closed, access has expired or the Workbench is inactive. Use the [print brief](../output/pdf/Playlist-Bridge-Defense-Brief.pdf) if model verification fails. Preserve original artifacts and investigate rather than rebuilding the release during a talk.

Keep the listener mode unset for the demo. Use the popularity-only control to avoid experimental search. Reset the session between presenters. Timing records remain private after reset. An integrity error invalidates the benchmark, even if the demonstration shows a fallback.

EXP-104 found 264.65 ms p95 even for ideal overlap of fixed server durations. EXP-107 measured cached CPU AppTest reruns, without network. Neither replaces a deployed timing result. Keep the scoped workload above unchanged, do not authorize a second run automatically, and retain the classroom receipts before instructor shutdown. No expanded data or storage changes are needed.

## Classroom route · 15 December 2026

Use [Day 11 operations](day11_operations.md) for the existing shared lab. This supersedes dedicated infrastructure assumptions and the historical workflow below for the ingestion exercise. No service starts, IAM or network edits, provisioning, independent hosting, private bundle transfers or shared deletion. The [P9a rehearsal](../experiments/results/deployment_rehearsal_v1/REPORT.md) has completed. Skip the auto-publishing shell wrapper. Retain the observed four-client latency miss. [Readiness matrix](day11_readiness.md)

## Historical deployment proposal
No infrastructure is created by this document or local rehearsal. User requested short (~24h) AWS active window in Dec14–18 and no out-of-pocket spend. Exact dates and approved cost still pending. Do not provision now.

## Local P9a acceptance
Run scripts/deployment_rehearsal.sh. Verify bundle and frozen code, compare CPU/MPS exact candidate order and five alternatives across200 label-free endpoints. Local CPU latency and loopback latency are not EC2 timings. If parity differs, preserve evidence and investigate numerical ties without altering frozen evaluation. Do not promote a remote backend if parity is unverified. Local lifecycle rehearsal uses two synthetic artifacts, not a second trained model. Reference HTTP API binds loopback only, serial and unauthenticated; use private network/authenticated proxy for any approved remote demo, never expose this server publicly. No raw archive or protected panel required for service; no new scoring. Observed Mac package versions recorded; Linux install/build and exact environment lock remain pending.

## Go/no-go before the 24h window
- Confirm instructor's ingestion review Dec14 vs defense Dec18; one 24h live window cannot cover both. Agree which requires live service and which may use recorded evidence.
- Verify AWS credit balance/expiry/eligible services and quotas privately; agree explicit maximum estimated costs, teardown owner and scope. Alerts are not hard caps.
- Confirm assigned OpenSearch namespace, rotated credentials, allowed mappings/version/vector support and storage limits. GET-only preflight is not data-plane write authorization.
- Confirm Neptune lab/private access and loader role, S3 prefix and permitted source-derived data. Do not upload real artifacts without applicable dataset terms and authorization. Synthetic smoke only if unresolved.
- Record project-owned resource IDs privately, start/end times and approved cleanup list. No shared-resource deletion or unapproved networking changes.

## Within approved window
1. Synthetic S3, OpenSearch and Neptune smoke; verify scoped read/write and loader permissions. If not permitted, use local evidence and report blocker.
2. Only after permissions, ingest private approved versioned bundle and graph/index artifacts. Verify counts/checksums and exact retrieval parity; ANN recall vs exact separately. Do not substitute a different retrieval algorithm and call it the evaluated model.
3. Run bounded SageMaker processing/pipeline and pending-manual-approval registration if approved; no persistent endpoint needed. Preserve model manifest, code/config, environment and final report. No automatic approval: two quality targets missed. No protected panel in training pipeline.
4. Run EC2 inference on private loopback, authorized connection only. Verify CPU/cloud parity on label-free fixture set, 200 sequential warm requests, p50/p95/p99, cold start, candidate fill, errors, bounded contention; record real deployed p95 scope. No quality claims from operational metrics.
5. Collect aggregate evidence, model card and monitoring counters. Teardown project-owned dedicated jobs/resources per approved inventory; verify residual storage, logs, snapshots, EBS, networking and billing. Do not delete shared resources. Preserve only explicitly authorized artifacts and record retention costs. If a step fails, stop rather than escalating instance size or permissions without approval.

## Stop conditions
Missing permissions/data terms, credit eligibility uncertain, unexpected spend/resource creation, integrity/parity failure, unsafe network exposure. Keep frozen v1 locally and document incomplete cloud scope. No real cloud writes authorized here.

## December 16 · Active classroom inventory

Three scoped search indexes, two disjoint graph scopes, two sets of nine CSV staging objects, one private project directory and loader receipts exist. The instructor owns the classroom infrastructure. Preserve it through the authorized demonstration. Use [read-only demonstration procedures](sprint_demo.md). No reload or expansion is needed. Capture aggregate proofs before the reported December 18 shutdown and request retention confirmation. Stop the local demo on exit. No deletion, instance provisioning, access changes or public service binding is authorized.

## December 16 · Joint host dependency

The owner authorized the covered existing application host. The classroom role denied instance discovery. Obtain the instructor-designated host and authorized connection route before any transfer. A security group, notebook or folder is insufficient. No host deployment, new capacity or private transfer follows from local scoring. Keep the new quality demo on loopback. The earlier reviewed publication reached d686916. Later commits stay local pending separate publication scope.

### December 16 · Minimum classroom access

At 18:38 IST, a scoped HTTPS read verified OpenSearch 2.19.0, the named warm mapping, 85,051 documents and a successful search with zero returned records requested. Earlier scoped ingestion, Neptune loader and Workbench parity evidence remain in the [service report](../experiments/results/sprint6_v1/REPORT.md). Neither the loader nor S3 was exercised again. The private graph must stay in the approved VPC.

- **Previously denied.** The classroom console denied EC2 instance discovery (`ec2:DescribeInstances`). The earlier OpenSearch role-definition read returned 403 and node statistics were restricted. Neither search administrative access nor account-wide EC2 listing is necessary for the demonstration.
- **Unverified.** No confirmed assigned application host ID or authorized connection route is available. Session Manager access has not been tested. The local Session Manager CLI plugin was absent from PATH. A console login does not establish an authenticated CLI session. Keep unrelated AWS profiles out of this check.
- **Ask only if joint hosting is expected.** Request the existing host ID privately, confirmation it is online and SSM-managed, the approved connection workflow and classroom cost coverage. If Session Manager is the chosen route, ask the instructor to confirm `ssm:StartSession` for that host and approved session document only, `ssmmessages:OpenDataChannel` and `ssm:TerminateSession` for the student's own sessions. Request the local port forwarding document only if required to view the app privately. Let the instructor specify any console discovery permissions needed by their workflow.
- **Host requirements.** Ask the instructor to confirm the host already reaches Neptune over TLS 8182 and OpenSearch over HTTPS 443 and to designate a private method for approved runtime files and graph receipts. A security group alone does not establish an instance. Confirm any transfers separately. Never request administrative roles, public SSH, public Streamlit, account keys or broad S3 access.
- **Fallback.** If there is no covered host, ask whether separate Workbench graph evidence and the local app with live OpenSearch satisfy the course requirement. Report end-to-end in-VPC latency as unmeasured.
