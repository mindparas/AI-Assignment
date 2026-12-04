"""Idempotent daily catalog ingestion pipeline with SHA-256 content-hash delta detection."""

import json
import time
from pathlib import Path

from ecommerce_search.embeddings import EmbeddingProvider
from ecommerce_search.hashing import compute_product_hash
from ecommerce_search.models import IngestionReport, Product
from ecommerce_search.store import VectorStore


class DailyIngestionPipeline:
    """Detects new, updated, unchanged, and deleted products; embeds only deltas."""

    def __init__(self, store: VectorStore, embedder: EmbeddingProvider) -> None:
        self.store = store
        self.embedder = embedder

    def ingest_products(self, products: list[Product], feed_source: str = "manual") -> IngestionReport:
        """Synchronize the vector store with the incoming product catalog snapshot.

        Rerunning with the identical catalog computes 0 embeddings and performs 0 writes.
        """
        start = time.perf_counter()

        # Deduplicate feed by product_id (last occurrence wins)
        incoming_by_id: dict[str, Product] = {p.product_id: p for p in products}
        existing_hashes = self.store.fetch_hashes()

        to_insert: list[tuple[Product, str]] = []
        to_update: list[tuple[Product, str]] = []
        unchanged_count = 0

        for pid, product in incoming_by_id.items():
            new_hash = compute_product_hash(product)
            old_hash = existing_hashes.get(pid)
            if old_hash is None:
                to_insert.append((product, new_hash))
            elif old_hash != new_hash:
                to_update.append((product, new_hash))
            else:
                unchanged_count += 1

        deleted_ids = [pid for pid in existing_hashes if pid not in incoming_by_id]

        # Embed only newly inserted or modified products
        changed = to_insert + to_update
        embeddings_computed = len(changed)
        if changed:
            texts = [p.to_embedding_text() for p, _ in changed]
            vectors = self.embedder.embed_batch(texts)
            upsert_items = [
                (product, content_hash, vector)
                for (product, content_hash), vector in zip(changed, vectors)
            ]
            self.store.upsert_products(upsert_items)

        if deleted_ids:
            self.store.delete_products(deleted_ids)

        duration_ms = round((time.perf_counter() - start) * 1000.0, 2)
        report = IngestionReport(
            feed_source=feed_source,
            total_in_feed=len(incoming_by_id),
            inserted=len(to_insert),
            updated=len(to_update),
            unchanged=unchanged_count,
            deleted=len(deleted_ids),
            embeddings_computed=embeddings_computed,
            duration_ms=duration_ms,
        )
        self.store.record_ingestion_run(report)
        return report

    def ingest_json_file(self, path: str | Path) -> IngestionReport:
        """Load products from a JSON file and run idempotent ingestion."""
        file_path = Path(path)
        raw = json.loads(file_path.read_text(encoding="utf-8"))
        products = [Product.model_validate(item) for item in raw]
        return self.ingest_products(products, feed_source=str(file_path))
