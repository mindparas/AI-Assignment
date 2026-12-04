# Phase 7: E-Commerce Product Search & Recommendations

A production-structured e-commerce product search and recommendation engine powered by **PostgreSQL + pgvector**, **content-hash delta ingestion**, and **Reciprocal Rank Fusion (RRF) hybrid search**.

---

## Architecture Overview

```mermaid
flowchart LR
    Feed["Daily Catalog Feed (JSON)"] --> Hasher["SHA-256 Content-Hash Detector"]
    Store[("PostgreSQL + pgvector\n(or Local SQLite Fallback)")] -->|Existing Hashes| Hasher
    Hasher -->|New / Updated| Embedder["Embedding Provider\n(Deterministic / Ollama / OpenAI)"]
    Hasher -->|Deleted| Store
    Embedder -->|384-d Vector| Store
    Hasher -->|Unchanged| Skip["Skip Embedding (0 cost)"]

    Query["Query / Product ID"] --> Engine["ProductSearchEngine"]
    Engine -->|Cosine <=>| Store
    Engine -->|tsvector GIN| Store
    Engine -->|RRF Fusion| Results["Ranked Results + Scores"]
```

See [docs/architecture.md](docs/architecture.md) for the full schema, hashing, and RRF design.

---

## Clean-Machine Setup

### 1. Create Virtual Environment & Install Dependencies
```bash
cd phase7_ecommerce_product_search
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

### 2. (Optional) Start PostgreSQL + pgvector via Docker
```bash
docker compose up -d
```
Then set in `.env`:
```env
STORAGE_BACKEND=pgvector
DATABASE_URL=postgresql://ecommerce:ecommerce_pass@localhost:5432/ecommerce_search
```
*(By default, `.env.example` uses `STORAGE_BACKEND=local` backed by SQLite + NumPy so the project runs out-of-the-box without Docker.)*

---

## Usage

### 1. Idempotent Daily Ingestion
```bash
PYTHONPATH=src python -m ecommerce_search.cli ingest data/catalog_v1.json
# Rerun with same file -> embeddings_computed: 0
PYTHONPATH=src python -m ecommerce_search.cli ingest data/catalog_v1.json
# Apply delta feed -> embeds only 2 new + 2 updated, removes 2 deleted
PYTHONPATH=src python -m ecommerce_search.cli ingest data/catalog_v2_delta.json
```

### 2. Search & Similar-Product Recommendations
```bash
PYTHONPATH=src python -m ecommerce_search.cli search "noise blocking headphones for flights" --mode hybrid --top-k 5
PYTHONPATH=src python -m ecommerce_search.cli search "VoltCore 65W GaN" --mode keyword --top-k 3
PYTHONPATH=src python -m ecommerce_search.cli similar SKU-1001 --top-k 3 --same-category
```

### 3. Relevance Evaluation
```bash
PYTHONPATH=src python -m ecommerce_search.cli evaluate data/relevance_set.jsonl --k 5
```

### 4. FastAPI Service
```bash
PYTHONPATH=src uvicorn ecommerce_search.api:app --reload --port 8007
```
Endpoints: `GET /health`, `POST /ingest`, `GET /search`, `GET /products/{product_id}/similar`.

### 5. Run Automated Tests
```bash
PYTHONPATH=src pytest -v
```

---

## Limitations
1. **Default Offline Embedder**: `DeterministicEmbedder` uses token/trigram hashing + domain concept clusters for zero-dependency reproducibility. Switching `EMBEDDING_PROVIDER=ollama` or `openai` yields stronger generalization on unseen synonyms.
2. **Hard Deletes**: Deleted catalog items are removed from `products`; production systems with order-history foreign keys should prefer soft deletes (`is_active = FALSE`).
3. **Static Fusion Weights**: RRF weights (`0.6` semantic / `0.4` keyword) are static rather than dynamically tuned per query type.
