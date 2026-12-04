#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
.venv/bin/python -m flask --app apps/flask/app run --debug --host 127.0.0.1 --port 8002
