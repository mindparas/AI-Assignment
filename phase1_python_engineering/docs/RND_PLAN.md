# R&D plan and technical decisions — Phases 1 and 2

## Scope and priorities

| Work item | Priority | Estimated effort | Acceptance evidence |
|---|---|---:|---|
| Python project setup, Git workflow, VS Code, terminal, SSH | P0 | 0.5 day | Setup guide, ignore rules, VS Code recommendations, SSH checklist |
| Pydantic environment configuration and logging | P0 | 0.5 day | Dev/staging/prod examples; production debug validation; rotating log handler |
| Universal File Processing Engine | P0 | 1 day | CSV/JSON/TXT readers, normalization, JSON/CSV exports, CLI |
| Plugin extension and exception handling | P0 | 0.5 day | External Markdown reader uses entry points; unsupported and invalid inputs are handled |
| Tests and technical documentation | P0 | 0.5 day | Automated tests, engine design, OOP/DI example, completion checklist |
| Framework API-vs-application guide and comparison | P0 | 0.5 day | Guide and comparison table covering all five frameworks |
| Five framework POCs | P0 | 1.5–2 days | Same text-analysis behavior exposed through FastAPI, Flask, Django, Streamlit, and Gradio |
| Docker deployment | P0 | 0.5 day | FastAPI Dockerfile, Compose config, health check, runbook |
| Laptop verification and review | P0 | 0.5–1 day | All five apps launched; Docker image built and tested; screenshots or terminal logs retained |

**Estimated total:** approximately 5.5–6.5 working days, including local verification. This is a planning estimate, not a measured execution duration. Dependency downloads, Docker setup, and machine-specific issues can change it.

## Technology choices

- **Python:** 3.14 patch line for a current stable interpreter with broad framework compatibility. Python 3.15.2 is available, but this combined bundle uses Django 6.1, whose published package classifiers currently list Python through 3.14.
- **Core file handling:** Python standard library (`csv`, `json`, `pathlib`) to avoid unnecessary dependencies and preserve simple, predictable behavior.
- **Configuration:** Pydantic Settings with explicit `APP_*` environment variables and environment-specific dotenv files.
- **Extension mechanism:** reader protocol + registry + Python package entry points. A new package contributes a reader without editing core engine code.
- **Output contract:** `list[dict[str, Any]]`, with JSON and CSV exporters.
- **Framework POCs:** one deterministic text-analysis use case is reused across all frameworks to isolate differences in routing, UI, validation, and developer workflow.
- **Deployment target:** FastAPI POC in Docker. It is API-first and has generated OpenAPI documentation, making it the simplest of these five for demonstrating a containerized service.

## Definition of done

A source item is considered implemented when code and documentation are present and relevant automated tests pass. A framework or deployment item is fully verified only after the app/container is installed and launched on the target laptop. Record the actual test output, browser checks, and Docker health status before presenting the phase as operationally complete.

## Risks and controls

- Framework dependency installation can be large: use a virtual environment and pinned package versions.
- Third-party readers execute imported Python code: install only trusted plugins.
- In-memory normalization is not intended for huge files: use a streaming design for large/production ingestion workloads.
- The Django and Flask POCs are local demos, not production security templates. Add authentication, rate limiting, secret management, TLS, and deployment hardening before exposing them publicly.
