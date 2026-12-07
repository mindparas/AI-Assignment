-- Enable pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;

-- Products catalog with dense embedding vector and generated tsvector for hybrid search
CREATE TABLE IF NOT EXISTS products (
    product_id   TEXT PRIMARY KEY,
    title        TEXT NOT NULL,
    description  TEXT NOT NULL,
    category     TEXT NOT NULL,
    brand        TEXT NOT NULL,
    price        NUMERIC(10, 2) NOT NULL CHECK (price >= 0),
    in_stock     BOOLEAN NOT NULL DEFAULT TRUE,
    tags         JSONB NOT NULL DEFAULT '[]'::jsonb,
    attributes   JSONB NOT NULL DEFAULT '{}'::jsonb,
    content_hash CHAR(64) NOT NULL,
    embedding    vector(1024) NOT NULL,
    search_tsv   tsvector GENERATED ALWAYS AS (
        setweight(to_tsvector('english', coalesce(title, '')), 'A') ||
        setweight(to_tsvector('english', coalesce(brand, '') || ' ' || coalesce(category, '')), 'B') ||
        setweight(to_tsvector('english', coalesce(description, '')), 'C')
    ) STORED,
    created_at   TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at   TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- HNSW cosine index for fast semantic nearest-neighbor search
CREATE INDEX IF NOT EXISTS idx_products_embedding_hnsw
    ON products USING hnsw (embedding vector_cosine_ops)
    WITH (m = 16, ef_construction = 64);

-- GIN index for fast PostgreSQL full-text keyword search
CREATE INDEX IF NOT EXISTS idx_products_search_tsv
    ON products USING gin (search_tsv);

-- B-tree index for common metadata filters
CREATE INDEX IF NOT EXISTS idx_products_category_price
    ON products (category, price, in_stock);

-- Audit log for idempotent daily ingestion runs
CREATE TABLE IF NOT EXISTS ingestion_runs (
    run_id              SERIAL PRIMARY KEY,
    started_at          TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    feed_source         TEXT NOT NULL,
    total_in_feed       INTEGER NOT NULL,
    inserted            INTEGER NOT NULL,
    updated             INTEGER NOT NULL,
    unchanged           INTEGER NOT NULL,
    deleted             INTEGER NOT NULL,
    embeddings_computed INTEGER NOT NULL,
    duration_ms         DOUBLE PRECISION NOT NULL
);
