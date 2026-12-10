# AWS MLOps adoption — proposed architecture and gates
Date: 2026-12-10. Owner: Rayyan Pasha. User accepts AWS-based MLOps as a direction. This is not authorization to create billable resources or upload source data. Zero out-of-pocket requirement remains. Mumbai ap-south-1, approved educational profile only. Previously reported credits are not a verified current balance, expiry or eligibility statement.

## Architecture
- Local Apple MPS remains the reference training and experimentation environment. CPU sparse operations stay local when efficient.
- S3 private versioned artifacts (only after source licenses/terms and data permissions are confirmed); manifest, source hashes, feature contracts, code SHA, model version, metric definitions, cohort and environment travel together.
- SageMaker Processing and Training: reusable entrypoints with explicit input/output directories, seeds, immutable configs, exact dependencies and training-only features. Use a synthetic end-to-end job first; real runs only if cost and permission checks pass.
- SageMaker Pipelines: ValidateInputs -> BuildFeatures -> TrainCandidate -> EvaluateDevelopment -> IntegrityAndQualityGate -> RegisterPendingManualApproval. Final protected evaluation occurs after selection and freeze, not on every training cycle. A quality gate uses predeclared thresholds, baseline delta and integrity; no automatic deployment or tuning on protected results.
- SageMaker Model Registry: record candidate and approved releases, preserve model lineage; promotion is manual and requires parity, evidence and explicit authorization. Retain previous approved version for rollback.
- ECR container, EC2 service or other approved hosting: only after packaging and data-plane parity. No always-on SageMaker endpoint by default. OpenSearch and Neptune use authorized course resources where available; no silent substitution or claims of parity.
- CloudWatch: bounded aggregate latency, errors, fallback, candidate fill, and exposure logs; no track IDs or curator identities in public outputs. Monitoring is not recommendation accuracy.
- IAM scoped prefix/resource permissions; no secrets in Git, no public buckets, no existing resource changes without authorization.

## Phase A0 — read-only checks
Run `python -m mlops.aws_preflight --profile default --region ap-south-1` only if default remains the intended educational profile. Probes STS identity and SageMaker list APIs with single-page reads, discards payloads, prints status categories only. No counts or broad inventory exposed. Read access does not establish create permissions, credit eligibility, data authorization or quotas. A denied list action may coexist with a narrowly scoped assigned lab; consult administrator instead of broadening permissions.

## Phase A1 — acceptance prerequisites
Verify current credit balance, expiration, eligible services and region privately in Billing or with lab administrator. Confirm assigned bucket/prefix, execution role, permitted instance types/quotas, namespace and source dataset terms, retention/cleanup. Obtain explicit approval of a bounded cost estimate and resource plan before any create/start/upload. Budget alerts are not a hard cap; even small storage/requests can incur charges. No paid endpoint, training job, bucket or tracker is created in this commit.

## Phase A2 — synthetic cloud smoke
With approval, define a small synthetic artifact and pipeline, validate exact schema and known outputs, register pending approval, test failure gating and version rollback. Set job runtime limits, disable automatic schedules, record measured costs and remove only dedicated authorized resources. Synthetic data avoids dataset transfer but does not eliminate infrastructure charges.

## Phase A3 — real pipeline and model lifecycle
Only after local bundle validation and source terms approval. Refactor full raw preprocessing into configurable stages, pin dependencies, test data quality and deterministic feature contracts, build model runner, compare local/cloud numerical and rank parity. Use selected model after robustness and protected evaluation; register metrics and manifest, not inflated accuracy. Rehearse promotion/rollback, capture deployment/monitoring evidence separately.

## Sources
- https://docs.aws.amazon.com/sagemaker/latest/dg/define-pipeline.html
- https://docs.aws.amazon.com/sagemaker/latest/dg/model-registry.html
- https://docs.aws.amazon.com/sagemaker/latest/dg/model-registry-approve.html
- https://aws.amazon.com/sagemaker/ai/pricing/
- https://aws.amazon.com/sagemaker/ai/faqs/
- https://docs.aws.amazon.com/cost-management/latest/userguide/bcm-lite-use-budget.html

## A0 measured access evidence — 2026-12-10
Student provided successful terminal output from the preflight at commit 754d74c: STS identity and four SageMaker list APIs returned read_ok in ap-south-1. Sanitized evidence: [preflight record](evidence/aws_preflight_2026-12-10.json). No AWS resources created or data uploaded by this probe. Create permissions, role, quotas, credit balance/expiry/eligibility and upload authorization remain unverified. P3b local report directory exists but is untracked; remote results not verified. Do not rerun solely to publish. Next: publish aggregate P3b evidence and review, then design bounded synthetic cloud pipeline after permissions/cost approval. No model quality or readiness increase.

## Deployment-week cost decision — December 10
User requests defer all billable AWS MLOps provisioning until deployment week (Dec 14–18), aiming for a single active window of approximately 24 hours. Prepare local models, data contracts, scripts and evidence beforehand; no new resources, job starts or uploads now. Coordinate with Dec14 ingestion review and Dec18 defense: one window cannot cover live availability at both dates; use preserved evidence/local fallback for the other milestone only if instructor accepts it. Before activation verify credits, data permissions, role, quotas, existing sandbox status and an explicitly approved cost estimate. Prefer existing assigned OpenSearch/Neptune lab, finite jobs, no persistent SageMaker endpoint/NAT or unnecessary domains. Tag only project-owned dedicated resources; document inventory and cleanup before activation. After capture of evidence, stop jobs and remove authorized dedicated compute/storage as appropriate; never delete shared resources. Neptune stop retains storage/backup charges and auto-restarts after seven days; SageMaker real-time endpoint charges require endpoint deletion to stop. Retained S3 objects/versions, snapshots, disks, logs and other resources can cost after compute stops. Verify residual resources and billing; budget alerts not hard caps. One-day window is a target, not zero-cost guarantee. No exact dates or costs committed. Sources: https://docs.aws.amazon.com/neptune/latest/userguide/manage-console-stop-start.html and https://docs.aws.amazon.com/sagemaker/latest/dg/realtime-endpoints-delete-resources.html .
