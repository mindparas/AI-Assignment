"""Adapters connecting Phase 6 (Database & Docs RAG) and Phase 7 (E-Commerce Search) to MCP."""

from __future__ import annotations

import os
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[3]
PHASE6_DIR = Path(os.getenv("PHASE6_DIR", str(REPO_ROOT / "phase6_database_rag_chatbots")))
PHASE7_DIR = Path(os.getenv("PHASE7_DIR", str(REPO_ROOT / "phase7_ecommerce_product_search")))

for src_dir in (PHASE6_DIR / "src", PHASE7_DIR / "src"):
    if src_dir.exists() and str(src_dir) not in sys.path:
        sys.path.insert(0, str(src_dir))

from ecommerce_search.config import Settings as Phase7Settings  # noqa: E402
from ecommerce_search.embeddings import build_embedder  # noqa: E402
from ecommerce_search.ingestion import DailyIngestionPipeline  # noqa: E402
from ecommerce_search.models import SearchFilters  # noqa: E402
from ecommerce_search.search import ProductSearchEngine  # noqa: E402
from ecommerce_search.store import build_store  # noqa: E402
from phase56.database import (  # noqa: E402
    ALLOWED_TABLES,
    initialize_database,
    run_readonly_query,
    table_schema_text,
)
from phase56.document_chat import DocumentationChatbot  # noqa: E402
from phase56.sql_safety import validate_and_limit_select  # noqa: E402

DB_PATH = PHASE6_DIR / "data" / "sample_business.db"
DOCS_DIR = PHASE6_DIR / "data" / "docs"


def get_phase7_engine() -> tuple[ProductSearchEngine, Phase7Settings, int]:
    """Return initialized Phase 7 search engine, auto-seeding catalog_v1.json if empty."""
    local_db = PHASE7_DIR / "data" / "local_catalog.db"
    settings = Phase7Settings(
        storage_backend=os.getenv("STORAGE_BACKEND", "local"),
        local_db_path=str(local_db),
    )
    store = build_store(settings)
    embedder = build_embedder(settings)
    if store.count_products() == 0:
        seed_file = PHASE7_DIR / "data" / "catalog_v1.json"
        if seed_file.exists():
            DailyIngestionPipeline(store=store, embedder=embedder).ingest_json_file(seed_file)
    engine = ProductSearchEngine(
        store=store,
        embedder=embedder,
        rrf_k=settings.rrf_k,
        semantic_weight=settings.semantic_weight,
        keyword_weight=settings.keyword_weight,
    )
    return engine, settings, store.count_products()


def search_products_op(
    query: str,
    mode: str = "hybrid",
    max_price: float | None = None,
    category: str | None = None,
    top_k: int = 5,
) -> list[dict]:
    """Execute semantic, keyword, or hybrid product search."""
    engine, _, _ = get_phase7_engine()
    filters = SearchFilters(category=category, max_price=max_price)
    if mode == "semantic":
        results = engine.semantic_search(query, top_k=top_k, filters=filters)
    elif mode == "keyword":
        results = engine.keyword_search(query, top_k=top_k, filters=filters)
    else:
        results = engine.hybrid_search(query, top_k=top_k, filters=filters)
    return [r.model_dump() for r in results]


def similar_products_op(
    product_id: str,
    top_k: int = 5,
    same_category_only: bool = False,
) -> list[dict]:
    """Recommend products similar to product_id."""
    engine, _, _ = get_phase7_engine()
    results = engine.similar_products(product_id, top_k=top_k, same_category_only=same_category_only)
    return [r.model_dump() for r in results]


def query_business_db_op(sql: str) -> dict:
    """Validate and execute a read-only SELECT query against the Phase 6 SQLite DB."""
    initialize_database(DB_PATH)
    try:
        safe_sql = validate_and_limit_select(sql, ALLOWED_TABLES, max_rows=100)
        columns, rows = run_readonly_query(DB_PATH, safe_sql, timeout_seconds=3.0)
        return {
            "ok": True,
            "sql": safe_sql,
            "columns": columns,
            "rows": [list(r) for r in rows],
            "row_count": len(rows),
        }
    except Exception as exc:
        return {"ok": False, "error": str(exc), "sql": sql}


def search_documentation_op(question: str) -> dict:
    """Query the Phase 6 documentation RAG chatbot with citations and 'I don't know' fallback."""
    bot = DocumentationChatbot(DOCS_DIR, embedding_mode="ollama")
    return bot.ask(question)


def get_schema_text_op() -> str:
    """Return Phase 6 relational schema documentation."""
    initialize_database(DB_PATH)
    return table_schema_text()


def list_docs_op() -> list[str]:
    """Return sorted list of indexed documentation filenames."""
    if not DOCS_DIR.exists():
        return []
    return sorted(p.name for p in DOCS_DIR.glob("*.md"))


def ensure_seed_data() -> dict:
    """Pre-seed Phase 6 SQLite DB and Phase 7 E-Commerce catalog on startup."""
    initialize_database(DB_PATH)
    _, _, product_count = get_phase7_engine()
    db_counts = {}
    for tbl in sorted(ALLOWED_TABLES):
        res = query_business_db_op(f"SELECT COUNT(*) FROM {tbl}")
        db_counts[tbl] = res["rows"][0][0] if res.get("ok") and res["rows"] else 0
    return {
        "ecommerce_products": product_count,
        "business_db_tables": db_counts,
        "policy_docs": list_docs_op(),
    }
