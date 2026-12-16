#!/bin/bash
# Run from the checkout. This launcher has no write or provisioning client.
set -eu
umask 077
cd "$(dirname "$0")/.."
case "${1:-local}" in
  local)
    unset PB_DEMO_LIVE PB_DEMO_GRAPH_ROOT
    ;;
  search)
    set -a
    source .env.day11
    if [[ -f .env.sprint-scope ]]; then source .env.sprint-scope; fi
    set +a
    : "${PB_SEARCH_PREFIX:?Set the assigned OpenSearch prefix}"
    : "${PB_RUN:?Set the verified warm run}"
    export PB_SEARCH_BENCHMARK="${PB_SEARCH_PREFIX}_playlist_bridge_v1_warm_${PB_RUN}"
    export PB_APPROVE="search/$PB_SEARCH_BENCHMARK" PB_DEMO_LIVE=yes
    unset PB_DEMO_GRAPH_ROOT
    ;;
  *) echo 'Expected local or search' >&2; exit 2;;
esac
exec .venv/bin/python -m streamlit run app/app.py --server.headless=true --server.address=127.0.0.1 --server.port="${PB_DEMO_PORT:-8501}" --browser.gatherUsageStats=false
