"""Pluggable embedding providers (Deterministic offline, Ollama local, OpenAI hosted)."""

import hashlib
import math
import re
from typing import Protocol

import httpx
import numpy as np

from ecommerce_search.config import Settings

TOKEN_RE = re.compile(r"[a-z0-9]+")

# Domain concept clusters so deterministic offline embeddings capture semantic synonyms
CONCEPT_CLUSTERS: dict[str, set[str]] = {
    "audio_anc": {"headphone", "headphones", "earbuds", "earphones", "noise", "canceling", "cancelling", "anc", "blocking", "quiet", "flight", "flights", "travel", "audio", "wireless", "bluetooth"},
    "ergonomic_desk": {"ergonomic", "desk", "chair", "stand", "lumbar", "back", "pain", "posture", "wrist", "keyboard", "mouse", "monitor", "riser", "standing", "office"},
    "charging_power": {"charger", "charging", "usb", "usbc", "gan", "watt", "65w", "100w", "power", "adapter", "cable", "fast", "pd", "battery", "portable"},
    "coffee_brew": {"coffee", "espresso", "grinder", "kettle", "pour", "brewer", "barista", "roast", "beans", "mug", "latte", "caffeine"},
    "fitness_running": {"running", "run", "trail", "shoes", "sneakers", "marathon", "jogging", "cushion", "breathable", "yoga", "mat", "workout", "fitness", "gym"},
    "outdoor_hydration": {"water", "bottle", "insulated", "stainless", "flask", "thermos", "cold", "hot", "hiking", "camping", "hydration"},
    "smart_home": {"smart", "light", "bulb", "lamp", "wifi", "alexa", "automation", "dimmable", "thermostat", "plug", "camera", "security"},
    "kitchen_cooking": {"air", "fryer", "pan", "skillet", "cast", "iron", "knife", "chef", "cooking", "kitchen", "nonstick", "blender", "mixer"},
    "apparel_outerwear": {"jacket", "rain", "waterproof", "hoodie", "fleece", "coat", "windbreaker", "breathable", "outdoor", "hiking", "warm"},
    "sleep_wellness": {"sleep", "pillow", "memory", "foam", "blanket", "weighted", "mattress", "neck", "support", "cooling"},
}


class EmbeddingProvider(Protocol):
    """Interface for text embedding providers."""

    dimension: int

    def embed_text(self, text: str) -> list[float]:
        """Embed a single document text string into a normalized float vector."""
        ...

    def embed_query(self, query: str) -> list[float]:
        """Embed a search query (optionally with an asymmetric retrieval instruction)."""
        ...

    def embed_query(self, query: str) -> list[float]:
        return self.embed_text(query)

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        """Embed a batch of texts."""
        ...


class DeterministicEmbedder:
    """Zero-dependency deterministic embedder combining tokens, char trigrams, and concept clusters."""

    def __init__(self, dimension: int = 384) -> None:
        self.dimension = dimension

    def _hash_bucket(self, feature: str) -> tuple[int, float]:
        digest = hashlib.blake2b(feature.encode("utf-8"), digest_size=8).digest()
        idx = int.from_bytes(digest[:4], "little") % self.dimension
        sign = 1.0 if (digest[4] & 1) == 0 else -1.0
        return idx, sign

    def embed_text(self, text: str) -> list[float]:
        vec = np.zeros(self.dimension, dtype=np.float32)
        tokens = TOKEN_RE.findall(text.lower())
        if not tokens:
            vec[0] = 1.0
            return vec.tolist()

        # 1. Word unigrams
        for tok in tokens:
            idx, sign = self._hash_bucket(f"w:{tok}")
            vec[idx] += sign * 1.0

        # 2. Word bigrams for phrase sensitivity
        for i in range(len(tokens) - 1):
            idx, sign = self._hash_bucket(f"b:{tokens[i]}_{tokens[i+1]}")
            vec[idx] += sign * 0.7

        # 3. Character trigrams for partial/typo matching
        for tok in tokens:
            if len(tok) >= 3:
                for i in range(len(tok) - 2):
                    idx, sign = self._hash_bucket(f"c:{tok[i:i+3]}")
                    vec[idx] += sign * 0.25

        # 4. Semantic concept projection
        token_set = set(tokens)
        for concept, keywords in CONCEPT_CLUSTERS.items():
            overlap = len(token_set & keywords)
            if overlap > 0:
                weight = 1.6 * math.log1p(overlap)
                idx, sign = self._hash_bucket(f"concept:{concept}")
                vec[idx] += sign * weight

        norm = float(np.linalg.norm(vec))
        if norm > 0:
            vec /= norm
        return vec.tolist()

    def embed_query(self, query: str) -> list[float]:
        return self.embed_text(query)

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        return [self.embed_text(t) for t in texts]


