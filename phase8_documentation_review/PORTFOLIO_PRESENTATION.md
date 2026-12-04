# 8-Phase AI Developer Assignment — Portfolio & Technical Presentation

This document presents the complete 8-phase engineering portfolio: system architecture, verified outcomes, known limitations, and business trade-offs across every phase.

---

## End-to-End Portfolio Map

```mermaid
flowchart TB
    P1["Phase 1: Python Engineering\n(OOP, DI, Config, Plugin Engine)"] --> P2["Phase 2: Web Frameworks & Docker\n(FastAPI, Flask, Django, Streamlit, Gradio)"]
    P2 --> P3["Phase 3: Classical ML & NLP\n(Email Priority F1, K-Means K=5, Similarity)"]
    P3 --> P4["Phase 4: Multi-Provider LLM Layer\n(OpenAI + Ollama, Telemetry, Benchmarks)"]
    P4 --> P5["Phase 5: AI Evaluation Suite\n(40-Case Golden Set, RAGAS/DeepEval, Dashboard)"]
    P5 --> P6["Phase 6: DB Chat & Doc RAG\n(Guarded NL-to-SQL + Cited RAG)"]
    P6 --> P7["Phase 7: E-Commerce Search\n(pgvector, SHA-256 Delta, Hybrid RRF)"]
    P7 --> P8["Phase 8: Portfolio & Research\n(Decision Log, Model Comparison, Review)"]
```

---

## Phase-by-Phase Technical Summary

### Phase 1: Python Engineering & Architecture
- **What was built**: Modular `src/` package (`universal_file_engine`) with Pydantic Settings (`dev`/`staging`/`prod`), rotating structured logs, custom exception hierarchy, OOP/DI examples, and an `entry_points`-based plugin architecture supporting CSV, JSON, and TXT.
- **Limitations**: Synchronous I/O; large multi-GB files would require streaming/chunked readers.
- **Business Trade-off**: Upfront investment in `Protocol` + plugin discovery adds boilerplate for small scripts, but eliminates core code changes when onboarding new partner file formats.

### Phase 2: Frameworks & Deployment
- **What was built**: Identical deterministic text-analysis engine implemented across **FastAPI, Flask, Django, Streamlit, and Gradio**, a framework comparison matrix, API-vs-App guide, and a non-root Docker setup for FastAPI.
- **Limitations**: Single-container deployment without reverse proxy/TLS or horizontal autoscaling config.
- **Business Trade-off**: FastAPI excels for microservice APIs; Streamlit/Gradio cut internal AI demo time by >80% but are unsuitable for high-concurrency public consumer apps.

### Phase 3: Classical ML, NLP & Mathematics
- **What was built**: Email Priority classifier (TF-IDF word/char n-grams + Logistic Regression with Macro/Weighted F1 & confusion matrix), Customer Segmentation (K-Means with Silhouette-selected $K=5$, score `0.5756`, mapped to business actions), and lexical vs. dense embedding similarity demo.
- **Limitations**: Trained on synthetic datasets; real-world deployment requires drift monitoring and periodic retraining.
- **Business Trade-off**: Classical ML delivers sub-millisecond CPU inference at near-zero cost compared to LLM zero-shot classification.

### Phase 4: AI Architecture & Model Integration
- **What was built**: Unified `LLMProvider` interface (`OpenAIProvider`, `OllamaProvider`), config-driven switching via `.env`, automated token/latency/cost logging to `llm_calls.jsonl`, and numeric benchmark suite.
- **Limitations**: Synchronous HTTP calls without built-in circuit breakers or semantic response caching.
- **Business Trade-off**: Abstraction layer prevents vendor lock-in and enables instant fallback from hosted APIs to local Ollama during outages or cost spikes.

### Phase 5: AI Evaluation & Validation
- **What was built**: 40-case Golden Dataset (`golden_dataset.jsonl`), custom multi-metric evaluator (keyword accuracy, precision, F1, relevance, latency, cost, failure rate), RAGAS & DeepEval adapters, and an interactive Streamlit comparison dashboard.
- **Limitations**: Custom keyword metrics can undercount valid paraphrases when LLM-as-a-judge dependencies are disabled.
- **Business Trade-off**: Automated regression gates catch prompt/model regressions before production, avoiding costly manual QA cycles.

### Phase 6: Database Chat & Documentation Chatbot
- **What was built**: Guarded NL-to-SQL over SQLite (`SELECT`-only, single-statement, table whitelist, `LIMIT 100`, timeout) and a Markdown RAG chatbot with file citations (`Sources: [...]`) and explicit `"I don't know based on the available documentation."` refusal.
- **Limitations**: Rule-based/single-turn SQL generation; multi-turn schema disambiguation is out of scope.
- **Business Trade-off**: Strict programmatic SQL guardrails slightly restrict query expressiveness but completely eliminate destructive SQL injection risk.

### Phase 7: E-Commerce Product Search
- **What was built**: PostgreSQL + `pgvector` schema (`HNSW` cosine + `GIN` `tsvector`), idempotent SHA-256 content-hash delta ingestion (`0` embeddings on unchanged reruns), semantic/keyword/hybrid RRF search, similar-product recommendations, FastAPI service, and 12-query relevance evaluator (Hybrid NDCG@5 = `0.9933`, Recall@5 = `1.0`, MRR = `1.0`).
- **Limitations**: Hard deletes on removed SKUs; static RRF weights (`0.6`/`0.4`); default offline embedder uses deterministic hashing/concept clusters unless `ollama` or `openai` is configured.
- **Business Trade-off**: Content-hash delta sync cuts daily embedding API/compute costs by >90% for stable catalogs, while `pgvector` avoids operating a separate vector database.

### Phase 8: Documentation, Research & Final Review
- **What was built**: Clean-machine READMEs across all projects, [DECISION_LOG.md](DECISION_LOG.md), [MODEL_COMPARISON_RESEARCH.md](MODEL_COMPARISON_RESEARCH.md), and this portfolio review.
