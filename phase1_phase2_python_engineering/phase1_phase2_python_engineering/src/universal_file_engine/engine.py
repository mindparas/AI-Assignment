"""Orchestrates reader selection, normalization, and standard output export."""

from __future__ import annotations

import logging
from importlib.metadata import entry_points
from pathlib import Path
from typing import Any

from universal_file_engine.exceptions import InvalidInputError, UnsupportedFileTypeError
from universal_file_engine.exporters import export_records
from universal_file_engine.models import ProcessingResult
from universal_file_engine.readers import CSVReader, JSONReader, TXTReader
from universal_file_engine.readers.base import ReaderRegistry
from universal_file_engine.transform import normalize_records

logger = logging.getLogger(__name__)
PLUGIN_ENTRY_POINT_GROUP = "universal_file_engine.readers"


class FileProcessingEngine:
    """Extensible engine: plugins register new readers without editing this class."""

    def __init__(
        self,
        registry: ReaderRegistry | None = None,
        discover_plugins: bool = True,
        max_file_size_mb: int = 25,
    ):
        self.registry = registry if registry is not None else ReaderRegistry()
        if max_file_size_mb < 1:
            raise ValueError("max_file_size_mb must be at least 1")
        self.max_file_size_bytes = max_file_size_mb * 1024 * 1024
        self.registry.register(CSVReader())
        self.registry.register(JSONReader())
        self.registry.register(TXTReader())
        if discover_plugins:
            self._discover_plugins()

    def _discover_plugins(self) -> None:
        """Load third-party readers declared under the standard entry-point group."""

        try:
            plugin_points = entry_points(group=PLUGIN_ENTRY_POINT_GROUP)
        except Exception:
            logger.exception("Could not enumerate file-reader plugins")
            return

        for plugin_point in plugin_points:
            try:
                loaded = plugin_point.load()
                reader: Any = loaded() if isinstance(loaded, type) else loaded
                self.registry.register(reader)
                logger.info("Registered file reader plugin: %s", plugin_point.name)
            except Exception:
                # One broken optional plugin must not prevent other plugins loading.
                logger.exception("File-reader plugin failed: %s", plugin_point.name)

    def process(
        self,
        input_path: str | Path,
        output_path: str | Path | None = None,
        output_format: str = "json",
    ) -> ProcessingResult:
        source = Path(input_path)
        if not source.exists() or not source.is_file():
            raise InvalidInputError(f"Input file does not exist or is not a file: {source}")
        try:
            file_size = source.stat().st_size
        except OSError as exc:
            raise InvalidInputError(f"Could not inspect input file: {source}") from exc
        if file_size > self.max_file_size_bytes:
            limit_mb = self.max_file_size_bytes // (1024 * 1024)
            raise InvalidInputError(f"Input exceeds the configured {limit_mb} MB size limit")

        reader = self.registry.get(source)
        if reader is None:
            raise UnsupportedFileTypeError(
                f"Unsupported file extension {source.suffix!r}. "
                f"Supported: {', '.join(self.registry.supported_extensions)}"
            )

        logger.info("Processing %s", source)
        records = normalize_records(reader.read(source))
        result = ProcessingResult(
            source_file=source.name,
            source_type=source.suffix.lower().lstrip("."),
            record_count=len(records),
            records=records,
        )

        if output_path is not None:
            export_records(records, Path(output_path), output_format.lower())
            logger.info("Exported %s normalized records to %s", len(records), output_path)
        return result