class OllamaEmbedder:
    """Local/LAN Ollama embedding provider using batch /api/embed (with /api/embeddings fallback)."""

    def __init__(self, base_url: str, model: str, dimension: int = 1024) -> None:
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.dimension = dimension

    @staticmethod
    def _normalize(vec: list[float]) -> list[float]:
        arr = np.asarray(vec, dtype=np.float32)
        norm = float(np.linalg.norm(arr))
        if norm > 0:
            arr /= norm
        return arr.tolist()

    def embed_batch(self, texts: list[str], batch_size: int = 50) -> list[list[float]]:
        if not texts:
            return []
        all_vectors: list[list[float]] = []
        for start in range(0, len(texts), batch_size):
            chunk = texts[start : start + batch_size]
            resp = httpx.post(
                f"{self.base_url}/api/embed",
                json={"model": self.model, "input": chunk},
                timeout=120.0,
            )
            if resp.status_code == 404:
                all_vectors.extend(self.embed_text(t) for t in chunk)
            else:
                resp.raise_for_status()
                all_vectors.extend(self._normalize(v) for v in resp.json()["embeddings"])
        return all_vectors

    def embed_text(self, text: str) -> list[float]:
        resp = httpx.post(
            f"{self.base_url}/api/embed",
            json={"model": self.model, "input": text},
            timeout=60.0,
        )
        if resp.status_code == 404:
            resp = httpx.post(
                f"{self.base_url}/api/embeddings",
                json={"model": self.model, "prompt": text},
                timeout=60.0,
            )
            resp.raise_for_status()
            return self._normalize(resp.json()["embedding"])
        resp.raise_for_status()
        return self._normalize(resp.json()["embeddings"][0])


    def embed_query(self, query: str) -> list[float]:
        instructed = (
            "Instruct: Given an e-commerce product search query, retrieve relevant products.\n"
            f"Query: {query}"
        )
        return self.embed_text(instructed)


class OpenAIEmbedder:
    """Hosted OpenAI embeddings provider."""

    def __init__(self, api_key: str, model: str = "text-embedding-3-small", dimension: int = 384) -> None:
        if not api_key:
            raise ValueError("OPENAI_API_KEY is required when embedding_provider='openai'")
        self.api_key = api_key
        self.model = model
        self.dimension = dimension

    def embed_query(self, query: str) -> list[float]:
        return self.embed_text(query)

    def embed_batch(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            return []
        resp = httpx.post(
            "https://api.openai.com/v1/embeddings",
            headers={"Authorization": f"Bearer {self.api_key}"},
            json={"model": self.model, "input": texts, "dimensions": self.dimension},
            timeout=30.0,
        )
        resp.raise_for_status()
        data = sorted(resp.json()["data"], key=lambda item: item["index"])
        return [item["embedding"] for item in data]

    def embed_text(self, text: str) -> list[float]:
        return self.embed_batch([text])[0]

    def embed_query(self, query: str) -> list[float]:
        return self.embed_text(query)


def build_embedder(settings: Settings) -> EmbeddingProvider:
    """Instantiate the configured embedding provider."""
    if settings.embedding_provider == "ollama":
        return OllamaEmbedder(
            base_url=settings.ollama_base_url,
            model=settings.ollama_embed_model,
            dimension=settings.embedding_dim,
        )
    if settings.embedding_provider == "openai":
        return OpenAIEmbedder(
            api_key=settings.openai_api_key,
            model=settings.openai_embed_model,
            dimension=settings.embedding_dim,
        )
    return DeterministicEmbedder(dimension=settings.embedding_dim)
