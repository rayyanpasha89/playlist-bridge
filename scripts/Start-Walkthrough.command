#!/bin/bash
# Double-click on the presentation Mac. No AWS clients or classroom secrets here.
set -eu
umask 077
cd "$(dirname "$0")/.."
case "${1:-}" in ""|--check) ;; *) echo "Use --check for read-only checks."; exit 2;; esac
mode="${1:-start}"
export PB_DAY14_API=http://127.0.0.1:8515 PB_DAY14_UI_PORT=8505
export PB_DEMO_PORT=8501 PB_REVIEW_PORT=8502 STREAMLIT_SERVER_ENABLE_AGENT_API=false
unset PB_DAY14_ORIGIN PB_DAY14_TIMEOUT_MS
owned=""
cleanup_walkthrough() {
    for pid in $owned; do
        if jobs -pr | grep -qx "$pid"; then kill -TERM "$pid"; fi
    done
}
trap cleanup_walkthrough EXIT
trap 'exit 0' INT TERM HUP

healthy_walkthrough() {
    local url="http://127.0.0.1:$1" path="/_stcore/health" expected="ok"
    if [ "$1" = 8515 ]; then
        path="/v1/health"
        expected='{"version":"playlist-bridge/1","ready":true}'
    fi
    [ "$(curl --noproxy '*' -fs --max-time 2 "$url$path")" = "$expected" ]
}

ensure_walkthrough() {
    local port="$1" target="$2" pid tries active
    shift 2
    pid=$(/usr/sbin/lsof -nP -tiTCP:"$port" -sTCP:LISTEN || true)
    if [ -n "$pid" ]; then
        if ! /usr/sbin/lsof -ap "$pid" -d cwd -Fn | grep -Fxq "n$PWD" ||
           ! ps -p "$pid" -o command= | grep -Fq "$target" ||
           ! healthy_walkthrough "$port"; then
            echo "Check the existing process on port $port privately. Left it untouched."
            return 1
        fi
    elif [ "$mode" = --check ] || [ "$#" -eq 0 ]; then
        echo "Not running on port $port."
        return 1
    else
        active=$(ps -axo command= | grep -E '^([^ ]*/)?([Pp]ython[0-9.]*|streamlit) ' | grep -F "$target" || true)
        if [ -n "$active" ] && { [ "$port" = 8515 ] || echo "$active" | grep -Eq -- "--server.port[= ]$port( |$)"; }; then
            echo "A matching process exists. Check port $port privately before relaunching."
            return 1
        fi
        echo "Preparing port $port. Keep this window private."
        "$@" &
        pid=$!
        owned="$owned $pid"
        tries=0
        until healthy_walkthrough "$port"; do
            if ! kill -0 "$pid" 2>/dev/null || [ "$tries" -ge 90 ]; then
                echo "Could not confirm port $port. Use the saved handout."
                return 1
            fi
            tries=$((tries+1))
            sleep 1
        done
    fi
    echo "Ready   http://127.0.0.1:$port"
}

ensure_walkthrough 8515 deployment.day14.api scripts/day14.sh api
ensure_walkthrough 8505 app/day14.py scripts/day14.sh ui
ensure_walkthrough 8502 app/interim.py scripts/interim_review.sh offline
ensure_walkthrough 8501 app/app.py scripts/sprint_demo.sh local
ensure_walkthrough 8504 app/interim.py || echo "Live search is optional. Use the saved review on 8502."
echo "Local health only. No classroom queries. Start with Known songs on port 8505."
if [ -n "$owned" ]; then
    echo "Keep this window open. Control-C stops only the processes launched here."
    wait
fi
