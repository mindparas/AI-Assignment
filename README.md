# AI Developer Assignment — 8 Phases Complete Suite

This repository contains the complete implementation, testing suites, and documentation for the **8-Phase AI Developer Assignment**.

All tasks have been executed, tested, verified, and documented with dedicated virtual environments and test pipelines.

---

## Repository Structure

```
.
├── 8-Phase AI Developer Assignment Plan.docx
├── phase1_phase2_python_engineering/
│   ├── EXPLANATION.md                       # Crisp architectural and code explanation for Phase 1 & 2
│   └── phase1_phase2_python_engineering/
│       ├── apps/                             # 5 Framework POCs: FastAPI, Flask, Django, Streamlit, Gradio
│       ├── deploy/                           # Docker deployment configuration for FastAPI
│       ├── docs/                             # Architecture, comparison, and verification docs
│       ├── examples/                         # OOP & Dependency Injection, sample data, plugin demo
│       ├── src/universal_file_engine/        # Core Universal File Processing Engine & CLI
│       ├── tests/                            # Automated test suite (14 passed)
│       └── README.md                         # Phase 1 & 2 operational guide
│
├── phase3_phase4_ai_ml/
│   ├── EXPLANATION.md                       # Crisp architectural and code explanation for Phase 3 & 4
│   └── phase3_phase4_ai_ml/
│       ├── data/                             # Synthetic datasets for emails, customers, LLM benchmarks
│       ├── outputs/                          # Generated evaluation matrices, plots, and models
│       ├── src/learning_lab/                 # ML pipelines (Email Priority, K-Means) & LLM multi-provider
│       ├── tests/                            # Automated test suite (4 passed)
│       └── README.md                         # Phase 3 & 4 operational guide
│
├── phase5_phase6_ai_suite/
│   ├── EXPLANATION.md                       # Crisp architectural and code explanation for Phase 5 & 6
│   └── phase5_phase6_ai_suite/
│       ├── app.py                            # Unified interactive Streamlit evaluation dashboard
│       ├── cli.py                            # Headless evaluation CLI
│       ├── data/                             # 40-case Golden dataset, SQLite database, documentation docs
│       ├── outputs/                          # Detailed JSON/CSV evaluation run records
│       ├── src/phase56/                      # Multi-metric evaluation, safe NL-to-SQL, RAG chatbot
│       ├── tests/                            # Automated test suite (18 passed)
│       └── README.md                         # Phase 5 & 6 operational guide
│
├── phase7_ecommerce_product_search/
│   ├── EXPLANATION.md                       # Crisp architectural and code explanation for Phase 7
│   ├── README.md                            # Clean-machine setup, CLI/API usage, and limitations
│   ├── docker-compose.yml                   # PostgreSQL + pgvector container setup
│   ├── sql/init.sql                         # pgvector HNSW + GIN tsvector schema
│   ├── docs/architecture.md                 # System design, hashing, and RRF hybrid search spec
│   ├── data/                                # Catalog v1, delta v2, and 12-query relevance set
│   ├── src/ecommerce_search/                # Ingestion, pgvector/local store, search, evaluator, API
│   └── tests/                               # Automated test suite (7 passed)
│
└── phase8_documentation_review/
    ├── README.md                            # Phase 8 index
    ├── DECISION_LOG.md                      # 12 key engineering & model decisions across Phases 1–8
    ├── MODEL_COMPARISON_RESEARCH.md         # 5 LLMs + 3 embeddings: Open-Source vs. Hosted analysis
    └── PORTFOLIO_PRESENTATION.md            # End-to-end architecture, limitations, and trade-offs
```

---

## Phase Overview

### [Phase 1: Python Engineering & Architecture](phase1_phase2_python_engineering/EXPLANATION.md#phase-1-python-engineering-and-architecture)
- **OOP & Dependency Injection**: Decoupled protocol-based storage architecture (`examples/oop_dependency_injection.py`).
- **Configuration & Logging**: Pydantic Settings environment validation (`dev`, `staging`, `prod`), structured rotating loggers, custom exception hierarchy.
- **Universal File Processing Engine**: Normalizes CSV, JSON, and TXT files into standard records, cleanses data, and supports third-party reader plugins via Python `entry_points` without altering core engine code.

### [Phase 2: Frameworks & Deployment](phase1_phase2_python_engineering/EXPLANATION.md#phase-2-frameworks-and-deployment)
- **5 Working POCs**: Identical deterministic text analysis engine implemented across:
  - **FastAPI**: Asynchronous REST API with OpenAPI documentation at `/docs`.
  - **Flask**: Microframework supporting both HTML form UI and JSON REST routes.
  - **Django**: Full-stack MVC/MVT architecture with template rendering.
  - **Streamlit**: Interactive dashboard with reactive metric cards.
  - **Gradio**: ML-demo component interface.
