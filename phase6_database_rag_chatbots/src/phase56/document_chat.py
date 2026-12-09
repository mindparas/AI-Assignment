from __future__ import annotations

import difflib
import re
from pathlib import Path

from .providers import ExtractiveBaseline, GenerationResult, TextGenerator
from .retrieval import build_retriever, load_documents
from .text_utils import tokens

QUERY_SYNONYMS: dict[str, str] = {
    "wifi": "broadband internet isp",
    "wfh": "remote work",
    "stipend": "allowance reimbursement",
    "deadline": "timeline days limit",
    "leave": "annual sick",
    "expense": "reimbursement limit",
    "refund": "cancellation billing",
}


class DocumentationChatbot:
    def __init__(self, docs_dir: Path, generator: TextGenerator | None = None,
                 top_k: int = 3, min_relevance: float = 0.035, embedding_mode: str = "tfidf"):
        self.docs_dir = docs_dir
        self.generator = generator or ExtractiveBaseline()
        self.top_k = top_k
        self.min_relevance = min_relevance
        self.chunks = load_documents(docs_dir)
        self.vocab = sorted({tok for chunk in self.chunks for tok in tokens(chunk.text)})
        self.embedding_mode = embedding_mode
        self.retriever = build_retriever(self.chunks, embedding_mode)

    def _expand_query(self, question: str) -> str:
        raw_words = re.findall(r"[a-z0-9]+", (question or "").lower())
        corrected: list[str] = []
        extras: list[str] = []
        for word in raw_words:
            mapped = word
            norm = tokens(word)
            if norm:
                tok = norm[0]
                if tok not in self.vocab and len(tok) >= 5:
                    close = difflib.get_close_matches(tok, self.vocab, n=1, cutoff=0.8)
                    if close:
                        mapped = close[0]
                else:
                    mapped = tok
            corrected.append(mapped)
            if mapped in QUERY_SYNONYMS:
                extras.append(QUERY_SYNONYMS[mapped])
        return " ".join(corrected + extras).strip() or question

    def ask(self, question: str) -> dict:
        search_query = self._expand_query(question)
        query_terms = set(tokens(search_query))
        if not query_terms:
            return {
                "answer": "I don't know based on the available documentation.",
                "sources": [], "contexts": [], "relevance": 0.0,
                "provider": self.generator.name, "latency_seconds": 0.0,
                "prompt_tokens": 0, "completion_tokens": 0, "cost_usd": 0.0,
                "failed": False, "error": "",
            }
        matches = self.retriever.search(search_query, self.top_k)
        is_lexical = self.embedding_mode == "tfidf" or getattr(self.retriever, "_fallback", None) is not None
        if is_lexical:
            min_matches = min(2, len(query_terms))
            useful = [
                (chunk, score) for chunk, score in matches
                if score >= self.min_relevance and len(query_terms & set(tokens(chunk.text))) >= min_matches
            ]
        else:
            semantic_min = max(self.min_relevance, 0.36)
            useful = [(chunk, score) for chunk, score in matches if score >= semantic_min]
        if not useful:
            return {
                "answer": "I don't know based on the available documentation.",
                "sources": [], "contexts": [], "relevance": 0.0,
                "provider": self.generator.name, "latency_seconds": 0.0,
                "prompt_tokens": 0, "completion_tokens": 0, "cost_usd": 0.0,
                "failed": False, "error": "",
            }
        context_parts = [f"[Source: {chunk.source}]\n{chunk.text}" for chunk, _ in useful]
        context = "\n\n---\n\n".join(context_parts)
        result: GenerationResult = self.generator.generate(question, context)
        if result.failed or not result.answer.strip():
            answer = "I couldn't generate an answer because the selected model is unavailable. Retrieved sources are listed below."
        else:
            answer = result.answer.strip()
        sources = list(dict.fromkeys(chunk.source for chunk, _ in useful))
        citation_line = "\n\nSources: " + ", ".join(f"[{source}]" for source in sources)
        if not answer.lower().startswith("i don't know"):
            answer += citation_line
        return {
            "answer": answer,
            "sources": sources,
            "contexts": [chunk.text for chunk, _ in useful],
            "relevance": round(max(score for _, score in useful), 4),
            "provider": result.provider,
            "latency_seconds": round(result.latency_seconds, 4),
            "failed": result.failed,
            "error": result.error,
            "prompt_tokens": result.prompt_tokens,
            "completion_tokens": result.completion_tokens,
            "cost_usd": result.cost_usd,
        }
