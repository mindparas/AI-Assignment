# Phase 3 & Phase 4: Code Explanation & Architecture

## Overview
This repository contains implementations for **Phase 3 (Classical ML, NLP and Mathematics)** and **Phase 4 (AI Architecture and Model Integration)**.

---

## Phase 3: Classical ML, NLP and Mathematics

### 1. Email Priority Prediction (High, Medium, Low)
- **File**: `src/learning_lab/ml/email_priority.py`
- **What the code does**:
  - **Dataset**: Synthetic support/workplace emails with labels (`High`, `Medium`, `Low`) stored in `data/email_priority.csv`.
  - **Feature Extraction**: Uses `scikit-learn`'s `TfidfVectorizer` combining word n-grams (1 to 2 words) and sub-word character n-grams (3 to 5 chars) to capture urgency tokens (e.g., "urgent", "outage", "asap", "down").
  - **Model**: `LogisticRegression` with balanced class weights.
  - **Evaluation**: Evaluates performance using stratified train/test splits, computing Macro F1, Weighted F1, precision, recall, and generates a confusion matrix visual (`outputs/email_priority/confusion_matrix.png`).
  - **Persistence & Prediction**: Serializes the trained pipeline with `joblib` and exposes `predict_email()` for instant inference on raw email text.

### 2. Customer Segmentation with K-Means
- **File**: `src/learning_lab/ml/customer_segmentation.py`
- **What the code does**:
  - **Dataset**: Customer transaction & behavioral features (`data/customer_data.csv`) including recency, frequency, monetary value, tenure, and support tickets.
  - **Preprocessing**: Scales features using `StandardScaler` to ensure zero mean and unit variance.
  - **K-Selection**: Evaluates K across a range from $K=2$ to $K=8$ using the **Silhouette Score** and **Inertia (Elbow Method)**, programmatically selecting the optimal cluster count $K$.
  - **Business Action Mapping**: Automatically analyzes feature means per cluster to assign actionable business segment titles and strategies:
    - *Champions*: High frequency, high spend → Loyalty rewards, early access.
    - *High-potential spenders*: High order value, lower frequency → Cross-sell bundles.
    - *High-value at risk*: High spenders with long inactivity → Win-back outreach.
    - *Frequent value seekers*: High frequency, moderate spend → Points, promotions.
    - *Dormant / low engagement*: Low activity, low spend → Reactivation campaigns.
  - **Visualization**: Outputs 2D PCA cluster projection (`outputs/customer_segmentation/customer_segments_pca.png`) and silhouette score charts.

### 3. Vector Similarity Demo (TF-IDF vs Embeddings)
- **File**: `src/learning_lab/similarity/demo.py`
- **What the code does**:
  - Compares lexical vector representations (**TF-IDF**) against semantic dense vector representations (**Dense Embeddings**).
  - Uses cosine similarity metric across a corpus of customer service inquiries.
  - Supports local dense embedding retrieval via Ollama API (`embeddinggemma-2:270m`) or local `sentence-transformers` (`all-MiniLM-L6-v2`), with robust fallbacks.
  - Exports similarity score rankings to CSV and JSON (`outputs/similarity_demo/`).

---

## Phase 4: AI Architecture and Model Integration

### 1. Abstract LLM Provider Interface
- **File**: `src/learning_lab/llm/base.py`
- **What the code does**:
  - Defines the `LLMProvider` abstract base class requiring `generate(prompt: str, system_prompt: str | None) -> GenerationResult`.
  - Defines `GenerationResult` dataclass capturing normalized response attributes: provider name, model identifier, generated text, prompt token count, completion token count, total tokens, latency (seconds), and estimated cost ($USD).

### 2. Multi-Provider Implementation (Hosted & Local)
- **File**: `src/learning_lab/llm/providers.py`
- **What the code does**:
  - **Hosted Provider (`OpenAIProvider`)**: Implements OpenAI-compatible client integration (supporting GPT-4o, etc.) via official API clients, tracking token usage and computing costs based on per-million token pricing.
  - **Local Open-Source Provider (`OllamaProvider`)**: Implements native REST calls to a local Ollama server instance (e.g. `qwen3.5:0.8b`), extracting token usage and duration from Ollama's response stream at zero financial cost.

### 3. Configuration-Driven Provider Switching & Telemetry
- **Files**: `src/learning_lab/config.py`, `src/learning_lab/llm/service.py`
- **What the code does**:
  - Provider selection is controlled 100% via environment variables (`LLM_PROVIDER=openai` or `LLM_PROVIDER=ollama`) in `.env` without touching any Python code.
  - Every call automatically logs complete telemetry records (timestamp, prompt SHA-256 hash, latency, tokens, cost) to `logs/llm_calls.jsonl`.

### 4. Benchmark & Model Comparison
- **File**: `src/learning_lab/llm/benchmark.py`
- **What the code does**:
  - Executes a standardized benchmark test suite (`data/llm_benchmark.json`) across configured providers.
  - Extracts final numeric answers using regex matching, computing exact-match accuracy, average latency, total token consumption, and cost per provider.
  - Saves comparison summaries to `outputs/llm_benchmark/`.
