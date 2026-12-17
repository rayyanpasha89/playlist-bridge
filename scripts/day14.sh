#!/bin/bash
# Separate loopback processes for a local classroom demonstration.
set -eu
cd "$(dirname "$0")/.."
umask 077
export PB_DAY14_API="${PB_DAY14_API:-http://127.0.0.1:8515}"
unset PB_APPROVE PB_STUDY PB_DEMO_LIVE PB_DEMO_GRAPH_ROOT PB_REVIEW_LIVE
case "${1:-}" in
  api) exec .venv/bin/python -m deployment.day14.api ;;
  ui) exec .venv/bin/python -m streamlit run app/day14.py --server.address=127.0.0.1 --server.port="${PB_DAY14_UI_PORT:-8505}" --server.headless=true --browser.gatherUsageStats=false ;;
  *) echo "Use scripts/day14.sh api or scripts/day14.sh ui" >&2; exit 2 ;;
esac
