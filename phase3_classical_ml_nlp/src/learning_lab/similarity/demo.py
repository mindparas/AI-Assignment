"""Compare lexical TF-IDF similarity with transformer sentence embeddings."""
from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from learning_lab.config import ROOT_DIR, Settings

DEFAULT_QUERY = "I received a damaged product and want my money back."
DEFAULT_DOCUMENTS = [
    "I want a refund because my order arrived broken and unusable.",
    "Please explain how to reset the password for my online account.",
    "The package arrived late, but the product is working correctly.",
    "I would like to return this item and receive a refund to my card.",
    "Can you share the latest monthly sales report with the finance team?",
    "The product is damaged. Please arrange a replacement or refund.",
]


def _ollama_embeddings(texts: list[str], base_url: str, model: str) -> np.ndarray:
    payload = json.dumps({"model": model, "input": texts}).encode("utf-8")
    request = urllib.request.Request(
        f"{base_url.rstrip('/')}/api/embed",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            body = json.loads(response.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        details = exc.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Ollama embedding API returned HTTP {exc.code}: {details[:300]}") from exc
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Ollama is not reachable at {base_url}.") from exc
    vectors = body.get("embeddings")
    if not vectors or len(vectors) != len(texts):
        raise RuntimeError("Ollama returned an unexpected embedding response.")
    return np.asarray(vectors, dtype=np.float32)


def run_similarity_demo(
    query: str = DEFAULT_QUERY,
    documents: list[str] | None = None,
    output_dir: Path | None = None,
    require_transformer: bool = False,
) -> dict[str, Any]:
    documents = documents or DEFAULT_DOCUMENTS
    output_dir = output_dir or ROOT_DIR / "outputs" / "similarity_demo"
    output_dir.mkdir(parents=True, exist_ok=True)
    if not documents:
        raise ValueError("Provide at least one document to compare.")

    vectorizer = TfidfVectorizer(ngram_range=(1, 2), stop_words="english")
    tfidf_matrix = vectorizer.fit_transform([query, *documents])
    tfidf_scores = cosine_similarity(tfidf_matrix[0:1], tfidf_matrix[1:]).ravel()
    records: list[dict[str, Any]] = []
    for index, (document, score) in enumerate(zip(documents, tfidf_scores), start=1):
        records.append({"document_id": index, "document": document, "tfidf_cosine_similarity": float(score)})

    transformer_available = False
    transformer_error = None
    embedding_backend = None
    embedding_model = None
    settings = Settings.load()
    embedding_model = os.getenv("EMBEDDING_MODEL", "qwen3-embedding:0.6b").strip()
    try:
        q_input = (
            f"Instruct: Given a customer query, retrieve the most semantically similar message.\nQuery: {query}"
            if "qwen3-embedding" in embedding_model.lower()
            else query
        )
        vectors = _ollama_embeddings([q_input, *documents], settings.ollama_base_url, embedding_model)
        embedding_scores = cosine_similarity(vectors[0:1], vectors[1:]).ravel()
        embedding_backend = "ollama"
        transformer_available = True
    except Exception as ollama_error:
        try:
            from sentence_transformers import SentenceTransformer

            embedding_model = "sentence-transformers/all-MiniLM-L6-v2"
            encoder = SentenceTransformer(embedding_model)
            vectors = encoder.encode([query, *documents], normalize_embeddings=True, show_progress_bar=False)
            embedding_scores = cosine_similarity(vectors[0:1], vectors[1:]).ravel()
            embedding_backend = "sentence-transformers"
            transformer_available = True
        except ImportError:
            transformer_error = (
                f"Ollama embedding unavailable ({ollama_error}). Install/start Ollama and run "
                f"'ollama pull {os.getenv('EMBEDDING_MODEL', 'embeddinggemma-2:270m')}', "
                "or install the optional sentence-transformers extra."
            )
        except Exception as sentence_error:
            transformer_error = (
                f"Ollama embedding unavailable ({ollama_error}); "
                f"Sentence Transformers unavailable ({type(sentence_error).__name__}: {sentence_error})."
            )

    if transformer_available:
        for record, score in zip(records, embedding_scores):
            record["transformer_embedding_similarity"] = float(score)

    results = {
        "query": query,
        "embedding_backend": embedding_backend,
        "embedding_model": embedding_model if transformer_available else None,
        "transformer_available": transformer_available,
        "transformer_note": transformer_error,
        "documents": records,
    }
    pd.DataFrame(records).sort_values("tfidf_cosine_similarity", ascending=False).to_csv(output_dir / "similarity_comparison.csv", index=False)
    (output_dir / "similarity_comparison.json").write_text(json.dumps(results, indent=2), encoding="utf-8")

    ranked_tfidf = sorted(records, key=lambda item: item["tfidf_cosine_similarity"], reverse=True)
    print("\nSIMILARITY DEMO")
    print(f"Query: {query}")
    print("Top TF-IDF match:", ranked_tfidf[0]["document"])
    if transformer_available:
        ranked_embeddings = sorted(records, key=lambda item: item["transformer_embedding_similarity"], reverse=True)
        print(f"Top transformer match ({embedding_backend} / {embedding_model}):", ranked_embeddings[0]["document"])
    else:
        print(transformer_error)
        if require_transformer:
            raise RuntimeError(transformer_error)
    print(f"Saved comparison to: {output_dir}")
    return results
