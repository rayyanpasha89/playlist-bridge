#!/bin/bash
# Start a private review on loopback. The application can read only the selected search index.
set -eu
umask 077
cd "$(dirname "$0")/.."
if [[ "${1:-offline}" == "live" ]]; then
    : "${PB_GRAPH_PREFIX:?Provide the confirmed graph prefix without the underscore}"
    set -a
    source .env.day11
    source .env.sprint-scope
    set +a
    : "${PB_SEARCH_PREFIX:?Missing approved search scope}"
    : "${PB_RUN:?Missing verified warm run}"
    export PB_SEARCH_BENCHMARK="${PB_SEARCH_PREFIX}_playlist_bridge_v1_warm_${PB_RUN}"
    export PB_APPROVE="search/$PB_SEARCH_BENCHMARK" PB_REVIEW_LIVE=yes
    unset PB_BUCKET PB_LOADER_ROLE NEPTUNE_ENDPOINT
else
    unset PB_REVIEW_LIVE PB_APPROVE
fi
exec .venv/bin/python -m streamlit run app/interim.py --server.address=127.0.0.1 --server.headless=true --server.port="${PB_REVIEW_PORT:-8502}" --browser.gatherUsageStats=false
