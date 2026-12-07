# AI Developer Assignment — 8 Phases Complete Suite

This repository contains the complete, modular implementation, testing suites, and documentation for the **8-Phase AI Developer Assignment**, with each phase organized in its own dedicated directory.

---

## Repository Structure

```
.
├── 8-Phase AI Developer Assignment Plan.docx
├── phase1_python_engineering/           # Phase 1: OOP, DI, Pydantic Config, Universal File Engine
├── phase2_frameworks_deployment/        # Phase 2: FastAPI, Flask, Django, Streamlit, Gradio + Docker
├── phase3_classical_ml_nlp/             # Phase 3: Email Priority ML, K-Means Segmentation, Vector Similarity
├── phase4_ai_architecture_llm/          # Phase 4: Multi-Provider LLM Layer (OpenAI & Ollama) + Benchmarks
├── phase5_ai_evaluation/                # Phase 5: 40-Case Golden Dataset, RAGAS/DeepEval, Eval Dashboard
├── phase6_database_rag_chatbots/        # Phase 6: Guarded NL-to-SQL Chat & Cited Documentation RAG
├── phase7_ecommerce_product_search/     # Phase 7: pgvector Search, SHA-256 Delta Ingestion, Hybrid RRF
├── phase8_documentation_review/         # Phase 8: Decision Log, Model Comparison Research, Portfolio
└── mcp_ai_ops_server/                   # MCP Server: Unified Tools, Resources & Prompts over Phase 6 & 7
```

---

## Phase Overview

### [Phase 1: Python Engineering & Architecture](phase1_python_engineering/README.md)
- **OOP & Dependency Injection**: Decoupled protocol-based storage architecture (`examples/oop_dependency_injection.py`).
- **Configuration & Logging**: Pydantic Settings (`development`, `staging`, `production`), rotating loggers, custom exceptions.
- **Universal File Processing Engine**: Normalizes CSV, JSON, and TXT into standard records with `entry_points` plugin extensibility.

### [Phase 2: Frameworks & Deployment](phase2_frameworks_deployment/README.md)
- **5 Working POCs**: Identical deterministic text analyzer implemented across **FastAPI**, **Flask**, **Django**, **Streamlit**, and **Gradio**.
- **Containerization & Docs**: Non-root Docker deployment for FastAPI, `API_VS_APPLICATION.md`, and `FRAMEWORK_COMPARISON.md`.

### [Phase 3: Classical ML, NLP & Mathematics](phase3_classical_ml_nlp/README.md)
- **Email Priority Prediction**: TF-IDF (word + char n-grams) + Logistic Regression evaluated with Macro/Weighted F1 & confusion matrices.
- **Customer Segmentation**: K-Means clustering with Silhouette Score selection ($K=5$, score `0.5756`) and business action mappings.
- **Vector Similarity Demo**: Lexical TF-IDF cosine similarity vs. dense transformer embeddings.

### [Phase 4: AI Architecture & Model Integration](phase4_ai_architecture_llm/README.md)
- **LLM Provider Abstraction**: Uniform `LLMProvider` interface (`OpenAIProvider`, `OllamaProvider`) with `.env` config switching.
- **Telemetry & Benchmarks**: Token counting, latency, and cost logging to `llm_calls.jsonl` with numeric benchmark suite.

### [Phase 5: AI Evaluation & Validation](phase5_ai_evaluation/README.md)
- **Golden Dataset & Pipeline**: 40-case ground-truth dataset evaluating accuracy, precision, F1, relevance, latency, cost, and failure rate.
- **RAGAS, DeepEval & Dashboard**: LLM-as-a-judge adapters and interactive Streamlit evaluation dashboard.

### [Phase 6: Database Chat & Documentation Chatbot](phase6_database_rag_chatbots/README.md)
- **Guarded NL-to-SQL Chat**: `SELECT`-only, single-statement enforcement, table whitelisting, `LIMIT 100`, read-only SQLite, and 3s timeout.
- **Documentation Chatbot (RAG)**: Markdown chunking, retrieval, source citations (`[Sources: ...]`), and `"I don't know based on the available documentation."` fallback.

### [Phase 7: E-Commerce Product Search](phase7_ecommerce_product_search/README.md)
- **PostgreSQL + pgvector**: HNSW cosine index + GIN `tsvector` schema (`sql/init.sql`, `docker-compose.yml`), plus offline `LocalVectorStore`.
- **Idempotent Delta Ingestion & Hybrid Search**: SHA-256 content-hash delta detection (`0` embeddings on unchanged reruns), semantic/keyword/RRF hybrid search, similar-product recommendations, and 12-query relevance evaluation.

### [Phase 8: Documentation, Research & Final Review](phase8_documentation_review/README.md)
- **[DECISION_LOG.md](phase8_documentation_review/DECISION_LOG.md)**: 12 key architecture, database, ML, and security decisions.
- **[MODEL_COMPARISON_RESEARCH.md](phase8_documentation_review/MODEL_COMPARISON_RESEARCH.md)**: 5 LLMs and 3 embedding models compared across Open-Source vs. Hosted deployment.
- **[PORTFOLIO_PRESENTATION.md](phase8_documentation_review/PORTFOLIO_PRESENTATION.md)**: End-to-end architecture, limitations, and business trade-offs.

### [Unified AI Operations MCP Server](mcp_ai_ops_server/README.md)
- **MCP Protocol (`stdio` & `streamable-http`)**: Exposes Phase 6 (`query_business_db`, `search_documentation`, `db://schema`, `docs://catalog`) and Phase 7 (`search_products`, `similar_products`, `catalog://stats`) plus `support_triage_prompt` to any MCP-compatible AI client (`5 passed` in `pytest`).
