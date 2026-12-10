#!/usr/bin/env bash
# One goal-oriented research batch; never stage raw/private data or unrelated configs.
set -euo pipefail
cd "$(git rev-parse --show-toplevel)"
git pull --ff-only origin main
PY=.venv/bin/python
"$PY" -m pytest -q
OUT=experiments/results/cold_transfer_exposure_v1_mps
if [[ -f "$OUT/run_metadata.json" && -f "$OUT/cold_metrics.csv" && -f "$OUT/exposure_metrics.csv" && -f "$OUT/REPORT.md" ]]; then
    echo "Completed report exists; preserving it and publishing."
elif [[ -e "$OUT" || -e data/processed/cold_transfer_exposure_v1_mps ]]; then
    echo "Incomplete run exists. Preserve artifacts; report error for recovery before retraining." >&2
    exit 1
else
    "$PY" -u -m experiments.cold_transfer_exposure --device mps
fi
"$PY" -m experiments.dashboard
git add -- "$OUT" experiments/presentation/
if ! git diff --cached --quiet; then
    # Refuse to commit unrelated already-staged files.
    while IFS= read -r path; do
        case "$path" in "$OUT"/*|experiments/presentation/*) ;; *) echo "Unrelated staged file: $path" >&2; exit 1;; esac
    done < <(git diff --cached --name-only)
    git commit -m "P5c/P5d: cold transfer and exposure research evidence"
fi
git pull --rebase origin main
git push origin main
echo "SUCCESS: research package published"
