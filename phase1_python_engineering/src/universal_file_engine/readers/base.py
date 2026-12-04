"""Reader protocol and registry for pluggable file types."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Protocol, runtime_checkable


@runtime_checkable
class FileReader(Protocol):
    """A reader converts one supported file into standard dictionary records."""

    extensions: tuple[str, ...]

    def read(self, path: Path) -> list[dict[str, Any]]:
        """Read a path and return standard records."""


class ReaderRegistry:
    """Extension-to-reader registry; additional readers are registered as plugins."""

    def __init__(self) -> None:
        self._readers: dict[str, FileReader] = {}

    def register(self, reader: FileReader) -> None:
        if not isinstance(reader, FileReader):
            raise TypeError("Reader must expose 'extensions' and 'read(path)'")
        if not reader.extensions:
            raise ValueError("A reader must declare at least one extension")
        for extension in reader.extensions:
            normalized = extension.lower()
            if not normalized.startswith("."):
                raise ValueError(f"Extension must start with a dot: {extension!r}")
            if normalized in self._readers:
                raise ValueError(f"A reader is already registered for {normalized}")
            self._readers[normalized] = reader

    def get(self, path: Path) -> FileReader | None:
        return self._readers.get(path.suffix.lower())

    @property
    def supported_extensions(self) -> tuple[str, ...]:
        return tuple(sorted(self._readers))
