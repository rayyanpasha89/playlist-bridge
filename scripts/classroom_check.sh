#!/bin/bash
# No argument reads aggregate files only. Search is the existing classroom demo scope.
set -eu
set +x
cd "$(dirname "$0")/.."
umask 077
case "${1:-saved}" in
  saved) exec .venv/bin/python -m deployment.sprint.classroom_check ;;
  search)
    .venv/bin/python -m deployment.sprint.classroom_check --window || {
        echo "Classroom closed. No live check. Use the saved evidence."
        exit 2
    }
    for cfg in .env.day11 .env.sprint-scope; do
        [[ -f "$cfg" && ! -L "$cfg" && -O "$cfg" ]] || {
            echo "Private classroom settings unavailable."
            exit 2
        }
    done
    set -a
    source .env.day11 >/dev/null 2>&1
    source .env.sprint-scope >/dev/null 2>&1
    set +a
    : "${PB_SEARCH_PREFIX:?Missing approved search scope}" "${PB_RUN:?Missing warm run}"
    export PB_SEARCH_BENCHMARK="${PB_SEARCH_PREFIX}_playlist_bridge_v1_warm_${PB_RUN}"
    export PB_APPROVE="search/$PB_SEARCH_BENCHMARK"
    unset PB_BUCKET PB_LOADER_ROLE NEPTUNE_ENDPOINT PB_DEMO_GRAPH_ROOT PB_IN_VPC
    exec .venv/bin/python -m deployment.sprint.classroom_check --search
    ;;
  *) echo "Choose saved or search."; exit 2 ;;
esac
