#!/bin/bash
# Local listener and laboratory. The measured app remains separate on port 8506.
set -eu
cd "$(dirname "$0")/.."
umask 077
case "${1:-open}" in open|--check|--serve) ;; *) echo "Use --check or --serve."; exit 2;; esac
url=http://127.0.0.1:8508
bridge_ready() {
    curl --noproxy '*' --max-time 2 -fs "$url/v1/health" | grep -q '"version":"bridge/2","ready":true' &&
        curl --noproxy '*' --max-time 2 -fs "$url/v1/start" >/dev/null
}
owner=""
cleanup_bridge() {
    if [ -n "$owner" ] && jobs -pr | grep -qx "$owner"; then kill -TERM "$owner"; fi
}
trap cleanup_bridge EXIT
trap 'exit 0' INT TERM HUP
pid=$(/usr/sbin/lsof -nP -tiTCP:8508 -sTCP:LISTEN || true)
if [ -n "$pid" ]; then
    if ! /usr/sbin/lsof -ap "$pid" -d cwd -Fn | grep -Fxq "n$PWD" ||
       ! ps -p "$pid" -o command= | grep -Fq 'deployment.experience.server' ||
       ! bridge_ready; then
        echo "Port 8508 is busy. The existing process was left untouched."
        exit 1
    fi
elif [ "${1:-}" = --check ]; then
    echo "Discover and Lab is offline. Start with Start-Bridge.command."
    exit 1
else
    unset PB_APPROVE PB_STUDY PB_DEMO_LIVE PB_DEMO_GRAPH_ROOT PB_REVIEW_LIVE
    export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1
    echo "Loading local models. Keep this window open."
    .venv/bin/python -m deployment.experience.server &
    owner=$!
    for ((i=0; i<90; i++)); do
        kill -0 "$owner" 2>/dev/null || exit 1
        if bridge_ready; then break; fi
        sleep 1
    done
    if [ "$(/usr/sbin/lsof -nP -tiTCP:8508 -sTCP:LISTEN || true)" != "$owner" ] || ! bridge_ready; then
        echo "Discover and Lab unavailable. Use Start-Studio.command."
        exit 1
    fi
fi
echo "Discover and Lab ready on $url/"
if [ "${1:-open}" = open ]; then open "$url/"; fi
if [ -n "$owner" ]; then wait "$owner"; fi
