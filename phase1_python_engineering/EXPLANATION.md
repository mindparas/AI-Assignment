# Phase 1 & Phase 2: Code Explanation & Architecture

## Overview
This repository implements all tasks required for **Phase 1 (Python Engineering and Architecture)** and **Phase 2 (Frameworks and Deployment)** of the AI Developer Assignment.

---

## Phase 1: Python Engineering and Architecture

### 1. Object-Oriented Programming (OOP) & Dependency Injection (DI)
- **File**: `examples/oop_dependency_injection.py`
- **What the code does**:
  - Defines an abstract `MessageStore` protocol (interface) specifying a `save(message: str) -> None` contract.
  - Implements `InMemoryMessageStore` as a concrete storage backend.
  - Implements `NotificationService`, demonstrating OOP encapsulation and Dependency Injection: the storage backend is passed into `__init__(store: MessageStore)` from the outside rather than hardcoded inside the service.
  - Demonstrates loose coupling, testability, and adherence to the Inversion of Control principle.

### 2. Configuration Management with Pydantic & Pydantic-Settings
- **File**: `src/universal_file_engine/config.py`
- **What the code does**:
  - Uses `pydantic_settings.BaseSettings` and `pydantic.Field` to load and validate environment variables with strict typing.
  - Supports three environments: `development`, `staging`, and `production` via `APP_ENV`.
  - Implements safety rules (e.g., `APP_DEBUG=true` is forbidden in staging and production).
  - Validates constraints such as `APP_MAX_FILE_SIZE_MB` and configures output directory paths dynamically.

### 3. Structured Logging & Custom Exception Hierarchy
- **Files**: `src/universal_file_engine/logging_config.py`, `src/universal_file_engine/exceptions.py`
- **What the code does**:
  - `logging_config.py`: Initializes centralized console and rotating file logging (`logs/application.log`) with formatted timestamps, log levels, and logger names.
  - `exceptions.py`: Defines a clean custom exception hierarchy rooted at `FileEngineError`, including `UnsupportedFileTypeError`, `FileReadError`, `FileValidationError`, and `ExportError`.

### 4. Universal File Processing Engine
- **Files**: `src/universal_file_engine/engine.py`, `src/universal_file_engine/models.py`, `src/universal_file_engine/transform.py`, `src/universal_file_engine/exporters.py`, `src/universal_file_engine/readers/`
- **What the code does**:
  - **Core Contract**: Normalizes disparate inputs into a standard in-memory representation (`list[dict[str, Any]]`).
  - **Readers**: Built-in readers for `CSV` (`csv_reader.py`), `JSON` (`json_reader.py`), and `TXT` (`txt_reader.py`).
  - **Open-Closed Principle & Plugin Extensibility**: Reader registry discovers built-in readers and dynamically discovers third-party reader plugins via Python `entry_points` (`universal_file_engine.readers`). A new file type (e.g. Markdown in `examples/plugins/markdown_plugin`) can be installed and processed without altering the core engine codebase.
  - **Data Transformation**: `transform.py` cleanses records by recursively trimming surrounding whitespace from strings while preserving datatypes.
  - **Exporters**: `exporters.py` writes standard normalized outputs into either JSON or CSV format.
  - **CLI**: `src/universal_file_engine/cli.py` provides a command-line interface to execute the engine.

---

## Phase 2: Frameworks and Deployment

Each framework POC exposes the deterministic text analysis logic from `src/universal_file_engine/text_analysis.py` (word counts, character counts, sentences, top word frequencies), allowing a fair, apples-to-apples comparison between frameworks.

### 1. FastAPI POC
- **File**: `apps/fastapi/app.py`
- **What the code does**:
  - Implements an asynchronous REST API using `FastAPI` and Pydantic validation.
  - Endpoints: `GET /health` (health check), `GET /` (metadata & documentation link), and `POST /analyze` (validates JSON payload length with `AnalyzeRequest` and returns text statistics).
  - Automatically generates interactive OpenAPI/Swagger docs at `/docs`.

### 2. Flask POC
- **File**: `apps/flask/app.py`
- **What the code does**:
  - Implements a WSGI lightweight web application using Flask.
  - Endpoints: `GET /` (renders an HTML input form with Jinja2), `POST /analyze` (handles browser form submission), and `POST /api/analyze` (serves JSON API clients).
  - Demonstrates classic WSGI microframework patterns for both server-rendered HTML and JSON APIs.

### 3. Django POC
- **Folder**: `apps/django_poc/`
- **What the code does**:
  - Implements an enterprise full-stack MVC/MVT architecture with Django.
  - Configured via `config/settings.py` and `config/urls.py`.
  - App `analyzer` (`views.py`, `templates/analyzer/home.html`, `templates/analyzer/result.html`) processes form submissions and renders analyzed text metrics with template inheritance.

### 4. Streamlit POC
- **File**: `apps/streamlit/app.py`
- **What the code does**:
  - Implements a reactive data app using Streamlit.
  - Features an interactive multi-line text area, 3 metric display cards (Words, Characters, Sentences), and an expandable JSON viewer for data science / quick analytical dashboards.

### 5. Gradio POC
- **File**: `apps/gradio/app.py`
- **What the code does**:
  - Wraps the text analysis function in a `gr.Interface` with `gr.Textbox` input and `gr.JSON` output.
  - Tailored for rapid ML model demos, prototype sharing, and interactive testing.

### 6. Containerization & Documentation
- **Files**: `deploy/fastapi/Dockerfile`, `docker-compose.yml`, `docs/`
- **What the code does**:
  - `Dockerfile`: Multi-stage, non-root user container image for production-ready deployment of the FastAPI POC.
  - `docs/API_VS_APPLICATION.md`: 1-page guide distinguishing APIs from full applications.
  - `docs/FRAMEWORK_COMPARISON.md`: Comparative trade-off matrix covering FastAPI, Flask, Django, Streamlit, and Gradio across performance, learning curve, and use cases.
