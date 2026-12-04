"""Format-independent normalization transforms."""

from __future__ import annotations

from typing import Any


def _normalize_value(value: Any) -> Any:
    if isinstance(value, str):
        return value.strip()
    if isinstance(value, list):
        return [_normalize_value(item) for item in value]
    if isinstance(value, dict):
        return {str(key).strip(): _normalize_value(item) for key, item in value.items()}
    return value


def normalize_records(records: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Trim string values recursively without changing numbers or field meaning."""

    return [_normalize_value(record) for record in records]
