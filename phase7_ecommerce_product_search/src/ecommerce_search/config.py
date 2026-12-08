"""Configuration management for Phase 7 E-Commerce Search."""

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    storage_backend: Literal["local", "pgvector"] = "local"
    database_url: str = "postgresql://ecommerce:ecommerce_pass@localhost:5432/ecommerce_search"
    local_db_path: str = "data/local_catalog.db"

    embedding_provider: Literal["deterministic", "ollama", "openai"] = "ollama"
    embedding_dim: int = 1024

    ollama_base_url: str = "http://192.168.1.195:11434"
    ollama_embed_model: str = "qwen3-embedding:0.6b"

    openai_api_key: str = ""
    openai_embed_model: str = "text-embedding-3-small"

    rrf_k: int = 60
    semantic_weight: float = 0.6
    keyword_weight: float = 0.4
    min_semantic_score: float = 0.56
    relative_score_cutoff: float = 0.72


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings instance."""
    return Settings()
