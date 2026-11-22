from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest

from universal_file_engine.engine import FileProcessingEngine
from universal_file_engine.exceptions import InvalidInputError, UnsupportedFileTypeError
from universal_file_engine.readers.base import ReaderRegistry


@pytest.fixture
def engine() -> FileProcessingEngine:
    return FileProcessingEngine(discover_plugins=False)


def test_reads_and_normalizes_csv(tmp_path: Path, engine: FileProcessingEngine) -> None:
    source = tmp_path / "input.csv"
    source.write_text("name,notes\n Alice ,  hello  \n", encoding="utf-8")
    result = engine.process(source)
    assert result.record_count == 1
    assert result.records == [{"name": "Alice", "notes": "hello"}]
    assert result.source_type == "csv"


def test_reads_json_object_and_preserves_nested_values(tmp_path: Path, engine: FileProcessingEngine) -> None:
    source = tmp_path / "input.json"
    source.write_text('{"name":" Alice ","tags":[" x ","y"]}', encoding="utf-8")
    result = engine.process(source)
    assert result.records == [{"name": "Alice", "tags": ["x", "y"]}]


def test_reads_txt_one_record_per_line(tmp_path: Path, engine: FileProcessingEngine) -> None:
    source = tmp_path / "input.txt"
    source.write_text(" first line  \nsecond line\n", encoding="utf-8")
    result = engine.process(source)
    assert result.records == [
        {"line_number": 1, "text": "first line"},
        {"line_number": 2, "text": "second line"},
    ]


def test_exports_json(tmp_path: Path, engine: FileProcessingEngine) -> None:
    source = tmp_path / "input.txt"
    target = tmp_path / "out" / "result.json"
    source.write_text("hello\nworld", encoding="utf-8")
    engine.process(source, target, "json")
    assert json.loads(target.read_text(encoding="utf-8"))[1]["text"] == "world"


def test_exports_csv(tmp_path: Path, engine: FileProcessingEngine) -> None:
    source = tmp_path / "input.json"
    target = tmp_path / "result.csv"
    source.write_text('[{"name":"Ada","score":9},{"name":"Lin","score":10}]', encoding="utf-8")
    engine.process(source, target, "csv")
    with target.open(encoding="utf-8", newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert rows == [{"name": "Ada", "score": "9"}, {"name": "Lin", "score": "10"}]


def test_rejects_unsupported_extension(tmp_path: Path, engine: FileProcessingEngine) -> None:
    source = tmp_path / "input.xml"
    source.write_text("<root />", encoding="utf-8")
    with pytest.raises(UnsupportedFileTypeError):
        engine.process(source)


def test_rejects_missing_file(tmp_path: Path, engine: FileProcessingEngine) -> None:
    with pytest.raises(InvalidInputError):
        engine.process(tmp_path / "missing.csv")


def test_new_reader_can_be_added_without_engine_changes(tmp_path: Path) -> None:
    class CustomReader:
        extensions = (".custom",)

        def read(self, path: Path):
            return [{"custom_text": path.read_text(encoding="utf-8")}]

    registry = ReaderRegistry()
    engine = FileProcessingEngine(registry=registry, discover_plugins=False)
    registry.register(CustomReader())
    source = tmp_path / "input.custom"
    source.write_text("extension point works", encoding="utf-8")
    result = engine.process(source)
    assert result.records == [{"custom_text": "extension point works"}]


def test_reader_registry_rejects_duplicate_extensions() -> None:
    class ReaderA:
        extensions = (".dup",)

        def read(self, path: Path):
            return []

    class ReaderB(ReaderA):
        pass

    registry = ReaderRegistry()
    registry.register(ReaderA())
    with pytest.raises(ValueError):
        registry.register(ReaderB())


def test_rejects_file_over_configured_size(tmp_path: Path) -> None:
    source = tmp_path / "large.txt"
    source.write_text("x" * 30, encoding="utf-8")
    engine = FileProcessingEngine(discover_plugins=False, max_file_size_mb=1)
    engine.max_file_size_bytes = 10
    with pytest.raises(InvalidInputError, match="size limit"):
        engine.process(source)
