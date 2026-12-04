"""FastAPI REST service for E-Commerce Product Search & Recommendations."""

from typing import Literal

from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel

from ecommerce_search.config import get_settings
from ecommerce_search.embeddings import build_embedder
from ecommerce_search.ingestion import DailyIngestionPipeline
from ecommerce_search.models import IngestionReport, Product, SearchFilters, SearchResult
from ecommerce_search.search import ProductSearchEngine
from ecommerce_search.store import build_store

app = FastAPI(title="Phase 7 E-Commerce Product Search API", version="1.0.0")


def _get_components() -> tuple[DailyIngestionPipeline, ProductSearchEngine]:
    settings = get_settings()
    store = build_store(settings)
    embedder = build_embedder(settings)
    pipeline = DailyIngestionPipeline(store=store, embedder=embedder)
    engine = ProductSearchEngine(
        store=store,
        embedder=embedder,
        rrf_k=settings.rrf_k,
        semantic_weight=settings.semantic_weight,
        keyword_weight=settings.keyword_weight,
    )
    return pipeline, engine


class IngestRequest(BaseModel):
    feed_source: str = "api"
    products: list[Product]


@app.get("/health")
def health() -> dict[str, str | int]:
    settings = get_settings()
    store = build_store(settings)
    return {
        "status": "ok",
        "backend": settings.storage_backend,
        "embedding_provider": settings.embedding_provider,
        "product_count": store.count_products(),
    }


@app.post("/ingest", response_model=IngestionReport)
def ingest(req: IngestRequest) -> IngestionReport:
    pipeline, _ = _get_components()
    return pipeline.ingest_products(req.products, feed_source=req.feed_source)


@app.get("/search", response_model=list[SearchResult])
def search(
    q: str = Query(..., min_length=1),
    mode: Literal["semantic", "keyword", "hybrid"] = "hybrid",
    top_k: int = Query(default=5, ge=1, le=50),
    category: str | None = None,
    min_price: float | None = Query(default=None, ge=0.0),
    max_price: float | None = Query(default=None, ge=0.0),
    in_stock_only: bool = False,
) -> list[SearchResult]:
    _, engine = _get_components()
    filters = SearchFilters(
        category=category,
        min_price=min_price,
        max_price=max_price,
        in_stock_only=in_stock_only,
    )
    if mode == "semantic":
        return engine.semantic_search(q, top_k=top_k, filters=filters)
    if mode == "keyword":
        return engine.keyword_search(q, top_k=top_k, filters=filters)
    return engine.hybrid_search(q, top_k=top_k, filters=filters)


@app.get("/products/{product_id}/similar", response_model=list[SearchResult])
def similar(
    product_id: str,
    top_k: int = Query(default=5, ge=1, le=20),
    same_category_only: bool = False,
) -> list[SearchResult]:
    _, engine = _get_components()
    try:
        return engine.similar_products(product_id, top_k=top_k, same_category_only=same_category_only)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
