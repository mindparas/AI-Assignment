# Complete Setup & Run Guide (All Phases + MCP Server)

Works on **Python 3.10, 3.11, 3.12+** (Ubuntu/Linux & macOS) without brittle `==` version-pin errors.

---

## 1. Prerequisites & Python Installation (Ubuntu / Debian)
Check your current Python version:
```bash
python3 --version   # Needs 3.10 or higher (3.11 / 3.12 recommended)
```

If Python 3, `venv`, or `pip` is missing (or older than 3.10), install Python 3.12 on Ubuntu/Debian:
```bash
sudo apt update && sudo apt install -y software-properties-common
sudo add-apt-repository -y ppa:deadsnakes/ppa
sudo apt update && sudo apt install -y python3.12 python3.12-venv python3.12-dev python3-pip
```
*(If using `python3.12` explicitly, replace `python3 -m venv .venv` below with `python3.12 -m venv .venv`, or link `python` via `sudo apt install -y python-is-python3`.)*

---

## 2. One-Time Setup for Each Phase (Copy & Paste)

Run this from the repository root (`AI-Assignment`) to create `.venv` and install compatible packages for every phase:

```bash
# Phase 1: Python Engineering & File Engine
(cd phase1_python_engineering && python3 -m venv .venv && .venv/bin/pip install -q --upgrade pip && .venv/bin/pip install -q pydantic pydantic-settings python-dotenv pytest)

# Phase 2: 5 Web Frameworks (FastAPI, Flask, Django, Streamlit, Gradio)
(cd phase2_frameworks_deployment && python3 -m venv .venv && .venv/bin/pip install -q --upgrade pip && .venv/bin/pip install -q pydantic pydantic-settings python-dotenv pytest fastapi "uvicorn[standard]" Flask Django streamlit gradio)

# Phase 3: Classical ML, NLP & Web UI
(cd phase3_classical_ml_nlp && python3 -m venv .venv && .venv/bin/pip install -q --upgrade pip && .venv/bin/pip install -q numpy pandas scikit-learn matplotlib python-dotenv joblib fastapi uvicorn pytest)

# Phase 4: Multi-Provider LLM Layer & Web UI
(cd phase4_ai_architecture_llm && cp -n .env.example .env && python3 -m venv .venv && .venv/bin/pip install -q --upgrade pip && .venv/bin/pip install -q openai python-dotenv pandas fastapi uvicorn pytest)

# Phase 5: AI Evaluation Dashboard (with RAGAS, DeepEval, Ollama)
(cd phase5_ai_evaluation && cp -n .env.example .env && python3 -m venv .venv && .venv/bin/pip install -q --upgrade pip && .venv/bin/pip install -q streamlit pytest ragas deepeval openai ollama)

# Phase 6: Database Chat & Documentation RAG
(cd phase6_database_rag_chatbots && cp -n .env.example .env && python3 -m venv .venv && .venv/bin/pip install -q --upgrade pip && .venv/bin/pip install -q streamlit pytest)

# Phase 7: E-Commerce Product Search
(cd phase7_ecommerce_product_search && cp -n .env.example .env && python3 -m venv .venv && .venv/bin/pip install -q --upgrade pip && .venv/bin/pip install -q -r requirements.txt)

# MCP Server + Client + Host + Live Tester Web UI
(cd mcp_ai_ops_server && python3 -m venv .venv && .venv/bin/pip install -q --upgrade pip && .venv/bin/pip install -q -r requirements.txt)
```

*(Optional: For Phase 4 & 5 Ollama LAN server, verify `OLLAMA_BASE_URL=http://192.168.1.195:11434` in `phase4_ai_architecture_llm/.env` and `http://192.168.1.195:11434/v1` in `phase5_ai_evaluation/.env`.)*

---

## 3. Verify Automated Tests (Optional)
```bash
(cd phase1_python_engineering && PYTHONPATH=src .venv/bin/python -m pytest -q)
(cd phase2_frameworks_deployment && PYTHONPATH=src .venv/bin/python -m pytest -q)
(cd phase3_classical_ml_nlp && PYTHONPATH=src .venv/bin/python -m pytest -q)
(cd phase4_ai_architecture_llm && PYTHONPATH=src .venv/bin/python -m pytest -q)
(cd phase5_ai_evaluation && PYTHONPATH=src .venv/bin/python -m pytest -q)
(cd phase6_database_rag_chatbots && PYTHONPATH=src .venv/bin/python -m pytest -q)
(cd phase7_ecommerce_product_search && PYTHONPATH=src .venv/bin/python -m pytest -q)
(cd mcp_ai_ops_server && PYTHONPATH=src .venv/bin/python -m pytest -q)
```

