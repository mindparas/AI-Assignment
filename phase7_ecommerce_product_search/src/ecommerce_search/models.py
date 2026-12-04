"""Domain models for products, search filters, results, and ingestion reports."""

from typing import Any, Literal

from pydantic import BaseModel, Field


class Product(BaseModel):
    """Canonical e-commerce product record."""

    product_id: str
    title: str
    description: str
    category: str
    brand: str
    price: float = Field(ge=0.0)
    in_stock: bool = True
    tags: list[str] = Field(default_factory=list)
    attributes: dict[str, Any] = Field(default_factory=dict)

    def to_embedding_text(self) -> str:
        """Build rich text representation for embedding generation."""
        tags_str = ", ".join(self.tags)
        attrs_str = ", ".join(f"{k}: {v}" for k, v in sorted(self.attributes.items()))
        parts = [
            f"Title: {self.title}",
            f"Brand: {self.brand}",
            f"Category: {self.category}",
            f"Description: {self.description}",
        ]
        if tags_str:
            parts.append(f"Tags: {tags_str}")
        if attrs_str:
            parts.append(f"Attributes: {attrs_str}")
        return "\n".join(parts)


class SearchFilters(BaseModel):
    """Optional metadata filters applied during product search."""

    category: str | None = None
    min_price: float | None = Field(default=None, ge=0.0)
    max_price: float | None = Field(default=None, ge=0.0)
    in_stock_only: bool = False


class SearchResult(BaseModel):
    """Ranked search or recommendation result."""

    product: Product
    score: float
    mode: Literal["semantic", "keyword", "hybrid", "similar"]
    semantic_score: float | None = None
    keyword_score: float | None = None


class IngestionReport(BaseModel):
    """Summary of a single idempotent delta-ingestion run."""

    feed_source: str
    total_in_feed: int
    inserted: int
    updated: int
    unchanged: int
    deleted: int
    embeddings_computed: int
    duration_ms: float


class RelevanceCase(BaseModel):
    """Labeled query for offline search quality evaluation."""

    query_id: str
    query: str
    intent_type: Literal["semantic", "keyword", "mixed"]
    relevant_ids: list[str]
    filters: SearchFilters | None = None
