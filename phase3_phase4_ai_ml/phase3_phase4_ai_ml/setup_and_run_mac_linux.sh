#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

if command -v python3.14 >/dev/null 2>&1; then
  PYTHON_BIN="${PYTHON_BIN:-python3.14}"
elif command -v python3.13 >/dev/null 2>&1; then
  PYTHON_BIN="${PYTHON_BIN:-python3.13}"
else
  PYTHON_BIN="${PYTHON_BIN:-python3}"
fi

"$PYTHON_BIN" -c 'import sys; assert (3, 13) <= sys.version_info[:2] < (3, 15), "Use Python 3.13 or 3.14 for this project."'
"$PYTHON_BIN" -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e .
[ -f .env ] || cp .env.example .env
python -m learning_lab.cli run-all
printf '\nTo enable transformer embeddings, install/start Ollama and run: ollama pull embeddinggemma-2:270m\n'
printf 'To run Phase 4: configure .env, then run python -m learning_lab.cli llm-benchmark\n'
