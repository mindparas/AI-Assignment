# Python Engineering Starter — Phase 1 and Phase 2

A ready-to-run learning repository containing a modular file-processing engine and five small framework POCs.

## Quick start (Windows)

1. Install Python **3.12, 3.13, or 3.14**. Python 3.14.10 is the recommended patch release for this bundle.
2. Extract this ZIP file.
3. Double-click **`START_HERE_WINDOWS.bat`**.
4. The script creates `.venv`, installs the pinned dependencies, runs the automated tests, and shows a menu to launch one POC.

The first install requires internet access and may take several minutes because the optional framework dependencies are installed together. For a single framework only, see the individual commands below.

## Quick start (macOS / Linux)

```bash
bash scripts/setup_linux_macos.sh
```

Then launch one of the five apps using the commands below.

## Phase 1 — Universal File Processing Engine

### Supported input and output

- Input: CSV, JSON, and TXT.
- Standard in-memory format: `list[dict[str, Any]]`.
- Output: normalized JSON or CSV.
- Transform: recursively trim surrounding whitespace from string values while preserving numbers and nested data.
- Extensibility: reader registry plus Python package entry points. A new reader can be installed as a plugin without changing the engine.

### Run the CLI

After setup:

```bash
file-engine examples/data/sample.csv output/sample.normalized.json --format json
file-engine examples/data/sample.json output/sample.normalized.csv --format csv
file-engine examples/data/sample.txt output/sample.text.json --format json
```

Omit the output argument to use `APP_OUTPUT_DIR` and generate a `.normalized.json` or `.normalized.csv` output automatically.

Or use the Python API:

```python
from universal_file_engine import FileProcessingEngine

engine = FileProcessingEngine()
result = engine.process("examples/data/sample.csv", "output/sample.json", "json")
print(result.record_count)
print(result.records)
```

### Add a new file type without editing the engine

An example Markdown plugin lives in `examples/plugins/markdown_plugin`.

```bash
python -m pip install -e examples/plugins/markdown_plugin
file-engine examples/data/plugin_demo.md output/plugin_demo.json
```

The plugin registers itself using the `universal_file_engine.readers` entry-point group. The core engine automatically discovers installed entry points at startup. Only install trusted plugins because Python imports execute plugin code in the current process.

### Configuration

Pydantic Settings validates `APP_*` values. Available environments are `development`, `staging`, and `production`.

1. Copy `.env.example` to `.env.development` for a local development file.
2. For staging, copy `config_env.staging.example` to `.env.staging` and set `APP_ENV=staging` in the shell/process environment.
3. For production, copy `config_env.production.example` to `.env.production` and set `APP_ENV=production` in the shell/process environment.

Staging and production reject `APP_DEBUG=true`; the default is safe (`false`) unless the development example explicitly enables it. The engine enforces `APP_MAX_FILE_SIZE_MB`, writes logs to `logs/application.log`, and rotates the log file. Do not commit secret-bearing `.env` files.

## Phase 2 — Five framework POCs

Each POC implements the same deterministic text analyzer, so the framework's interface and workflow can be compared without changing the business logic.

| Framework | Run command (after setup) | Local URL |
|---|---|---|
| FastAPI | `scripts/run_fastapi_windows.bat` or `bash scripts/run_fastapi.sh` | `http://127.0.0.1:8001/docs` |
| Flask | `scripts/run_flask_windows.bat` or `bash scripts/run_flask.sh` | `http://127.0.0.1:8002` |
| Django | `scripts/run_django_windows.bat` or `bash scripts/run_django.sh` | `http://127.0.0.1:8004` |
| Streamlit | `scripts/run_streamlit_windows.bat` or `bash scripts/run_streamlit.sh` | `http://127.0.0.1:8501` |
| Gradio | `scripts/run_gradio_windows.bat` or `bash scripts/run_gradio.sh` | `http://127.0.0.1:7860` |

FastAPI exposes `POST /analyze` with a Pydantic request model. Flask and Django provide a small form and JSON route. Streamlit provides a data-app interface, and Gradio wraps the same Python function in model-demo-style components.

## Docker deployment

Docker Desktop (Windows/macOS) or Docker Engine + Compose (Linux) must be installed and running.

```bash
docker compose up --build
```

Open:

- `http://localhost:8000/health`
- `http://localhost:8000/docs`

To stop:

```bash
docker compose down
```

The deployable POC is FastAPI. The Dockerfile runs a non-root user and includes a health check. Review `docs/DEPLOYMENT.md` before using the example beyond local development.

## Tests

```bash
python -m pytest -q
```

The tests cover configuration validation, CSV/JSON/TXT processing, JSON/CSV exports, invalid inputs, and the reader extension point.

## Documentation

- `docs/API_VS_APPLICATION.md` — concise guide to APIs versus complete applications.
- `docs/FRAMEWORK_COMPARISON.md` — comparison table for all five frameworks.
- `docs/ENGINE_DESIGN.md` — engine architecture, plugin strategy, and limitations.
- `docs/DEVELOPMENT.md` — OOP, dependency injection, Git, terminal, and environment guidance.
- `docs/DEPLOYMENT.md` — Docker deployment instructions.
- `docs/PHASE_COMPLETION_CHECKLIST.md` — implementation and laptop verification checklist.
- `docs/RND_PLAN.md` — priorities, effort estimates, technical decisions, and definitions of done.
- `docs/VERIFICATION_REPORT.md` — checks run during package assembly and laptop checks still required.

## Technology versions

Versions pinned in `pyproject.toml` and the requirements files were checked against release records available on **22 November 2026**. Python 3.14.10 is the recommended interpreter line for this combined bundle: although Python 3.15.2 is available, the published framework metadata for Django 6.1 lists Python classifiers through 3.14. This is a compatibility choice, not a claim that 3.15 is unavailable.

The core framework versions pinned here are FastAPI 0.165.0, Flask 3.1.3, Django 6.1.3, Streamlit 1.67.0, and Gradio 6.32.0. Core configuration packages are Pydantic 2.14.4 and pydantic-settings 2.16.3.

## Scope and honest validation notes

This package includes the source code, scripts, configuration, tests, documentation, and Docker setup. The environment used to assemble the package did not have Flask, Django, or Streamlit installed, and could not perform an online dependency installation or Docker image build. Therefore, core engine tests and source syntax can be validated here, but launching all five UIs and running Docker must be verified on your laptop after dependency installation. The checklist clearly separates completed source work from those machine-specific checks.
