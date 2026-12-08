"""Vector and full-text storage backends (PgVectorStore and LocalVectorStore)."""

import json
import math
import re
import sqlite3
from pathlib import Path
from typing import Protocol

import numpy as np

from ecommerce_search.config import Settings
from ecommerce_search.models import IngestionReport, Product, SearchFilters, SearchResult

TOKEN_RE = re.compile(r"[a-z0-9]+")
STOPWORDS = {
    "a", "an", "the", "and", "or", "for", "of", "to", "in", "on", "with",
    "by", "from", "at", "is", "are", "was", "be", "best", "good", "under", "over",
}


class VectorStore(Protocol):
    """Storage abstraction supporting PostgreSQL+pgvector and local SQLite fallback."""

    def fetch_hashes(self) -> dict[str, str]:
        """Return mapping of product_id -> content_hash for all stored products."""
        ...

    def upsert_products(self, items: list[tuple[Product, str, list[float]]]) -> None:
        """Insert or update products with their content_hash and embedding vector."""
        ...

    def delete_products(self, product_ids: list[str]) -> None:
        """Delete products and their embeddings by product_id."""
        ...

    def get_product(self, product_id: str) -> tuple[Product, list[float]] | None:
        """Fetch a single product and its embedding vector."""
        ...

    def semantic_search(
        self,
        query_embedding: list[float],
        top_k: int = 10,
        filters: SearchFilters | None = None,
    ) -> list[SearchResult]:
        """Return top-K products ranked by cosine similarity."""
        ...

    def keyword_search(
        self,
        query: str,
        top_k: int = 10,
        filters: SearchFilters | None = None,
    ) -> list[SearchResult]:
        """Return top-K products ranked by lexical full-text score."""
        ...

    def record_ingestion_run(self, report: IngestionReport) -> None:
        """Persist ingestion run metrics for auditability."""
        ...

    def count_products(self) -> int:
        """Return total number of stored products."""
        ...


def _matches_filters(product: Product, filters: SearchFilters | None) -> bool:
    if filters is None:
        return True
    if filters.category and product.category.lower() != filters.category.lower():
        return False
    if filters.min_price is not None and product.price < filters.min_price:
        return False
    if filters.max_price is not None and product.price > filters.max_price:
        return False
    if filters.in_stock_only and not product.in_stock:
        return False
    return True


