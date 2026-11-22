"""Example third-party Markdown reader plugin."""

from pathlib import Path
from typing import Any


class MarkdownReader:
    extensions = (".md", ".markdown")

    def read(self, path: Path) -> list[dict[str, Any]]:
        records = []
        for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            stripped = line.strip()
            heading_level = len(stripped) - len(stripped.lstrip("#"))
            heading_level = heading_level if heading_level and stripped[heading_level : heading_level + 1] == " " else 0
            records.append(
                {
                    "line_number": line_number,
                    "text": stripped,
                    "heading_level": heading_level,
                }
            )
        return records
