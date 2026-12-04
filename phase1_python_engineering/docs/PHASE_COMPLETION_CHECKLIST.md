# Phase completion checklist

## Phase 1 — Python Engineering and Architecture

- [x] Modular `src/` package with a CLI entry point.
- [x] Pydantic settings for development, staging, and production.
- [x] Console and rotating file logging.
- [x] Domain-specific exception handling and file size limit.
- [x] CSV, JSON, and TXT readers; JSON and CSV exporters.
- [x] Plugin registry and example external Markdown reader.
- [x] OOP and constructor-based dependency-injection example.
- [x] Automated tests for configuration, processing, exports, and extension points.
- [ ] User's own VS Code, AI coding tools, Git, terminal, and SSH setup walkthrough (environment-specific; follow the docs).

## Phase 2 — Frameworks and Deployment

- [x] FastAPI POC.
- [x] Flask POC.
- [x] Django POC.
- [x] Streamlit POC.
- [x] Gradio POC.
- [x] API vs complete application guide.
- [x] Five-framework comparison table.
- [x] Dockerfile, Compose file, and deployment guide for FastAPI.
- [ ] Build and launch each POC on the user's laptop and verify in a browser (requires local dependency installation).
- [ ] Build and run the Docker container on the user's laptop (requires Docker Desktop/Engine).

## Validation distinction

Source code and automated core tests are included. Framework launch tests and Docker image build must be executed on a machine with the framework dependencies and Docker available; these are not claimed as run by the package generator.
