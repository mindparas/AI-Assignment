"""Writers for the engine's standard JSON and CSV output formats."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

from universal_file_engine.exceptions import ExportError


def _csv_value(value: Any) -> Any:
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    return value


def export_records(records: list[dict[str, Any]], output_path: Path, output_format: str) -> Path:
    """Write records as JSON or CSV and return the resulting path."""

    output_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        if output_format == "json":
            output_path.write_text(
                json.dumps(records, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
            )
        elif output_format == "csv":
            fieldnames = list(dict.fromkeys(key for row in records for key in row))
            with output_path.open("w", encoding="utf-8", newline="") as stream:
                if fieldnames:
                    writer = csv.DictWriter(stream, fieldnames=fieldnames, extrasaction="ignore")
                    writer.writeheader()
                    writer.writerows(
                        {key: _csv_value(value) for key, value in row.items()} for row in records
                    )
        else:
            raise ExportError(f"Unsupported output format: {output_format}")
    except (OSError, TypeError, ValueError, csv.Error) as exc:
        if isinstance(exc, ExportError):
            raise
        raise ExportError(f"Could not export records to {output_path}") from exc
    return output_path
