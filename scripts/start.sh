#!/usr/bin/env bash
set -eu
cd "$(dirname "$0")/.."
test -x .venv/bin/python || { echo "Run bash scripts/install.sh first"; exit 1; }
echo "Open http://localhost:${PORT:-8000} on the laptop"
exec .venv/bin/python -m uvicorn app:app --host 0.0.0.0 --port "${PORT:-8000}" --no-proxy-headers --no-access-log
