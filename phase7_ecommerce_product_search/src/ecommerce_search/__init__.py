"""Phase 7: E-Commerce Product Search & Recommendation Engine."""

from ecommerce_search.config import Settings, get_settings
from ecommerce_search.embeddings import DeterministicEmbedder, EmbeddingProvider, build_embedder
from ecommerce_search.ingestion import DailyIngestionPipeline
from ecommerce_search.models import IngestionReport, Product, SearchFilters, SearchResult
from ecommerce_search.search import ProductSearchEngine
from ecommerce_search.store import LocalVectorStore, PgVectorStore, VectorStore

__all__ = [
    "Settings",
    "get_settings",
    "EmbeddingProvider",
    "DeterministicEmbedder",
    "build_embedder",
    "DailyIngestionPipeline",
    "IngestionReport",
    "Product",
    "SearchFilters",
    "SearchResult",
    "ProductSearchEngine",
    "VectorStore",
    "LocalVectorStore",
    "PgVectorStore",
]
