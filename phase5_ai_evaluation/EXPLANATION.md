# Phase 5 & Phase 6: Code Explanation & Architecture

## Overview
This repository contains the complete implementation for **Phase 5 (AI Evaluation and Validation)** and **Phase 6 (Database Chat and Documentation Chatbot)**.

---

## Phase 5: AI Evaluation and Validation

### 1. Golden Dataset Creation
- **File**: `data/golden_dataset.jsonl`
- **What the code does**:
  - Contains **40 curated evaluation cases** spanning business policy, customer support, and SQL scenarios.
  - Each item includes:
    - `id`: Unique test case identifier.
    - `question`: Normalized prompt submitted to each candidate model.
    - `reference_answer`: Ground truth answer for reference.
    - `expected_keywords`: Key facts, numbers, and terminology required in valid responses.
    - `context`: Explicit source text evidence provided for grounded generation.

### 2. Multi-Metric Evaluation Pipeline from Scratch
- **File**: `src/phase56/evaluator.py`
- **What the code does**:
  - Implements an automated benchmarking engine (`run_evaluation()`) that executes identical questions across candidate models/providers.
  - Computes core validation metrics:
    - **Accuracy**: Keyword recall against expected concepts/numbers.
    - **Keyword Precision & F1 Score**: Measures presence and fidelity of expected information.
    - **Relevance**: Jaccard and token overlap between user query and model response.
    - **Latency**: Precise wall-clock execution duration per generation call.
    - **Cost Estimation**: Multiplies token counts by configured model pricing ($ per million tokens).
    - **Failure Rate**: Percentage of network, timeout, or schema errors encountered.
  - Aggregates metrics and persists detailed JSON and CSV run logs in `outputs/`.

### 3. RAGAS & DeepEval Integration
- **File**: `src/phase56/frameworks.py`
- **What the code does**:
  - Provides adapter classes for popular LLM-as-a-judge frameworks when optional dependencies are installed:
    - **RAGAS (`RagasEvaluator`)**: Evaluates context grounding, answer relevance, and reference agreement.
    - **DeepEval (`DeepEvalEvaluator`)**: Evaluates faithfulness and answer relevancy.
  - Designed to seamlessly integrate alongside custom pipeline scores for cross-validation.

### 4. Interactive Streamlit Dashboard
- **File**: `app.py`
- **What the code does**:
  - Multi-tab application providing:
    - **Model Evaluation Tab**: Interactive execution of the 40-case evaluation suite, live progress bars, summary metric tables, and historical run comparisons.
    - **Database Chat Tab**: Live NL-to-SQL interface displaying generated queries, query execution status, and tabular results.
    - **Document Chat Tab**: Live RAG knowledge base search displaying answers, confidence/relevance scores, and file citations.
    - **Golden Dataset Viewer**: In-depth inspection of ground-truth test cases.

---

## Phase 6: Database Chat and Documentation Chatbot

### 1. Relational Database & Seed Data
- **Files**: `src/phase56/database.py`, `data/schema_reference.sql`, `data/sample_business.db`
- **What the code does**:
  - Automatically initializes an SQLite business database containing realistic relational schemas: `customers`, `products`, `orders`, and `support_tickets`.
  - Exposes read-only connection handlers ensuring database integrity.

### 2. Guarded Natural-Language-to-SQL (NL-to-SQL)
- **Files**: `src/phase56/sql_safety.py`, `src/phase56/database_chat.py`
- **What the code does**:
  - **Security First Architecture**:
    - **Read-Only Enforced**: Rejects any non-`SELECT` statement (blocks `INSERT`, `UPDATE`, `DELETE`, `DROP`, `ALTER`, `ATTACH`, `PRAGMA`).
    - **Single Statement Enforcement**: Disallows multiple statements separated by semicolons to prevent SQL injection chaining.
    - **Table Whitelist**: Queries can only reference permitted tables (`customers`, `products`, `orders`, `support_tickets`).
    - **Automatic Row Limits**: Injects or caps `LIMIT 100` onto queries to prevent memory exhaustion.
    - **Query Timeout**: Executes with strict execution timeout limits.
  - **Generation**: Uses rule-based templates for standard business queries and LLM prompts for natural language translation.

### 3. Documentation Chatbot with RAG
- **Files**: `src/phase56/ingestion.py`, `src/phase56/retrieval.py`, `src/phase56/document_chat.py`
- **What the code does**:
  - **Ingestion & Chunking**: Ingests Markdown policy documents from `data/docs/` (expense, leave, remote work, security, customer support), splitting them into structured, traceable chunks.
  - **Retrieval Engine**: Implements lexical TF-IDF retrieval with cosine scoring, with optional dense embedding retriever support.
  - **Citations**: Appends verified source file citations (e.g., `Sources: [expense_policy.md]`) to responses.
  - **Missing Context Defense**: If retrieved chunk similarity falls below the relevance threshold, the chatbot safely returns: `"I don't know based on the available documentation."` instead of hallucinating.
