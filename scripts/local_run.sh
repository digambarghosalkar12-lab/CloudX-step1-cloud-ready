#!/usr/bin/env bash
set -euo pipefail

python_bin="${PYTHON_BIN:-python3.12}"
command -v "$python_bin" >/dev/null || { echo "Install Python 3.12 or set PYTHON_BIN."; exit 1; }
"$python_bin" -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

export MODEL_PROVIDER="${MODEL_PROVIDER:-ollama}"
export MODEL_ENDPOINT="${MODEL_ENDPOINT:-http://127.0.0.1:11434}"
export MODEL_NAME="${MODEL_NAME:-cloudx-interpreter}"
export CLOUDX_ADMIN_TOKEN="${CLOUDX_ADMIN_TOKEN:-change-this-local-token}"

uvicorn src.main:app --host 127.0.0.1 --port 8000
