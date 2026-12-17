#!/bin/bash
# Double-click to open the private, offline editor on this Mac.
set -eu
cd "$(dirname "$0")/.."
umask 077
case "${1:-open}" in open|--check|--serve) ;; *) echo 'Use --check or --serve.'; exit 2;; esac
url=http://127.0.0.1:8506
healthy_studio() {
    [ "$(curl --noproxy '*' --max-time 2 -fs "$url/v1/health")" = '{"version":"studio/1","ready":true}' ] &&
    curl --noproxy '*' --max-time 2 -fs "$url/results.json" >/dev/null
}
owner=""
cleanup_studio() {
    if [ -n "$owner" ] && jobs -pr | grep -qx "$owner"; then kill -TERM "$owner"; fi
}
trap cleanup_studio EXIT
trap 'exit 0' INT TERM HUP
existing=$(/usr/sbin/lsof -nP -tiTCP:8506 -sTCP:LISTEN || true)
if [ -n "$existing" ]; then
    if ! /usr/sbin/lsof -ap "$existing" -d cwd -Fn | grep -Fxq "n$PWD" ||
       ! ps -p "$existing" -o command= | grep -Fq 'deployment.studio.server' ||
       ! healthy_studio; then
        echo "Check port 8506 privately. The existing process was left untouched."
        exit 1
    fi
elif [ "${1:-}" = --check ]; then
    echo "Studio is stopped. Double-click Start-Studio.command to start it."
    exit 1
else
    echo "Loading the local catalog and models. Keep this window open."
    scripts/studio.sh &
    owner=$!
    for ((i=0; i<90; i++)); do
        if ! kill -0 "$owner" 2>/dev/null; then echo "Studio stopped before startup finished."; exit 1; fi
        if healthy_studio; then break; fi
        sleep 1
    done
    if [ "$(/usr/sbin/lsof -nP -tiTCP:8506 -sTCP:LISTEN || true)" != "$owner" ] || ! healthy_studio; then
        echo "Studio could not start. The older demonstration is available via Start-Walkthrough.command."
        exit 1
    fi
fi
echo "Studio ready on $url/"
if [ "${1:-open}" = open ]; then open "$url/"; fi
if [ -n "$owner" ]; then wait "$owner"; fi
