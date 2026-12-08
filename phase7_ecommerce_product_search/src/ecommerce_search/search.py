"""Semantic, keyword, hybrid (RRF), and similar-product search engine with relevance filtering."""

from ecommerce_search.embeddings import EmbeddingProvider
from ecommerce_search.models import SearchFilters, SearchResult
from ecommerce_search.store import VectorStore


class ProductSearchEngine:
    """Unified search and recommendation interface over VectorStore."""

    def __init__(
        self,
        store: VectorStore,
        embedder: EmbeddingProvider,
        rrf_k: int = 60,
        semantic_weight: float = 0.6,
        keyword_weight: float = 0.4,
        min_semantic_score: float = 0.35,
        relative_score_cutoff: float = 0.72,
    ) -> None:
        self.store = store
        self.embedder = embedder
        self.rrf_k = rrf_k
        self.semantic_weight = semantic_weight
        self.keyword_weight = keyword_weight
        self.min_semantic_score = min_semantic_score
        self.relative_score_cutoff = relative_score_cutoff

    def _filter_semantic_relevance(self, results: list[SearchResult]) -> list[SearchResult]:
        if not results:
            return []
        top_score = results[0].score
        threshold = max(self.min_semantic_score, top_score * self.relative_score_cutoff)
        return [r for r in results if r.score >= threshold]

    def semantic_search(
        self,
        query: str,
        top_k: int = 10,
        filters: SearchFilters | None = None,
    ) -> list[SearchResult]:
        """Search products by dense embedding cosine similarity, keeping only relevant hits."""
        q_emb = self.embedder.embed_query(query)
        raw = self.store.semantic_search(q_emb, top_k=max(top_k * 3, 25), filters=filters)
        return self._filter_semantic_relevance(raw)[:top_k]

    def keyword_search(
        self,
        query: str,
        top_k: int = 10,
        filters: SearchFilters | None = None,
    ) -> list[SearchResult]:
        """Search products by full-text lexical ranking, keeping only relevant hits."""
        return self.store.keyword_search(query, top_k=top_k, filters=filters)

    def hybrid_search(
        self,
        query: str,
        top_k: int = 10,
        filters: SearchFilters | None = None,
        candidate_pool: int = 30,
    ) -> list[SearchResult]:
        """Combine relevant semantic and keyword rankings using weighted Reciprocal Rank Fusion (RRF)."""
        sem_results = self.semantic_search(query, top_k=candidate_pool, filters=filters)
        kw_results = self.keyword_search(query, top_k=candidate_pool, filters=filters)

        fused: dict[str, dict] = {}
        for rank, res in enumerate(sem_results, start=1):
            pid = res.product.product_id
            entry = fused.setdefault(
                pid,
                {"product": res.product, "rrf": 0.0, "sem_score": None, "kw_score": None},
            )
            entry["rrf"] += self.semantic_weight / (self.rrf_k + rank)
            entry["sem_score"] = res.semantic_score

        for rank, res in enumerate(kw_results, start=1):
            pid = res.product.product_id
            entry = fused.setdefault(
                pid,
                {"product": res.product, "rrf": 0.0, "sem_score": None, "kw_score": None},
            )
            entry["rrf"] += self.keyword_weight / (self.rrf_k + rank)
            entry["kw_score"] = res.keyword_score

        ranked = [
            SearchResult(
                product=data["product"],
                score=round(data["rrf"], 6),
                mode="hybrid",
                semantic_score=data["sem_score"],
                keyword_score=data["kw_score"],
            )
            for data in fused.values()
        ]
        ranked.sort(key=lambda r: r.score, reverse=True)
        return ranked[:top_k]

    def similar_products(
        self,
        product_id: str,
        top_k: int = 5,
        same_category_only: bool = False,
    ) -> list[SearchResult]:
        """Recommend products most similar to a given product_id by vector similarity."""
        found = self.store.get_product(product_id)
        if found is None:
            raise KeyError(f"Product not found: {product_id}")

        source_product, source_embedding = found
        filters = SearchFilters(category=source_product.category) if same_category_only else None
        candidates = self.store.semantic_search(source_embedding, top_k=max(top_k * 3, 25), filters=filters)
        non_self = [r for r in candidates if r.product.product_id != product_id]
        relevant = self._filter_semantic_relevance(non_self)

        return [
            SearchResult(
                product=res.product,
                score=res.score,
                mode="similar",
                semantic_score=res.semantic_score,
            )
            for res in relevant[:top_k]
        ]
