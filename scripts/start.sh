#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
if [ ! -d .venv ]; then python3 -m venv .venv; fi
. .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
mkdir -p "$HOME/Downloads/LocalBridge"
echo "Starting LocalBridge on http://0.0.0.0:8000"
echo "Connect both devices to the same trusted Wi-Fi/hotspot."
exec uvicorn app:app --host 0.0.0.0 --port 8000
