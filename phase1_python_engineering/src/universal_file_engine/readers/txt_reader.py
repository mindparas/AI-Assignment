"""Plain-text reader that emits one record per line."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from universal_file_engine.exceptions import InvalidInputError


class TXTReader:
    extensions = (".txt",)

    def read(self, path: Path) -> list[dict[str, Any]]:
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeDecodeError) as exc:
            raise InvalidInputError(f"Text file must be UTF-8: {path.name}") from exc
        return [{"line_number": number, "text": line} for number, line in enumerate(lines, 1)]
