# Model-first MLOps architecture

## Operating architecture · December 16

| Path | Data and computation | Boundary |
|---|---|---|
| Frozen reference | Pinned warm-v1 bundle, seed-86 neural query and item projections, curator Adamic–Adar, filtered tags, RRF, independent pair order and artist MMR | Original CPU/MPS scorer retained for parity. Protected panel sealed |
| Classroom cascade | Live BM25 and filtered HNSW inner product in one index, weighted next-track graph lists, RRF, two 100-song pools, selectable ranking and diversity rules | Mac uses snapshot edges. Private Workbench matched 900 lists. Joint client tested with simulated transport |
| Quality challenger | Training-prefix encoder, eight-channel union, pointwise tree, rank product, optional fifth-pair discovery | Local research only. Archive or the independently checked binary training membership |
| Local catalog discovery | [Opt-in separate demo](../app/discovery.py), verified cold identities, sparse tags fitted on warm songs and read-only MSD lookup. Only a repeated fifth-row position can change | CPU only. Requires private metadata. No alternate graph edges or vectors, listener data, new remote index or modification to the main app |
| Listener evaluation | Blinded cached comparisons from the second validation sample, consented anonymous SQLite allocation, private export | Separate launch mode before ordinary model loading. No production feedback or training connection |

[Compact scoring](../deployment/sprint/serve.py) reuses the local neural scores and computes sparse candidate features on the retained IDs. Unbatched ordering is deliberate. An optional short cache stores only validated search IDs. It is disabled by default. Explanations report actual retrieval ranks, displayed path counts and blend contributions where available. The experimental tree reports evidence sources without causal attribution. A graph mismatch or service error discards the stale slate and exposes fallback. Deployment still depends on the [private host](deployment_window_runbook.md#joint-profile-approval-boundary).

The [CPU runtime](../deployment/sprint/host.py) verifies the release bundle and Cornac and logistic artifacts. The [optional membership reader](../deployment/quality/storage.py) additionally checks the training membership digest, shape and canonical sparse structure. Empty histories carry no membership mass. The private artifacts and software environment are separately versioned. The [clean installation](cpu_rehearsal.md) matched 17 CPU cases on the same Mac with 55 pinned packages. A separate Linux installation and concurrent behavior remain open.

## Historical design at 5efa2fd

1. Source contracts: verified raw checksums, chronological behavior cutoff, strict identity and missingness; retrospective tags explicitly marked.
2. Feature build: deterministic item order, sparse curator/transition matrices, weighted DF3 TF-IDF. P3b reconstructs behavior and tags from existing verified catalog, not full raw metadata joins.
3. Training: version configuration, seed, objective, negative sampling, feature hashes, environment, weights and metrics. Candidate model selection remains pending.
4. Evaluation: development-only tuning, common charter metrics, protected later evaluation after freeze.
5. Artifact registry: manifest and external expected hash, staged atomic publication, immutable private model/features, semantic matrix fingerprints, no silent overwrite. Candidate is not active automatically.
6. Release: later explicit promotion/rollback with prior version retained, validate integrity and parity before activation.
7. Monitoring: aggregate candidate fill, fallback, exposure, latency, errors, drift; no fabricated online quality. Feedback only if consented and adequate.

Next: full raw-to-derived rebuild with dependency lock and stage DAG, candidate-aware ranking, multi-seed robustness, cold feature transfer, protected evaluation, promotion/rollback and operational monitoring. Existing bundle validates known inputs and warm feature reconstruction only; does not establish bitwise independent training reproducibility. No AWS writes. No external tool claims until implemented.

P3c isolated raw-source rebuild pending. Cloud MLOps deferred to deployment week; local preprocessing and model research remain priority.

## December 16 · Executed deployment boundaries

The read-only sprint path calls the scoped OpenSearch hybrid index for lexical and endpoint-conditioned ANN lists. A bounded NEXT_TRACK list arrives from a train-only snapshot on the Mac or a receipt-bound Neptune connection inside the approved VPC. Candidate IDs are aligned to the verified 85,051-song order. RRF feeds two 100-ID pools to an isolated ranking module, followed by distinct pair decoding, optional artist MMR, caps and attributed display. No live ranking weights changed warm-v1. The Mac used the snapshot. A separate VPC probe validated all 900 directed rankings by digest. No label or model file was transferred to the classroom services. [Implementation](../deployment/sprint/serve.py) · [Evidence](../experiments/results/sprint6_v1/REPORT.md)

## December 16 · Isolated validation challenger

[Training](../deployment/quality/fit.py) joins chronological prefix86 representations to sparse co-membership and artist rows, then learns a histogram gradient booster on later training windows. Eight channels supply up to 200 candidates each. [Evaluation](../deployment/quality/evaluate.py) retains 100 per slot, decodes pairs and applies .25 MMR. [Discovery](../deployment/quality/exposure.py) can change the fifth displayed option. No validation labels enter serving. The local [demo](../deployment/quality/demo.py) checks the fitted bytes against the committed aggregate digest, verifies the encoder, checks catalog order, rebuilds training membership and caches one read-only resource. This option is independent of the live classroom cascade. Use the reference if experimental assets fail checks. Do not ship Python pickle artifacts to an untrusted host.
