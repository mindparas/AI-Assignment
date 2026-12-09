from __future__ import annotations

import re
from collections import Counter

STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "can", "do", "does", "for", "from",
    "how", "i", "in", "is", "it", "me", "of", "on", "or", "our", "the", "to", "we", "what",
    "when", "where", "which", "who", "why", "with", "you", "your", "my", "please", "tell", "show",
    "give", "list", "get", "much", "many", "all", "about", "are", "was", "were", "this", "that",
}


def _normalize_token(word: str) -> str:
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 4 and word.endswith("s") and not word.endswith(("ss", "us", "is")):
        return word[:-1]
    return word


def tokens(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9]+", (text or "").lower())
    return [_normalize_token(w) for w in words if w not in STOP_WORDS and len(w) > 1]


def keyword_scores(answer: str, expected_keywords: list[str]) -> tuple[float, float, float]:
    expected = set(tokens(" ".join(w for w in expected_keywords if w.strip())))
    actual = set(tokens(answer))
    if not expected:
        return 0.0, 0.0, 0.0
    matched = expected & actual
    precision = len(matched) / max(len(actual), 1)
    recall = len(matched) / len(expected)
    f1 = (2 * precision * recall / (precision + recall)) if precision + recall else 0.0
    return precision, recall, f1


def lexical_relevance(question: str, answer: str) -> float:
    """Simple transparent overlap score; not a substitute for an LLM judge."""
    q = set(tokens(question))
    a = set(tokens(answer))
    if not q or not a:
        return 0.0
    return len(q & a) / len(q)


def rough_token_count(text: str) -> int:
    # Conservative approximation for logs/cost estimates when provider usage is absent.
    return max(1, (len(text or "") + 3) // 4)
