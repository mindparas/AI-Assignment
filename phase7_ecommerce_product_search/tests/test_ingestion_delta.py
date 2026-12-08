"""Tests for idempotent content-hash delta ingestion."""

from pathlib import Path

from ecommerce_search.embeddings import DeterministicEmbedder
from ecommerce_search.hashing import compute_product_hash
from ecommerce_search.ingestion import DailyIngestionPipeline
from ecommerce_search.models import Product
from ecommerce_search.store import LocalVectorStore


class CountingEmbedder(DeterministicEmbedder):
    """Embedder wrapper that counts actual embedding calls."""

    def __init__(self, dimension: int = 384) -> None:
        super().__init__(dimension=dimension)
        self.calls = 0

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        self.calls += len(texts)
        return super().embed_batch(texts)


DATA_DIR = Path(__file__).resolve().parents[1] / "data"


def test_content_hash_is_deterministic_across_tag_order() -> None:
    p1 = Product(
        product_id="SKU-1",
        title="Test Item",
        description="A sample description",
        category="Electronics",
        brand="Acme",
        price=19.99,
        tags=["b", "a"],
        attributes={"z": 1, "a": 2},
    )
    p2 = Product(
        product_id="SKU-1",
        title="Test   Item",
        description="A sample   description",
        category="Electronics",
        brand="Acme",
        price=19.990,
        tags=["A", "b"],
        attributes={"a": 2, "z": 1},
    )
    assert compute_product_hash(p1) == compute_product_hash(p2)


def test_idempotent_rerun_and_delta_ingestion() -> None:
    store = LocalVectorStore(":memory:")
    embedder = CountingEmbedder()
    pipeline = DailyIngestionPipeline(store=store, embedder=embedder)

    # 1. Initial load (520 products)
    r1 = pipeline.ingest_json_file(DATA_DIR / "catalog_v1.json")
    assert r1.total_in_feed == 520
    assert r1.inserted == 520
    assert r1.updated == 0
    assert r1.unchanged == 0
    assert r1.deleted == 0
    assert r1.embeddings_computed == 520
    assert embedder.calls == 520
    assert store.count_products() == 520

    # 2. Exact rerun -> 0 embeddings computed!
    r2 = pipeline.ingest_json_file(DATA_DIR / "catalog_v1.json")
    assert r2.inserted == 0
    assert r2.updated == 0
    assert r2.unchanged == 520
    assert r2.deleted == 0
    assert r2.embeddings_computed == 0
    assert embedder.calls == 520  # No new embedding calls

    # 3. Delta catalog v2:
    # - 10 updated (SKU-1011..SKU-1020)
    # - 10 new (SKU-2000..SKU-2009)
    # - 10 deleted (SKU-1001..SKU-1010)
    # - 500 unchanged
    r3 = pipeline.ingest_json_file(DATA_DIR / "catalog_v2_delta.json")
    assert r3.total_in_feed == 520
    assert r3.inserted == 10
    assert r3.updated == 10
    assert r3.unchanged == 500
    assert r3.deleted == 10
    assert r3.embeddings_computed == 20
    assert embedder.calls == 540
    assert store.count_products() == 520
    assert store.get_product("SKU-1001") is None
    assert store.get_product("SKU-1010") is None
    assert store.get_product("SKU-2000") is not None
    assert store.get_product("SKU-2009") is not None
