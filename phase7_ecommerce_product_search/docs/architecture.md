# Phase 7 Architecture: E-Commerce Product Search & Recommendations

## 1. Problem & Goals
Modern e-commerce search must handle both **exact keyword/SKU queries** (e.g., `"Sony WH-1000XM5"`, `"USB-C 65W charger"`) and **intent/semantic queries** (e.g., `"noise blocking headphones for long flights"`, `"ergonomic desk setup for back pain"`). Additionally, daily catalog updates must be **incremental and idempotent** so unchanged products are never re-embedded unnecessarily.

### Core Requirements
1. **PostgreSQL + pgvector** as the unified relational + vector + full-text store.
2. **Content-Hash Delta Ingestion**: Detect `new`, `updated`, `unchanged`, and `deleted` products; embed only what changed; remove deleted products; safe to rerun.
3. **Three Retrieval Modes**:
   - **Semantic Search**: Dense vector cosine similarity (`pgvector` `<=>`).
   - **Keyword Search**: PostgreSQL Full-Text Search (`tsvector` + `ts_rank_cd`).
   - **Hybrid Search**: Reciprocal Rank Fusion (RRF) combining semantic and keyword rankings, with metadata filters (`category`, `min_price`, `max_price`, `in_stock`).
4. **Similar-Product Recommendations**: Vector nearest-neighbor lookup from a source product's stored embedding.
5. **Search Quality Evaluation**: Offline relevance benchmark computing `Precision@K`, `Recall@K`, `MRR`, and `NDCG@K`.

---

## 2. System Architecture

```mermaid
flowchart LR
    Feed["Daily Catalog Feed (JSON/CSV)"] --> Hasher["Content-Hash Delta Detector (SHA-256)"]
    DB[(PostgreSQL + pgvector)] -->|Existing IDs & Hashes| Hasher
    Hasher -->|New / Updated| Embedder["Embedding Provider (Local Hash/TF-IDF-SVD / Ollama / OpenAI)"]
    Hasher -->|Deleted IDs| DB
    Embedder -->|Vectors| DB
    Hasher -->|Unchanged| Skip["Skip Embedding (0 cost)"]

    Query["User Query / Product ID"] --> SearchEngine["Search & Recommendation Engine"]
    SearchEngine -->|Semantic| DB
    SearchEngine -->|Keyword FTS| DB
    SearchEngine -->|Hybrid RRF Fusion| Results["Ranked Products + Scores"]
```

---

## 3. Database Schema Design (`sql/init.sql`)
- **`products` table**:
  - `product_id TEXT PRIMARY KEY`
  - `title TEXT NOT NULL`, `description TEXT NOT NULL`, `category TEXT NOT NULL`, `brand TEXT NOT NULL`
  - `price NUMERIC(10, 2) NOT NULL`, `in_stock BOOLEAN NOT NULL DEFAULT TRUE`
  - `tags JSONB NOT NULL DEFAULT '[]'`, `attributes JSONB NOT NULL DEFAULT '{}'`
  - `content_hash CHAR(64) NOT NULL` — SHA-256 of canonicalized product payload
  - `embedding vector(384)` — dense embedding vector
  - `search_tsv tsvector GENERATED ALWAYS AS (...) STORED` — weighted full-text search vector (`title` A, `brand`/`category` B, `description` C)
  - `updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()`
- **Indexes**:
  - `idx_products_embedding_hnsw` using `HNSW (embedding vector_cosine_ops)` for fast approximate nearest-neighbor search.
  - `idx_products_search_tsv` using `GIN (search_tsv)` for fast lexical full-text search.
  - `idx_products_category_price` for metadata filtering.
- **`ingestion_runs` table**:
  - Tracks `run_id`, `started_at`, `total_in_feed`, `inserted`, `updated`, `unchanged`, `deleted`, `embeddings_computed`, `duration_ms`.

---

## 4. Content-Hash Delta & Idempotency Design
Each product is serialized into a canonical JSON string (sorted keys, normalized whitespace) over the fields that affect search/display:
`{product_id, title, description, category, brand, price, in_stock, tags, attributes}`.

1. Compute `new_hash = sha256(canonical_json)`.
2. Fetch `{product_id: content_hash}` from the store.
3. Partition into:
   - **Insert**: `product_id` not in DB -> embed & insert.
   - **Update**: `product_id` in DB and `stored_hash != new_hash` -> embed & update.
   - **Unchanged**: `product_id` in DB and `stored_hash == new_hash` -> no-op (0 embeddings computed).
   - **Delete**: `product_id` in DB but absent from feed -> delete row & embedding.
4. **Rerun safety**: Running the same feed twice yields `inserted=0, updated=0, deleted=0, embeddings_computed=0`.

---

## 5. Hybrid Search & Ranking (RRF)
Pure semantic search can miss exact model numbers/SKUs; pure keyword search misses synonyms. We combine both using **Reciprocal Rank Fusion (RRF)**:

$$\text{RRF}(d) = \frac{w_s}{k + \text{rank}_{\text{semantic}}(d)} + \frac{w_k}{k + \text{rank}_{\text{keyword}}(d)}$$

where $k = 60$ (standard dampening constant), $w_s$ and $w_k$ default to `0.6` and `0.4` respectively.

---

## 6. Storage Abstraction & Offline Fallback
- `VectorStore` (Protocol) defines `fetch_hashes`, `upsert_products`, `delete_products`, `semantic_search`, `keyword_search`, `get_product`, `similar_products`, `record_ingestion_run`.
- `PgVectorStore`: Production PostgreSQL + `pgvector` implementation using `psycopg` / `psycopg2` and `pgvector`.
- `LocalVectorStore`: Deterministic in-memory / SQLite-backed implementation implementing identical cosine similarity, lexical BM25-style scoring, and hash tracking so CI/tests run cleanly without requiring a live Docker/PostgreSQL daemon.

---

## 7. Known Limitations
1. **Local Embedding Fallback**: The default zero-dependency `DeterministicEmbedder` uses character/word n-gram hashing + L2 normalization (fast & deterministic, but less semantically rich than neural models like `bge-small-en-v1.5` or `text-embedding-3-small`). Swapping `EMBEDDING_PROVIDER=ollama|openai|sentence_transformers` upgrades semantic recall without changing search or storage code.
2. **Hard Delete vs Soft Delete**: Current delta pipeline hard-deletes removed products; in production with order history foreign keys, a `is_active = FALSE` soft-delete or separate `product_embeddings` table is preferable.
3. **Static RRF Weights**: Weights (`0.6` semantic / `0.4` keyword) are globally configured rather than query-adaptive (e.g., boosting keyword weight for short alphanumeric SKU queries).
