#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
.venv/bin/python -m uvicorn --app-dir apps/fastapi app:app --reload --host 127.0.0.1 --port 8001
