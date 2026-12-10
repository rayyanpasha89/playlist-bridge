#!/usr/bin/env bash
# One goal-oriented research batch; never stage raw/private data or unrelated configs.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
git pull --ff-only origin main
PY=.venv/bin/python
# Preserve frozen implementation, including transitive modules.
if ! git diff --quiet 43d3206f46df348a70b47bb9c64097383ff026be -- data_pipeline retrieval evaluation mlops experiments/*.py configs/release_v1.json; then
    echo "Frozen implementation differs; stop." >&2; exit 1
fi
"$PY" -m pytest -q
OUT=experiments/results/deployment_rehearsal_v1
if [[ -f "$OUT/run_metadata.json" && -f "$OUT/diagnostics.json" && -f "$OUT/metrics.csv" && -f "$OUT/REPORT.md" ]]; then
    echo "Completed report exists; preserving it and publishing."
elif [[ -e "$OUT" ]]; then
    echo "Incomplete run exists. Preserve artifacts; report error for recovery before retraining." >&2
    exit 1
else
    "$PY" -u -m deployment.rehearse
fi
git add -- "$OUT"
if ! git diff --cached --quiet; then
    # Refuse to commit unrelated already-staged files.
    while IFS= read -r path; do
        case "$path" in "$OUT"/*) ;; *) echo "Unrelated staged file: $path" >&2; exit 1;; esac
    done < <(git diff --cached --name-only)
    git commit -m "P9a: local deployment rehearsal"
fi
git pull --rebase origin main
git push origin main
echo "SUCCESS: research package published"
