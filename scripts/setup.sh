#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if command -v python3.12 >/dev/null 2>&1; then
  PYTHON="$(command -v python3.12)"
elif command -v brew >/dev/null 2>&1 && brew --prefix python@3.12 >/dev/null 2>&1; then
  PYTHON="$(brew --prefix python@3.12)/bin/python3.12"
else
  echo "Python 3.12 is required. On macOS: brew install python@3.12" >&2
  exit 1
fi
"$PYTHON" --version
"$PYTHON" -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements-experiments.txt
.venv/bin/python -m pip check
.venv/bin/python -m pytest -q
echo "Environment ready. Use .venv/bin/python for experiments."
