"""Tests for semantic, keyword, hybrid search, recommendations, and relevance evaluation."""

from pathlib import Path

import pytest

from ecommerce_search.embeddings import DeterministicEmbedder
from ecommerce_search.evaluator import compare_all_modes, load_relevance_set
from ecommerce_search.ingestion import DailyIngestionPipeline
from ecommerce_search.models import SearchFilters
from ecommerce_search.search import ProductSearchEngine
from ecommerce_search.store import LocalVectorStore

DATA_DIR = Path(__file__).resolve().parents[1] / "data"


@pytest.fixture()
def seeded_engine() -> ProductSearchEngine:
    store = LocalVectorStore(":memory:")
    embedder = DeterministicEmbedder()
    pipeline = DailyIngestionPipeline(store=store, embedder=embedder)
    pipeline.ingest_json_file(DATA_DIR / "catalog_v1.json")
    return ProductSearchEngine(store=store, embedder=embedder)


def test_semantic_keyword_and_hybrid_search(seeded_engine: ProductSearchEngine) -> None:
    sem = seeded_engine.semantic_search("noise blocking headphones for flights", top_k=5)
    assert len(sem) == 5
    assert all("Headphones" in r.product.title for r in sem)

    kw = seeded_engine.keyword_search("VoltCore GaN USB-C Fast Charger", top_k=5)
    assert len(kw) >= 1
    assert all("Charger" in r.product.title for r in kw)

    hyb = seeded_engine.hybrid_search("fast charging USB-C laptop adapter", top_k=5)
    assert len(hyb) >= 1
    assert all("Charger" in r.product.title or "Power Bank" in r.product.title for r in hyb)


def test_irrelevant_queries_return_no_unrelated_products(seeded_engine: ProductSearchEngine) -> None:
    for mode in ("semantic", "keyword", "hybrid"):
        if mode == "semantic":
            res = seeded_engine.semantic_search("chocolate lava cake baking recipe", top_k=5)
        elif mode == "keyword":
            res = seeded_engine.keyword_search("chocolate lava cake baking recipe", top_k=5)
        else:
            res = seeded_engine.hybrid_search("chocolate lava cake baking recipe", top_k=5)
        assert res == []


def test_metadata_filters(seeded_engine: ProductSearchEngine) -> None:
    filters = SearchFilters(category="Electronics", max_price=160.0, in_stock_only=True)
    results = seeded_engine.hybrid_search("wireless", top_k=10, filters=filters)
    assert len(results) > 0
    for res in results:
        assert res.product.category == "Electronics"
        assert res.product.price <= 160.0
        assert res.product.in_stock is True


def test_similar_products_excludes_source(seeded_engine: ProductSearchEngine) -> None:
    recs = seeded_engine.similar_products("SKU-1001", top_k=5, same_category_only=True)
    assert len(recs) == 5
    assert all(r.product.product_id != "SKU-1001" for r in recs)
    assert all(r.product.category == "Electronics" for r in recs)
    assert all("Headphones" in r.product.title for r in recs)


def test_relevance_evaluation_suite(seeded_engine: ProductSearchEngine) -> None:
    cases = load_relevance_set(DATA_DIR / "relevance_set.jsonl")
    summaries = compare_all_modes(seeded_engine, cases, k=5)
    by_mode = {s.mode: s for s in summaries}

    assert by_mode["hybrid"].precision_at_k >= 0.90
    assert by_mode["hybrid"].mrr >= 0.95
    assert by_mode["semantic"].precision_at_k >= 0.90
