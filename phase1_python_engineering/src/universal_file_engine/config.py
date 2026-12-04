"""Validated, environment-aware application configuration."""

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

Environment = Literal["development", "staging", "production"]


class Settings(BaseSettings):
    """Settings are loaded from APP_* variables and the selected environment file."""

    model_config = SettingsConfigDict(
        env_prefix="APP_",
        case_sensitive=False,
        extra="ignore",
        validate_default=True,
    )

    app_name: str = "Universal File Processing Engine"
    environment: Environment = "development"
    debug: bool = False
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    output_dir: Path = Path("output")
    max_file_size_mb: int = Field(default=25, ge=1, le=1024)

    @model_validator(mode="after")
    def production_must_not_debug(self) -> "Settings":
        if self.environment != "development" and self.debug:
            raise ValueError("APP_DEBUG must be false in staging and production")
        return self


def _selected_env_file() -> Path | None:
    """Select the env file without requiring a dotenv file to exist."""

    environment = os.getenv("APP_ENV", "development").strip().lower()
    if environment not in {"development", "staging", "production"}:
        raise ValueError("APP_ENV must be development, staging, or production")
    candidate = Path(f".env.{environment}")
    return candidate if candidate.is_file() else None


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """Return cached settings. Clear the cache in tests after changing env vars."""

    return Settings(_env_file=_selected_env_file(), _env_file_encoding="utf-8")
