#!/usr/bin/env bash
# Explicit one-time frozen evaluation, then publish only aggregate evidence.
set -euo pipefail
if [[ "$#" -ne 1 || "$1" != "--confirm-frozen" ]]; then
    echo "Usage: bash scripts/final_evaluation_batch.sh --confirm-frozen" >&2
    exit 2
fi
cd "$(git rev-parse --show-toplevel)"
git pull --ff-only origin main
PY=.venv/bin/python
OUT=experiments/results/protected_evaluation_v1_mps
# The audited release predates this wrapper. Keep all its implementation files unchanged,
# including transitive dependencies not individually named in the frozen manifest.
FREEZE_COMMIT=43d3206f46df348a70b47bb9c64097383ff026be
if ! git diff --quiet "$FREEZE_COMMIT" -- data_pipeline retrieval evaluation mlops experiments/*.py configs/release_v1.json; then
    echo "Frozen implementation differs from the audited commit; stop without scoring." >&2
    exit 1
fi
if [[ -n "$(git status --porcelain --untracked-files=no)" ]]; then
    echo "Tracked worktree must be clean." >&2
    exit 1
fi
# Do not run a second scoring attempt via another backend.
if [[ -e experiments/results/protected_evaluation_v1_cpu ]]; then
    echo "A CPU evaluation already exists; preserve it and review." >&2
    exit 1
fi
"$PY" -m pytest -q
if [[ -f "$OUT/run_metadata.json" && -f "$OUT/metrics.csv" && -f "$OUT/kpi_ledger.csv" && -f "$OUT/REPORT.md" ]]; then
    echo "Completed evaluation exists; preserving and publishing without rescoring."
elif [[ -e "$OUT" ]]; then
    echo "Incomplete evaluation exists; preserve it and report the failure. No automatic retry." >&2
    exit 1
else
    "$PY" -u -m experiments.protected_evaluation --device mps --confirm-frozen
fi
"$PY" -m experiments.dashboard
git add -- "$OUT" experiments/presentation/
if ! git diff --cached --quiet; then
    while IFS= read -r path; do
        case "$path" in "$OUT"/*|experiments/presentation/*) ;; *) echo "Unrelated staged file: $path" >&2; exit 1;; esac
    done < <(git diff --cached --name-only)
    git commit -m "P8: frozen later-period evaluation and charter KPI evidence"
fi
git pull --rebase origin main
git push origin main
echo "SUCCESS: frozen evaluation evidence published"
