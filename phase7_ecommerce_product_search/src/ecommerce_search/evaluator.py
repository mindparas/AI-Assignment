"""Offline search quality evaluator (Precision@K, Recall@K, MRR, NDCG@K)."""

import json
import math
from pathlib import Path
from typing import Literal

from pydantic import BaseModel

from ecommerce_search.models import RelevanceCase
from ecommerce_search.search import ProductSearchEngine


class ModeEvaluationSummary(BaseModel):
    """Aggregated retrieval metrics for a single search mode."""

    mode: Literal["keyword", "semantic", "hybrid"]
    k: int
    num_queries: int
    precision_at_k: float
    recall_at_k: float
    mrr: float
    ndcg_at_k: float


def load_relevance_set(path: str | Path) -> list[RelevanceCase]:
    """Load relevance test cases from a JSONL file."""
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    return [RelevanceCase.model_validate(json.loads(line)) for line in lines if line.strip()]


def _dcg(relevances: list[int]) -> float:
    return sum((rel / math.log2(idx + 2)) for idx, rel in enumerate(relevances))


def evaluate_mode(
    engine: ProductSearchEngine,
    cases: list[RelevanceCase],
    mode: Literal["keyword", "semantic", "hybrid"],
    k: int = 5,
) -> ModeEvaluationSummary:
    """Evaluate a search mode across all relevance cases."""
    precisions: list[float] = []
    recalls: list[float] = []
    rrs: list[float] = []
    ndcgs: list[float] = []

    for case in cases:
        if mode == "keyword":
            results = engine.keyword_search(case.query, top_k=k, filters=case.filters)
        elif mode == "semantic":
            results = engine.semantic_search(case.query, top_k=k, filters=case.filters)
        else:
            results = engine.hybrid_search(case.query, top_k=k, filters=case.filters)

        retrieved_ids = [r.product.product_id for r in results[:k]]
        relevant_set = set(case.relevant_ids)

        hits = [1 if pid in relevant_set else 0 for pid in retrieved_ids]
        num_hits = sum(hits)

        precisions.append(num_hits / k if k > 0 else 0.0)
        recalls.append(num_hits / len(relevant_set) if relevant_set else 0.0)

        rr = 0.0
        for idx, hit in enumerate(hits, start=1):
            if hit == 1:
                rr = 1.0 / idx
                break
        rrs.append(rr)

        ideal_hits = [1] * min(len(relevant_set), k)
        idcg = _dcg(ideal_hits)
        ndcgs.append(_dcg(hits) / idcg if idcg > 0 else 0.0)

    n = max(len(cases), 1)
    return ModeEvaluationSummary(
        mode=mode,
        k=k,
        num_queries=len(cases),
        precision_at_k=round(sum(precisions) / n, 4),
        recall_at_k=round(sum(recalls) / n, 4),
        mrr=round(sum(rrs) / n, 4),
        ndcg_at_k=round(sum(ndcgs) / n, 4),
    )


def compare_all_modes(
    engine: ProductSearchEngine,
    cases: list[RelevanceCase],
    k: int = 5,
) -> list[ModeEvaluationSummary]:
    """Run keyword, semantic, and hybrid evaluation on identical queries."""
    return [
        evaluate_mode(engine, cases, "keyword", k=k),
        evaluate_mode(engine, cases, "semantic", k=k),
        evaluate_mode(engine, cases, "hybrid", k=k),
    ]
