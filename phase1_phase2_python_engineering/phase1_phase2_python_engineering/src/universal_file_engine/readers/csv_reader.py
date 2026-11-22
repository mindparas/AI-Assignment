"""CSV reader based on Python's standard csv module."""

from __future__ import annotations

import csv
from pathlib import Path
from typing import Any

from universal_file_engine.exceptions import InvalidInputError


class CSVReader:
    extensions = (".csv",)

    def read(self, path: Path) -> list[dict[str, Any]]:
        try:
            with path.open("r", encoding="utf-8-sig", newline="") as stream:
                reader = csv.DictReader(stream)
                if reader.fieldnames is None:
                    return []
                return [dict(row) for row in reader]
        except (OSError, UnicodeDecodeError, csv.Error) as exc:
            raise InvalidInputError(f"Invalid CSV file: {path.name}") from exc
