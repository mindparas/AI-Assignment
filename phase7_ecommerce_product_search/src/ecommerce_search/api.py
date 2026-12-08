"""FastAPI REST service for E-Commerce Product Search & Recommendations."""

import json
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import HTMLResponse
from pydantic import BaseModel

from ecommerce_search.config import get_settings
from ecommerce_search.embeddings import build_embedder
from ecommerce_search.evaluator import ModeEvaluationSummary, compare_all_modes, load_relevance_set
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
        min_semantic_score=settings.min_semantic_score,
        relative_score_cutoff=settings.relative_score_cutoff,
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
    q: str = Query(
        "noise blocking headphones for flights",
        min_length=1,
        description=(
            "Search query text. Examples: "
            "'noise blocking headphones for flights', "
            "'VoltCore 65W GaN', "
            "'lower back pain desk chair posture', "
            "'keep drinks cold hiking flask', "
            "'fast charging USB-C laptop adapter'"
        ),
    ),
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


@app.post("/ingest-sample/{version}", response_model=IngestionReport)
def ingest_sample(version: Literal["v1", "v2"]) -> IngestionReport:
    pipeline, _ = _get_components()
    data_dir = Path(__file__).resolve().parents[2] / "data"
    feed = data_dir / ("catalog_v1.json" if version == "v1" else "catalog_v2_delta.json")
    return pipeline.ingest_json_file(feed)


@app.get("/evaluate", response_model=list[ModeEvaluationSummary])
def evaluate(k: int = Query(default=5, ge=1, le=20)) -> list[ModeEvaluationSummary]:
    _, engine = _get_components()
    rel_path = Path(__file__).resolve().parents[2] / "data" / "relevance_set.jsonl"
    cases = load_relevance_set(rel_path)
    return compare_all_modes(engine, cases, k=k)


@app.get("/", response_class=HTMLResponse)
def home() -> str:
    return """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>Phase 7 — E-Commerce Product Search</title>
  <style>
    body { font-family: system-ui, sans-serif; max-width: 960px; margin: 2rem auto; padding: 0 1rem; background: #0f172a; color: #e2e8f0; }
    h1 { color: #38bdf8; }
    .card { background: #1e293b; padding: 1.25rem; border-radius: 10px; margin-bottom: 1.5rem; border: 1px solid #334155; }
    input, select { padding: 0.55rem; border-radius: 6px; border: 1px solid #475569; background: #0f172a; color: #f8fafc; margin: 0.35rem 0.25rem 0.35rem 0; }
    button { background: #0284c7; color: white; border: none; padding: 0.55rem 1.1rem; border-radius: 6px; cursor: pointer; font-weight: 600; margin-right: 0.4rem; }
    button:hover { background: #0369a1; }
    pre { background: #020617; padding: 0.8rem; border-radius: 6px; overflow-x: auto; font-size: 0.88rem; max-height: 360px; }
    a { color: #38bdf8; }
  </style>
</head>
<body>
  <h1>Phase 7 — E-Commerce Product Search &amp; Recommendations</h1>
  <p>Swagger API Docs: <a href="/docs" target="_blank">/docs</a></p>

  <div class="card">
    <h2>1. Idempotent Content-Hash Delta Ingestion</h2>
    <button onclick="ingest('v1')">Ingest Catalog v1 (20 items)</button>
    <button onclick="ingest('v2')">Ingest Delta v2 (2 new, 2 updated, 2 deleted)</button>
    <button onclick="checkHealth()">Health / Count</button>
    <pre id="ingestOut">Click "Ingest Catalog v1" first (click again to see embeddings_computed: 0)...</pre>
  </div>

  <div class="card">
    <h2>2. Semantic, Keyword &amp; Hybrid RRF Search</h2>
    <input id="q" style="width:55%" value="noise blocking headphones for flights" />
    <select id="mode">
      <option value="hybrid">hybrid (RRF)</option>
      <option value="semantic">semantic</option>
      <option value="keyword">keyword</option>
    </select>
    <input id="maxPrice" type="number" placeholder="Max price" style="width:110px" />
    <button onclick="runSearch()">Search</button>
    <div style="margin: 0.5rem 0; font-size: 0.85rem; color: #94a3b8;">
      Try examples:
      <button style="background:#334155; padding:0.25rem 0.6rem; font-size:0.8rem;" onclick="tryEx('noise blocking headphones for flights', 'semantic')">Semantic: flight headphones</button>
      <button style="background:#334155; padding:0.25rem 0.6rem; font-size:0.8rem;" onclick="tryEx('VoltCore 65W GaN', 'keyword')">Keyword: VoltCore 65W GaN</button>
      <button style="background:#334155; padding:0.25rem 0.6rem; font-size:0.8rem;" onclick="tryEx('lower back pain desk chair posture', 'semantic')">Semantic: back pain chair</button>
      <button style="background:#334155; padding:0.25rem 0.6rem; font-size:0.8rem;" onclick="tryEx('keep drinks cold hiking flask', 'semantic')">Semantic: hiking flask</button>
      <button style="background:#334155; padding:0.25rem 0.6rem; font-size:0.8rem;" onclick="tryEx('fast charging USB-C laptop adapter', 'hybrid', '150')">Hybrid: USB-C &le; $150</button>
    </div>
    <pre id="searchOut">Results will appear here...</pre>
  </div>

  <div class="card">
    <h2>3. Similar-Product Recommendations &amp; Relevance Evaluation</h2>
    <input id="sku" value="SKU-1001" style="width:140px" />
    <button onclick="runSimilar()">Find Similar</button>
    <button onclick="runEval()">Run 12-Query Evaluation (k=5)</button>
    <pre id="evalOut">Results will appear here...</pre>
  </div>

  <script>
    async function ingest(v) {
      const res = await fetch('/ingest-sample/' + v, { method: 'POST' });
      document.getElementById('ingestOut').textContent = JSON.stringify(await res.json(), null, 2);
    }
    async function checkHealth() {
      const res = await fetch('/health');
      document.getElementById('ingestOut').textContent = JSON.stringify(await res.json(), null, 2);
    }
    function tryEx(query, mode, maxPrice = '') {
      document.getElementById('q').value = query;
      document.getElementById('mode').value = mode;
      document.getElementById('maxPrice').value = maxPrice;
      runSearch();
    }
    async function runSearch() {
      const q = encodeURIComponent(document.getElementById('q').value);
      const mode = document.getElementById('mode').value;
      const mp = document.getElementById('maxPrice').value;
      const url = `/search?q=${q}&mode=${mode}&top_k=5` + (mp ? `&max_price=${mp}` : '');
      const res = await fetch(url);
      document.getElementById('searchOut').textContent = JSON.stringify(await res.json(), null, 2);
    }
    async function runSimilar() {
      const sku = encodeURIComponent(document.getElementById('sku').value);
      const res = await fetch(`/products/${sku}/similar?top_k=3&same_category_only=true`);
      document.getElementById('evalOut').textContent = JSON.stringify(await res.json(), null, 2);
    }
    async function runEval() {
      const res = await fetch('/evaluate?k=5');
      document.getElementById('evalOut').textContent = JSON.stringify(await res.json(), null, 2);
    }
  </script>
</body>
</html>"""
