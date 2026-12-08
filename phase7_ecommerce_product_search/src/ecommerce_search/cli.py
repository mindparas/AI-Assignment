"""CLI for Phase 7 E-Commerce Product Search, Ingestion, and Evaluation."""

import argparse
import json

from ecommerce_search.config import get_settings
from ecommerce_search.embeddings import build_embedder
from ecommerce_search.evaluator import compare_all_modes, load_relevance_set
from ecommerce_search.ingestion import DailyIngestionPipeline
from ecommerce_search.models import SearchFilters
from ecommerce_search.search import ProductSearchEngine
from ecommerce_search.store import build_store


def main() -> None:
    parser = argparse.ArgumentParser(description="Phase 7 E-Commerce Product Search CLI")
    sub = parser.add_subparsers(dest="command", required=True)

    ingest_p = sub.add_parser("ingest", help="Run idempotent delta ingestion from JSON feed")
    ingest_p.add_argument("feed_path", help="Path to product catalog JSON file")

    search_p = sub.add_parser("search", help="Search products")
    search_p.add_argument("query", help="Search query text")
    search_p.add_argument("--mode", choices=["semantic", "keyword", "hybrid"], default="hybrid")
    search_p.add_argument("--top-k", type=int, default=5)
    search_p.add_argument("--category", default=None)
    search_p.add_argument("--max-price", type=float, default=None)

    sim_p = sub.add_parser("similar", help="Find similar products")
    sim_p.add_argument("product_id", help="Source product ID")
    sim_p.add_argument("--top-k", type=int, default=5)
    sim_p.add_argument("--same-category", action="store_true")

    eval_p = sub.add_parser("evaluate", help="Evaluate keyword, semantic, and hybrid search")
    eval_p.add_argument("relevance_path", help="Path to relevance_set.jsonl")
    eval_p.add_argument("--k", type=int, default=5)

    args = parser.parse_args()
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
        min_semantic_score=settings.min_semantic_score,
        relative_score_cutoff=settings.relative_score_cutoff,
    )

    if args.command == "ingest":
        report = pipeline.ingest_json_file(args.feed_path)
        print(json.dumps(report.model_dump(), indent=2))
    elif args.command == "search":
        filters = SearchFilters(category=args.category, max_price=args.max_price)
        if args.mode == "semantic":
            results = engine.semantic_search(args.query, top_k=args.top_k, filters=filters)
        elif args.mode == "keyword":
            results = engine.keyword_search(args.query, top_k=args.top_k, filters=filters)
        else:
            results = engine.hybrid_search(args.query, top_k=args.top_k, filters=filters)
        for idx, res in enumerate(results, start=1):
            print(f"{idx}. [{res.product.product_id}] {res.product.title} (${res.product.price:.2f}) score={res.score:.4f}")
    elif args.command == "similar":
        results = engine.similar_products(
            args.product_id, top_k=args.top_k, same_category_only=args.same_category
        )
        for idx, res in enumerate(results, start=1):
            print(f"{idx}. [{res.product.product_id}] {res.product.title} (${res.product.price:.2f}) sim={res.score:.4f}")
    elif args.command == "evaluate":
        cases = load_relevance_set(args.relevance_path)
        summaries = compare_all_modes(engine, cases, k=args.k)
        print(json.dumps([s.model_dump() for s in summaries], indent=2))


if __name__ == "__main__":
    main()
