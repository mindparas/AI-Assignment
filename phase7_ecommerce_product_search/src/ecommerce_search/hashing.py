"""Deterministic canonical content hashing for delta detection."""

import hashlib
import json

from ecommerce_search.models import Product


def compute_product_hash(product: Product) -> str:
    """Compute a deterministic SHA-256 hash over canonicalized product fields.

    Any change to title, description, category, brand, price, stock status,
    tags, or attributes produces a new hash, triggering re-embedding.
    """
    canonical_payload = {
        "product_id": product.product_id.strip(),
        "title": " ".join(product.title.split()),
        "description": " ".join(product.description.split()),
        "category": product.category.strip(),
        "brand": product.brand.strip(),
        "price": round(float(product.price), 2),
        "in_stock": bool(product.in_stock),
        "tags": sorted(t.strip().lower() for t in product.tags),
        "attributes": {str(k): product.attributes[k] for k in sorted(product.attributes.keys())},
    }
    serialized = json.dumps(canonical_payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True)
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()