- **Containerization**: Production-ready non-root Docker deployment for FastAPI.
- **Documentation**: Comprehensive framework comparison matrix and API vs. Application trade-off analysis.

### [Phase 3: Classical ML, NLP & Mathematics](phase3_phase4_ai_ml/EXPLANATION.md#phase-3-classical-ml-nlp-and-mathematics)
- **Email Priority Prediction**: High/Medium/Low priority classification using TF-IDF word/sub-word character n-grams and Logistic Regression, evaluated with Macro/Weighted F1 and confusion matrices.
- **Customer Segmentation**: K-Means clustering with automated $K$-selection via Silhouette Score analysis ($K=5$, score $0.5756$) and business action mappings (Champions, High-potential spenders, High-value at risk, etc.).
- **Vector Similarity Demo**: Lexical TF-IDF cosine similarity compared against semantic dense embeddings (Ollama / Sentence Transformers).

### [Phase 4: AI Architecture & Model Integration](phase3_phase4_ai_ml/EXPLANATION.md#phase-4-ai-architecture-and-model-integration)
- **LLM Provider Abstraction**: Uniform `LLMProvider` interface and standard `GenerationResult` schema.
- **Multi-Provider Support**: Hosted provider (`OpenAIProvider`) and local provider (`OllamaProvider`).
- **Configuration Switching**: 100% config-driven provider selection via `.env` (`LLM_PROVIDER=openai|ollama`).
- **Telemetry & Benchmarks**: Automated token counting, latency timing, and cost estimation per call logged to `llm_calls.jsonl`, with automated numeric benchmark suite.

### [Phase 5: AI Evaluation & Validation](phase5_phase6_ai_suite/EXPLANATION.md#phase-5-ai-evaluation-and-validation)
- **Golden Dataset**: Curated 40-case ground-truth dataset with reference answers and required keywords.
- **Custom Evaluation Engine**: Measures keyword recall accuracy, precision, F1, query relevance, latency, cost, and failure rates.
- **RAGAS & DeepEval**: LLM-as-a-judge adapters for answer relevancy, faithfulness, and context grounding.
- **Interactive Dashboard**: Streamlit interface to run benchmarks, inspect results, and compare historical evaluations.

### [Phase 6: Database Chat & Documentation Chatbot](phase5_phase6_ai_suite/EXPLANATION.md#phase-6-database-chat-and-documentation-chatbot)
- **Guarded NL-to-SQL Chat**: Strictly read-only (`SELECT`), single statement enforcement, table whitelisting, automatic `LIMIT 100` injection, and statement timeouts over SQLite business schema.
- **Documentation Chatbot (RAG)**: Chunks markdown policy documents, performs TF-IDF/semantic retrieval, provides file citations (`[Sources: ...]`), and reliably responds with `"I don't know based on the available documentation."` when evidence is missing.

### [Phase 7: E-Commerce Product Search](phase7_ecommerce_product_search/EXPLANATION.md)
- **PostgreSQL + pgvector**: Unified relational, HNSW vector (`vector_cosine_ops`), and GIN `tsvector` full-text schema (`sql/init.sql`, `docker-compose.yml`), with a zero-dependency `LocalVectorStore` fallback.
- **Idempotent Content-Hash Delta Ingestion**: SHA-256 canonical hashing detects new, updated, unchanged, and deleted SKUs; reruns compute `0` redundant embeddings.
- **Hybrid Search & Recommendations**: Semantic, keyword, Reciprocal Rank Fusion (RRF) hybrid search with metadata filters, similar-product recommendations, FastAPI service, and 12-query relevance evaluation (`Precision@5`, `Recall@5`, `MRR`, `NDCG@5`).

### [Phase 8: Documentation, Research & Final Review](phase8_documentation_review/README.md)
- **Decision Log**: [DECISION_LOG.md](phase8_documentation_review/DECISION_LOG.md) documenting 12 architecture, database, ML, and security decisions.
- **Model Research**: [MODEL_COMPARISON_RESEARCH.md](phase8_documentation_review/MODEL_COMPARISON_RESEARCH.md) comparing 5 popular LLMs and 3 embedding models across Open-Source vs. Hosted deployment trade-offs.
- **Portfolio Presentation**: [PORTFOLIO_PRESENTATION.md](phase8_documentation_review/PORTFOLIO_PRESENTATION.md) summarizing architecture, limitations, and business trade-offs for all 8 phases.

---

## Test Verification Summary
All automated tests pass with 100% success rate:
- **Phase 1 & 2 Tests**: 14 passed
- **Phase 3 & 4 Tests**: 4 passed
- **Phase 5 & 6 Tests**: 18 passed
- **Phase 7 Tests**: 7 passed
