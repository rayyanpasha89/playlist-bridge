#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
umask 077
unset PB_APPROVE PB_STUDY PB_DEMO_LIVE PB_DEMO_GRAPH_ROOT PB_REVIEW_LIVE
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
if [[ "${1:-}" == --original ]]; then
    shift
    exec .venv/bin/python -m deployment.studio.server "$@"
fi
exec .venv/bin/python -m deployment.studio.server_fast "$@"
