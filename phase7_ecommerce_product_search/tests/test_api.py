"""API endpoint tests for Phase 7 FastAPI service."""

from pathlib import Path
import json

from fastapi.testclient import TestClient

from ecommerce_search import api
from ecommerce_search.config import Settings

DATA_DIR = Path(__file__).resolve().parents[1] / "data"


def test_api_ingest_search_and_similar(tmp_path, monkeypatch) -> None:
    db_file = tmp_path / "api_test.db"
    test_settings = Settings(storage_backend="local", local_db_path=str(db_file), embedding_provider="deterministic")
    monkeypatch.setattr(api, "get_settings", lambda: test_settings)

    client = TestClient(api.app)

    health_resp = client.get("/health")
    assert health_resp.status_code == 200
    assert health_resp.json()["product_count"] == 0

    products = json.loads((DATA_DIR / "catalog_v1.json").read_text(encoding="utf-8"))
    ingest_resp = client.post("/ingest", json={"feed_source": "test", "products": products})
    assert ingest_resp.status_code == 200
    assert ingest_resp.json()["inserted"] == 600

    search_resp = client.get("/search", params={"q": "noise blocking headphones", "mode": "hybrid", "top_k": 3})
    assert search_resp.status_code == 200
    assert len(search_resp.json()) == 3

    sim_resp = client.get("/products/SKU-1001/similar", params={"top_k": 3})
    assert sim_resp.status_code == 200
    assert len(sim_resp.json()) == 3
