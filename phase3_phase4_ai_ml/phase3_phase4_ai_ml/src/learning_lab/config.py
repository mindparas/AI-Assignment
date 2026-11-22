"""Environment-backed application settings."""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT_DIR = Path(__file__).resolve().parents[2]
load_dotenv(ROOT_DIR / ".env")


def _float_env(name: str, default: float) -> float:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        value = float(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be a number, received {raw!r}") from exc
    if value < 0:
        raise ValueError(f"{name} cannot be negative")
    return value


def _int_env(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or raw.strip() == "":
        return default
    try:
        value = int(raw)
    except ValueError as exc:
        raise ValueError(f"{name} must be an integer, received {raw!r}") from exc
    if value <= 0:
        raise ValueError(f"{name} must be greater than zero")
    return value


@dataclass(frozen=True)
class Settings:
    provider: str = os.getenv("LLM_PROVIDER", "ollama").strip().lower()
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "").strip()
    openai_model: str = os.getenv("OPENAI_MODEL", "gpt-6-luna").strip()
    openai_input_usd_per_million: float = _float_env("OPENAI_INPUT_USD_PER_1M", 0.10)
    openai_output_usd_per_million: float = _float_env("OPENAI_OUTPUT_USD_PER_1M", 0.50)
    ollama_base_url: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/")
    ollama_model: str = os.getenv("OLLAMA_MODEL", "qwen3.5:0.8b").strip()
    request_timeout_seconds: int = _int_env("LLM_TIMEOUT_SECONDS", 180)
    max_output_tokens: int = _int_env("LLM_MAX_OUTPUT_TOKENS", 256)

    @classmethod
    def load(cls) -> "Settings":
        """Re-read .env and environment variables at call time."""
        load_dotenv(ROOT_DIR / ".env", override=False)
        return cls(
            provider=os.getenv("LLM_PROVIDER", "ollama").strip().lower(),
            openai_api_key=os.getenv("OPENAI_API_KEY", "").strip(),
            openai_model=os.getenv("OPENAI_MODEL", "gpt-6-luna").strip(),
            openai_input_usd_per_million=_float_env("OPENAI_INPUT_USD_PER_1M", 0.10),
            openai_output_usd_per_million=_float_env("OPENAI_OUTPUT_USD_PER_1M", 0.50),
            ollama_base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434").rstrip("/"),
            ollama_model=os.getenv("OLLAMA_MODEL", "qwen3.5:0.8b").strip(),
            request_timeout_seconds=_int_env("LLM_TIMEOUT_SECONDS", 180),
            max_output_tokens=_int_env("LLM_MAX_OUTPUT_TOKENS", 256),
        )

    def validate_provider(self, provider: str | None = None) -> str:
        selected = (provider or self.provider).strip().lower()
        if selected not in {"openai", "ollama"}:
            raise ValueError("LLM_PROVIDER must be either 'openai' or 'ollama'.")
        if selected == "openai" and not self.openai_api_key:
            raise ValueError("OPENAI_API_KEY is missing. Add it to your .env file to use the hosted provider.")
        return selected
