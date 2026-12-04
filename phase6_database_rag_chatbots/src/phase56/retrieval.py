from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from .text_utils import tokens


@dataclass
class Chunk:
    text: str
    source: str
    chunk_id: int


class TfidfRetriever:
    """Small dependency-free TF-IDF retriever suitable for a local proof of concept."""
    def __init__(self, chunks: list[Chunk]):
        self.chunks = chunks
        self.doc_terms = [Counter(tokens(c.text)) for c in chunks]
        df: Counter[str] = Counter()
        for terms in self.doc_terms:
            df.update(terms.keys())
        n = max(len(chunks), 1)
        self.idf = {term: math.log(1 + n / (1 + count)) + 1 for term, count in df.items()}
        self.vectors = [self._weighted(terms) for terms in self.doc_terms]

    def _weighted(self, terms: Counter[str]) -> dict[str, float]:
        weighted = {term: (1 + math.log(count)) * self.idf.get(term, 1.0)
                    for term, count in terms.items()}
        norm = math.sqrt(sum(value * value for value in weighted.values())) or 1.0
        return {term: value / norm for term, value in weighted.items()}

    def search(self, query: str, top_k: int = 3) -> list[tuple[Chunk, float]]:
        q_terms = Counter(tokens(query))
        q_vec = self._weighted(q_terms)
        if not q_vec:
            return []
        scored: list[tuple[Chunk, float]] = []
        for chunk, vector in zip(self.chunks, self.vectors):
            score = sum(weight * vector.get(term, 0.0) for term, weight in q_vec.items())
            scored.append((chunk, score))
        return sorted(scored, key=lambda item: item[1], reverse=True)[:top_k]


def split_into_chunks(text: str, max_chars: int = 900, overlap: int = 120) -> list[str]:
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    chunks: list[str] = []
    current = ""
    for paragraph in paragraphs:
        if len(paragraph) > max_chars:
            if current:
                chunks.append(current)
                current = ""
            start = 0
            while start < len(paragraph):
                end = min(len(paragraph), start + max_chars)
                chunks.append(paragraph[start:end])
                if end == len(paragraph):
                    break
                start = max(0, end - overlap)
            continue
        candidate = f"{current}\n\n{paragraph}" if current else paragraph
        if len(candidate) <= max_chars:
            current = candidate
        else:
            chunks.append(current)
            current = paragraph
    if current:
        chunks.append(current)
    return chunks


def load_documents(directory: Path) -> list[Chunk]:
    chunks: list[Chunk] = []
    supported = {".md", ".txt"}
    for path in sorted(directory.rglob("*")):
        if not path.is_file() or path.suffix.lower() not in supported:
            continue
        content = path.read_text(encoding="utf-8", errors="replace")
        for idx, part in enumerate(split_into_chunks(content)):
            chunks.append(Chunk(part, path.name, idx))
    return chunks


class SentenceTransformerRetriever:
    """Optional dense-vector retriever backed by sentence-transformers."""
    def __init__(self, chunks: list[Chunk], model_name: str = "sentence-transformers/all-MiniLM-L6-v2"):
        try:
            from sentence_transformers import SentenceTransformer
        except ImportError as exc:
            raise RuntimeError("Install dense embedding support: pip install -r requirements-optional.txt") from exc
        self.chunks = chunks
        self.model = SentenceTransformer(model_name)
        self.vectors = self.model.encode([chunk.text for chunk in chunks], normalize_embeddings=True)

    def search(self, query: str, top_k: int = 3) -> list[tuple[Chunk, float]]:
        if not self.chunks:
            return []
        query_vector = self.model.encode([query], normalize_embeddings=True)[0]
        scored = []
        for chunk, vector in zip(self.chunks, self.vectors):
            score = float(sum(float(a) * float(b) for a, b in zip(query_vector, vector)))
            scored.append((chunk, score))
        return sorted(scored, key=lambda item: item[1], reverse=True)[:top_k]


def build_retriever(chunks: list[Chunk], mode: str = "tfidf"):
    if mode == "sentence-transformers":
        return SentenceTransformerRetriever(chunks)
    return TfidfRetriever(chunks)
