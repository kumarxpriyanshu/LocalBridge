#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
export LOCALBRIDGE_DATA="$tmp"
.venv/bin/python -m pytest -q tests/test_app.py
node --check client.js
node --check extension/popup.js
node tests/worker.test.cjs