class LocalVectorStore:
    """SQLite + NumPy vector & lexical store for offline/CI execution without Docker."""

    def __init__(self, db_path: str = "data/local_catalog.db") -> None:
        self.db_path = db_path
        if db_path != ":memory:":
            Path(db_path).parent.mkdir(parents=True, exist_ok=True)
        self._conn = sqlite3.connect(db_path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._init_schema()

    def _init_schema(self) -> None:
        with self._conn:
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS products (
                    product_id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    description TEXT NOT NULL,
                    category TEXT NOT NULL,
                    brand TEXT NOT NULL,
                    price REAL NOT NULL,
                    in_stock INTEGER NOT NULL,
                    tags_json TEXT NOT NULL,
                    attributes_json TEXT NOT NULL,
                    content_hash TEXT NOT NULL,
                    embedding_json TEXT NOT NULL
                )
                """
            )
            self._conn.execute(
                """
                CREATE TABLE IF NOT EXISTS ingestion_runs (
                    run_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    started_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    feed_source TEXT NOT NULL,
                    total_in_feed INTEGER NOT NULL,
                    inserted INTEGER NOT NULL,
                    updated INTEGER NOT NULL,
                    unchanged INTEGER NOT NULL,
                    deleted INTEGER NOT NULL,
                    embeddings_computed INTEGER NOT NULL,
                    duration_ms REAL NOT NULL
                )
                """
            )

    def _row_to_product(self, row: sqlite3.Row) -> tuple[Product, list[float]]:
        product = Product(
            product_id=row["product_id"],
            title=row["title"],
            description=row["description"],
            category=row["category"],
            brand=row["brand"],
            price=float(row["price"]),
            in_stock=bool(row["in_stock"]),
            tags=json.loads(row["tags_json"]),
            attributes=json.loads(row["attributes_json"]),
        )
        embedding = json.loads(row["embedding_json"])
        return product, embedding

    def fetch_hashes(self) -> dict[str, str]:
        rows = self._conn.execute("SELECT product_id, content_hash FROM products").fetchall()
        return {row["product_id"]: row["content_hash"] for row in rows}

    def upsert_products(self, items: list[tuple[Product, str, list[float]]]) -> None:
        if not items:
            return
        with self._conn:
            self._conn.executemany(
                """
                INSERT INTO products (
                    product_id, title, description, category, brand,
                    price, in_stock, tags_json, attributes_json,
                    content_hash, embedding_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(product_id) DO UPDATE SET
                    title = excluded.title,
                    description = excluded.description,
                    category = excluded.category,
                    brand = excluded.brand,
                    price = excluded.price,
                    in_stock = excluded.in_stock,
                    tags_json = excluded.tags_json,
                    attributes_json = excluded.attributes_json,
                    content_hash = excluded.content_hash,
                    embedding_json = excluded.embedding_json
                """,
                [
                    (
                        p.product_id,
                        p.title,
                        p.description,
                        p.category,
                        p.brand,
                        float(p.price),
                        1 if p.in_stock else 0,
                        json.dumps(p.tags),
                        json.dumps(p.attributes),
                        content_hash,
                        json.dumps(embedding),
                    )
                    for p, content_hash, embedding in items
                ],
            )

    def delete_products(self, product_ids: list[str]) -> None:
        if not product_ids:
            return
        placeholders = ",".join("?" for _ in product_ids)
        with self._conn:
            self._conn.execute(f"DELETE FROM products WHERE product_id IN ({placeholders})", product_ids)

    def get_product(self, product_id: str) -> tuple[Product, list[float]] | None:
        row = self._conn.execute("SELECT * FROM products WHERE product_id = ?", (product_id,)).fetchone()
        if row is None:
            return None
        return self._row_to_product(row)

    def semantic_search(
        self,
        query_embedding: list[float],
        top_k: int = 10,
        filters: SearchFilters | None = None,
    ) -> list[SearchResult]:
        q_vec = np.asarray(query_embedding, dtype=np.float32)
        q_norm = float(np.linalg.norm(q_vec))
        if q_norm > 0:
            q_vec = q_vec / q_norm

        rows = self._conn.execute("SELECT * FROM products").fetchall()
        scored: list[SearchResult] = []
        for row in rows:
            product, emb = self._row_to_product(row)
            if not _matches_filters(product, filters):
                continue
            p_vec = np.asarray(emb, dtype=np.float32)
            p_norm = float(np.linalg.norm(p_vec))
            sim = float(np.dot(q_vec, p_vec) / p_norm) if p_norm > 0 else 0.0
            scored.append(SearchResult(product=product, score=sim, mode="semantic", semantic_score=sim))

        scored.sort(key=lambda r: r.score, reverse=True)
        return scored[:top_k]

    def keyword_search(
        self,
        query: str,
        top_k: int = 10,
        filters: SearchFilters | None = None,
    ) -> list[SearchResult]:
        raw_tokens = TOKEN_RE.findall(query.lower())
        q_tokens = [t for t in raw_tokens if t not in STOPWORDS] or raw_tokens
        if not q_tokens:
            return []
        unique_q = set(q_tokens)
        min_matched_tokens = 1 if len(unique_q) == 1 else max(2, math.ceil(len(unique_q) * 0.6))

        rows = self._conn.execute("SELECT * FROM products").fetchall()
        docs: list[tuple[Product, list[str], list[str]]] = []
        df: dict[str, int] = {}

        for row in rows:
            product, _ = self._row_to_product(row)
            if not _matches_filters(product, filters):
                continue
            title_tokens = TOKEN_RE.findall(f"{product.title} {product.brand}".lower())
            body_tokens = TOKEN_RE.findall(
                f"{product.category} {product.description} {' '.join(product.tags)}".lower()
            )
            all_tokens = set(title_tokens + body_tokens)
            for tok in all_tokens:
                df[tok] = df.get(tok, 0) + 1
            docs.append((product, title_tokens, body_tokens))

        total_docs = max(len(docs), 1)
        scored: list[SearchResult] = []
        for product, title_tokens, body_tokens in docs:
            doc_token_set = set(title_tokens + body_tokens)
            if len(unique_q & doc_token_set) < min_matched_tokens:
                continue
            score = 0.0
            for q_tok in unique_q:
                tf_title = title_tokens.count(q_tok)
                tf_body = body_tokens.count(q_tok)
                if tf_title == 0 and tf_body == 0:
                    continue
                idf = math.log(1.0 + (total_docs - df.get(q_tok, 0) + 0.5) / (df.get(q_tok, 0) + 0.5))
                # Field-weighted TF (title/brand weighted 2.5x)
                weighted_tf = 2.5 * tf_title + 1.0 * tf_body
                score += idf * (weighted_tf / (weighted_tf + 1.2))
            if score > 0:
                scored.append(SearchResult(product=product, score=score, mode="keyword", keyword_score=score))

        scored.sort(key=lambda r: r.score, reverse=True)
        if not scored:
            return []
        top_score = scored[0].score
        filtered = [r for r in scored if r.score >= top_score * 0.45]
        return filtered[:top_k]

    def record_ingestion_run(self, report: IngestionReport) -> None:
        with self._conn:
            self._conn.execute(
                """
                INSERT INTO ingestion_runs (
                    feed_source, total_in_feed, inserted, updated,
                    unchanged, deleted, embeddings_computed, duration_ms
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    report.feed_source,
                    report.total_in_feed,
                    report.inserted,
                    report.updated,
                    report.unchanged,
                    report.deleted,
                    report.embeddings_computed,
                    report.duration_ms,
                ),
            )

    def count_products(self) -> int:
        row = self._conn.execute("SELECT COUNT(*) AS cnt FROM products").fetchone()
        return int(row["cnt"])


class PgVectorStore:
    """Production PostgreSQL + pgvector store using HNSW cosine index and GIN tsvector."""

    def __init__(self, database_url: str) -> None:
        import psycopg
        from pgvector.psycopg import register_vector

        self._psycopg = psycopg
        self._conn = psycopg.connect(database_url, autocommit=False)
        register_vector(self._conn)

    def _build_filter_sql(self, filters: SearchFilters | None) -> tuple[str, list]:
        if filters is None:
            return "", []
        clauses: list[str] = []
        params: list = []
        if filters.category:
            clauses.append("LOWER(category) = LOWER(%s)")
            params.append(filters.category)
        if filters.min_price is not None:
            clauses.append("price >= %s")
            params.append(filters.min_price)
        if filters.max_price is not None:
            clauses.append("price <= %s")
            params.append(filters.max_price)
        if filters.in_stock_only:
            clauses.append("in_stock = TRUE")
        if not clauses:
            return "", []
        return " WHERE " + " AND ".join(clauses), params

    def _row_to_product(self, row: tuple) -> Product:
        return Product(
            product_id=row[0],
            title=row[1],
            description=row[2],
            category=row[3],
            brand=row[4],
            price=float(row[5]),
            in_stock=bool(row[6]),
            tags=list(row[7] or []),
            attributes=dict(row[8] or {}),
        )

    def fetch_hashes(self) -> dict[str, str]:
        with self._conn.cursor() as cur:
            cur.execute("SELECT product_id, content_hash FROM products")
            return {row[0]: row[1] for row in cur.fetchall()}

    def upsert_products(self, items: list[tuple[Product, str, list[float]]]) -> None:
        if not items:
            return
        with self._conn.cursor() as cur:
            cur.executemany(
                """
                INSERT INTO products (
                    product_id, title, description, category, brand,
                    price, in_stock, tags, attributes, content_hash, embedding, updated_at
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s::jsonb, %s, %s, NOW())
                ON CONFLICT (product_id) DO UPDATE SET
                    title = EXCLUDED.title,
                    description = EXCLUDED.description,
                    category = EXCLUDED.category,
                    brand = EXCLUDED.brand,
                    price = EXCLUDED.price,
                    in_stock = EXCLUDED.in_stock,
                    tags = EXCLUDED.tags,
                    attributes = EXCLUDED.attributes,
                    content_hash = EXCLUDED.content_hash,
                    embedding = EXCLUDED.embedding,
                    updated_at = NOW()
                """,
                [
                    (
                        p.product_id,
                        p.title,
                        p.description,
                        p.category,
                        p.brand,
                        p.price,
                        p.in_stock,
                        json.dumps(p.tags),
                        json.dumps(p.attributes),
                        content_hash,
                        embedding,
                    )
                    for p, content_hash, embedding in items
                ],
            )
        self._conn.commit()

    def delete_products(self, product_ids: list[str]) -> None:
        if not product_ids:
            return
        with self._conn.cursor() as cur:
            cur.execute("DELETE FROM products WHERE product_id = ANY(%s)", (product_ids,))
        self._conn.commit()

    def get_product(self, product_id: str) -> tuple[Product, list[float]] | None:
        with self._conn.cursor() as cur:
            cur.execute(
                """
                SELECT product_id, title, description, category, brand,
                       price, in_stock, tags, attributes, embedding
                FROM products WHERE product_id = %s
                """,
                (product_id,),
            )
            row = cur.fetchone()
            if row is None:
                return None
            return self._row_to_product(row[:9]), list(row[9])

    def semantic_search(
        self,
        query_embedding: list[float],
        top_k: int = 10,
        filters: SearchFilters | None = None,
    ) -> list[SearchResult]:
        where_sql, params = self._build_filter_sql(filters)
        sql = f"""
            SELECT product_id, title, description, category, brand,
                   price, in_stock, tags, attributes,
                   1 - (embedding <=> %s::vector) AS sim_score
            FROM products
            {where_sql}
            ORDER BY embedding <=> %s::vector
            LIMIT %s
        """
        with self._conn.cursor() as cur:
            cur.execute(sql, [query_embedding, *params, query_embedding, top_k])
            return [
                SearchResult(
                    product=self._row_to_product(row[:9]),
                    score=float(row[9]),
                    mode="semantic",
                    semantic_score=float(row[9]),
                )
                for row in cur.fetchall()
            ]

    def keyword_search(
        self,
        query: str,
        top_k: int = 10,
        filters: SearchFilters | None = None,
    ) -> list[SearchResult]:
        where_sql, params = self._build_filter_sql(filters)
        ts_clause = "search_tsv @@ plainto_tsquery('english', %s)"
        full_where = f"{where_sql} AND {ts_clause}" if where_sql else f"WHERE {ts_clause}"
        sql = f"""
            SELECT product_id, title, description, category, brand,
                   price, in_stock, tags, attributes,
                   ts_rank_cd(search_tsv, plainto_tsquery('english', %s)) AS kw_score
            FROM products
            {full_where}
            ORDER BY kw_score DESC
            LIMIT %s
        """
        with self._conn.cursor() as cur:
            cur.execute(sql, [query, *params, query, top_k])
            return [
                SearchResult(
                    product=self._row_to_product(row[:9]),
                    score=float(row[9]),
                    mode="keyword",
                    keyword_score=float(row[9]),
                )
                for row in cur.fetchall()
            ]

    def record_ingestion_run(self, report: IngestionReport) -> None:
        with self._conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO ingestion_runs (
                    feed_source, total_in_feed, inserted, updated,
                    unchanged, deleted, embeddings_computed, duration_ms
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                (
                    report.feed_source,
                    report.total_in_feed,
                    report.inserted,
                    report.updated,
                    report.unchanged,
                    report.deleted,
                    report.embeddings_computed,
                    report.duration_ms,
                ),
            )
        self._conn.commit()

    def count_products(self) -> int:
        with self._conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM products")
            return int(cur.fetchone()[0])


def build_store(settings: Settings) -> VectorStore:
    """Instantiate the configured vector store backend."""
    if settings.storage_backend == "pgvector":
        return PgVectorStore(settings.database_url)
    return LocalVectorStore(settings.local_db_path)