---

## 4. Run All Servers at Once (Copy & Paste)
Run from the repository root (`AI-Assignment`). Press `Ctrl+C` to stop all servers:

```bash
(cd phase2_frameworks_deployment && PYTHONPATH=src .venv/bin/python -m uvicorn --app-dir apps/fastapi app:app --host 127.0.0.1 --port 8001) &
(cd phase2_frameworks_deployment && PYTHONPATH=src .venv/bin/python -m flask --app apps/flask/app run --host 127.0.0.1 --port 8002) &
(cd phase2_frameworks_deployment && PYTHONPATH=src .venv/bin/python apps/django_poc/manage.py migrate --noinput && PYTHONPATH=src .venv/bin/python apps/django_poc/manage.py runserver 127.0.0.1:8004) &
(cd phase2_frameworks_deployment && PYTHONPATH=src .venv/bin/python -m streamlit run apps/streamlit/app.py --server.headless true --server.address 127.0.0.1 --server.port 8501) &
(cd phase2_frameworks_deployment && PYTHONPATH=src .venv/bin/python apps/gradio/app.py) &
(cd phase3_classical_ml_nlp && PYTHONPATH=src .venv/bin/python -m uvicorn app:app --host 127.0.0.1 --port 8003) &
(cd phase4_ai_architecture_llm && PYTHONPATH=src .venv/bin/python -m uvicorn app:app --host 127.0.0.1 --port 8014) &
(cd phase5_ai_evaluation && PYTHONPATH=src .venv/bin/python -m streamlit run app.py --server.headless true --server.address 127.0.0.1 --server.port 8505) &
(cd phase6_database_rag_chatbots && PYTHONPATH=src .venv/bin/python -m streamlit run app.py --server.headless true --server.address 127.0.0.1 --server.port 8506) &
(cd phase7_ecommerce_product_search && PYTHONPATH=src .venv/bin/python -m uvicorn ecommerce_search.api:app --host 127.0.0.1 --port 8007) &
(cd mcp_ai_ops_server && PYTHONPATH=src .venv/bin/python -m uvicorn ai_ops_mcp.web_ui:app --host 127.0.0.1 --port 8009) &
wait
```

---

## 5. URL Guide by Phase

| Phase | Service / Framework | URL | What It Tests |
|---|---|---|---|
| **Phase 1** | CLI & Engine *(no server)* | — | `cd phase1_python_engineering && PYTHONPATH=src .venv/bin/python -m pytest -v` |
| **Phase 2** | FastAPI POC | `http://127.0.0.1:8001/docs` | Text analyzer REST API (Swagger) |
| **Phase 2** | Flask POC | `http://127.0.0.1:8002` | Text analyzer HTML form & JSON route |
| **Phase 2** | Django POC | `http://127.0.0.1:8004` | Full-stack MVT text analyzer |
| **Phase 2** | Streamlit POC | `http://127.0.0.1:8501` | Interactive Streamlit text analyzer |
| **Phase 2** | Gradio POC | `http://127.0.0.1:7860` | Gradio ML-demo text analyzer |
| **Phase 3** | Classical ML & NLP | `http://127.0.0.1:8003` *(API: `/docs`)* | Email Priority, K-Means Segmentation, Vector Similarity |
| **Phase 4** | Multi-Provider LLM | `http://127.0.0.1:8014` *(API: `/docs`)* | OpenAI / Ollama switching & telemetry logs |
| **Phase 5** | AI Evaluation Dashboard | `http://127.0.0.1:8505` | 40-case Golden Set, custom metrics, RAGAS & DeepEval |
| **Phase 6** | DB Chat & Docs RAG | `http://127.0.0.1:8506` | Guarded NL-to-SQL & Cited Policy RAG |
| **Phase 7** | E-Commerce Search | `http://127.0.0.1:8007` *(API: `/docs`)* | Delta ingestion, Semantic/Keyword/Hybrid RRF search, Similar SKUs |
| **Phase 8** | Docs & Review *(no server)* | — | Markdown files in `phase8_documentation_review/` |
| **MCP** | AI Ops MCP Live Tester | `http://127.0.0.1:8009` *(API: `/docs`)* | MCP Host (`qwen3:8b`) ↔ MCP Client (`stdio`) ↔ MCP Server |
