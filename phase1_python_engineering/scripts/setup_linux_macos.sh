#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install -e '.[all-frameworks,dev]'
python -m pytest -q
printf '\nSetup complete. Run one of the apps using the commands in README.md.\n'
