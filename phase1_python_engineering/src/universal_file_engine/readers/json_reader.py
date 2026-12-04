"""JSON reader that normalizes objects, arrays, and scalar values to records."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from universal_file_engine.exceptions import InvalidInputError


class JSONReader:
    extensions = (".json",)

    def read(self, path: Path) -> list[dict[str, Any]]:
        try:
            payload = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise InvalidInputError(f"Invalid JSON file: {path.name}") from exc

        if isinstance(payload, list):
            return [item if isinstance(item, dict) else {"value": item} for item in payload]
        if isinstance(payload, dict):
            return [payload]
        return [{"value": payload}]
