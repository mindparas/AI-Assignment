"""Small deterministic service reused by the five framework POCs."""

from __future__ import annotations

import re
from collections import Counter

_WORD_RE = re.compile(r"[\w']+", flags=re.UNICODE)
_SENTENCE_RE = re.compile(r"(?<=[.!?])\s+")


def analyze_text(text: str) -> dict[str, object]:
    """Return basic text statistics; deterministic and independent of any LLM."""

    words = _WORD_RE.findall(text.lower())
    counts = Counter(words)
    return {
        "characters": len(text),
        "characters_without_spaces": len(re.sub(r"\s", "", text)),
        "words": len(words),
        "lines": len(text.splitlines()) if text else 0,
        "sentences": len([part for part in _SENTENCE_RE.split(text.strip()) if part])
        if text.strip()
        else 0,
        "top_words": [{"word": word, "count": count} for word, count in counts.most_common(5)],
    }
