"""Stable output models shared by readers and exporters."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from pydantic import BaseModel, Field


class ProcessingResult(BaseModel):
    source_file: str
    source_type: str
    record_count: int = Field(ge=0)
    records: list[dict[str, Any]]
    processed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
