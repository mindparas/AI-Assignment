# Phase 7: Code Explanation & Architecture

## Overview
This directory implements **Phase 7 (E-Commerce Product Search)**: an idempotent, content-hash-driven product catalog ingestion pipeline and multi-mode search engine (semantic, keyword, hybrid RRF, and similar-product recommendations) designed for **PostgreSQL + pgvector** with a zero-dependency **LocalVectorStore** fallback.

---

## Key Components

1. **Content-Hash Delta Detection (`src/ecommerce_search/hashing.py`, `ingestion.py`)**
   - `compute_product_hash()` serializes canonicalized product fields (`title`, `description`, `category`, `brand`, `price`, `in_stock`, sorted `tags`, sorted `attributes`) into SHA-256.
   - `DailyIngestionPipeline.ingest_products()` compares incoming hashes against stored hashes:
     - **New**: inserts and computes embedding.
     - **Updated**: recomputes embedding and updates row.
     - **Unchanged**: skips embedding computation (`0` embedding calls).
     - **Deleted**: removes stale products and their embeddings.
   - Rerunning an identical feed is 100% idempotent (`embeddings_computed = 0`).

2. **PostgreSQL + pgvector & Storage Abstraction (`sql/init.sql`, `src/ecommerce_search/store.py`)**
   - `sql/init.sql` enables `vector`, creates `products` with `embedding vector(384)` (HNSW cosine index) and `search_tsv tsvector` (GIN index), plus `ingestion_runs`.
   - `PgVectorStore` executes native `<=>` cosine distance and `ts_rank_cd` full-text queries.
   - `LocalVectorStore` mirrors the exact same `VectorStore` protocol using SQLite + NumPy for offline CI/testing.

3. **Hybrid Search & Recommendations (`src/ecommerce_search/search.py`)**
   - `semantic_search()`: embeds query and ranks by cosine similarity.
   - `keyword_search()`: ranks by field-weighted full-text relevance.
   - `hybrid_search()`: fuses semantic and keyword rankings via **Reciprocal Rank Fusion (RRF)** with metadata filtering (`category`, `min_price`, `max_price`, `in_stock_only`).
   - `similar_products()`: fetches a product's stored embedding and returns nearest neighbors excluding itself.

4. **Search Quality Evaluation (`src/ecommerce_search/evaluator.py`, `data/relevance_set.jsonl`)**
   - Evaluates `keyword`, `semantic`, and `hybrid` modes across 12 labeled queries using **Precision@K**, **Recall@K**, **MRR**, and **NDCG@K**.
