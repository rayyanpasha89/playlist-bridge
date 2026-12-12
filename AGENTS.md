# AGENTS.md — Playlist Bridge

## Mission and operating style
This is Rayyan Pasha's solo recommender-systems capstone. Prioritize scientific quality, data preprocessing, representation learning, evaluation, reproducibility and MLOps over UI polish or a completion percentage. Continue from the existing evidence, not a new project. Read docs/CODEX_HANDOFF.md first and follow its links to the source reports.

Work locally in the existing checkout (normally ~/playlist-bridge), using .venv/bin/python (Python 3.12, Apple Silicon MPS when available). Prefer running tests and experiments yourself using the local terminal rather than asking Rayyan to run many commands. Group work into coherent, goal-oriented packages. Check git status and remote head first; preserve user changes and concurrent outputs. Do not force-push, reset work, delete incomplete experiments, or overwrite completed runs. Ask before resolving destructive conflicts. Commit scoped code and sanitized aggregate evidence; do not stage unrelated files. Push only when authorized by the user/workflow and after reviewing the staged diff.

## Non-negotiable research constraints
- Warm v1 is frozen and already evaluated. Do not edit its model, feature preparation, frozen policy, evaluation code or transitive dependencies, or rescore the protected panel for tuning. See configs/release_v1.json and experiments/results/release_freeze_v1/run_metadata.json. Add deployment tooling in separate modules.
- Report measured results, uncertainty, denominators, negative findings and limitations. Do not claim implementation equals execution, parity equals quality, or local latency equals cloud latency. No invented results, unsupported state-of-the-art claims, or post-test model selection. A future v2 would need a new preregistered protocol and new independent evaluation data.
- Preserve the 37+ research discoveries and historical results. Update docs/research_journal.md, docs/research_timeline.md, docs/presentation_discoveries.md (only meaningful verified findings), experiments/registry.csv and docs/master_completion_plan.md as appropriate. Keep model card accurate.
- Use training-only behavior features, strict identity resolution, chronological splits, explicit missingness; never bridge unknown song gaps. Retrospective metadata caveat remains. Never publish private track-level/curator-level records or evaluation labels.
- Keep data/raw/, data/processed/, data/interim/, artifacts/, weights, local config, .agents/, .claude/, credentials and AWS identifiers out of Git. Public repo; review report contents before publishing. Never echo credentials or paste secret values into prompts. Do not read unrelated local folders or credential files.

## Cloud boundary
AWS work is deferred to a short approved deployment window (target about 24 hours, Dec 14–18, 2026). No billable provisioning, start jobs, uploads, permission changes or deletions without explicit scoped authorization. Zero out-of-pocket requirement. Read-only access is not spending/data permission. Verify credits/expiry/eligible services, data licenses, assigned sandbox namespace/role/quota, private network route, cost estimate and cleanup inventory. Do not expose the reference HTTP server publicly or delete shared resources. See docs/deployment_window_runbook.md and docs/aws_mlops_plan.md. No real cloud metrics until measured.

## Next action
Inspect the local checkout and pending deployment rehearsal. Run or recover P9a only if it has not already completed; see docs/CODEX_HANDOFF.md. Then prepare P9b locally, with an explicit cloud go/no-go gate. Do not repeat completed research simply to make the project look more complex.
