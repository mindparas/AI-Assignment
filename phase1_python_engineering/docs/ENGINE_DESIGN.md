# Universal File Processing Engine — design

## Standard contract

Every reader converts its input into `list[dict[str, Any]]`. The engine then applies format-independent normalization and optionally writes the normalized records as JSON or CSV. The `ProcessingResult` metadata describes the source, record count, and processing time.

## Architecture

```text
CLI / Python caller
       |
FileProcessingEngine
       |
ReaderRegistry ---- built-in readers: CSV / JSON / TXT
       |             external entry-point plugins
       v
standard records -> normalize_records -> JSON / CSV exporter
```

## Extension without modifying existing engine code

1. Implement a reader exposing `extensions: tuple[str, ...]` and `read(path) -> list[dict]`.
2. Package it as a Python distribution.
3. Register the class using the entry-point group `universal_file_engine.readers`.
4. Install the plugin. The engine discovers it using Python package metadata at startup.

An example Markdown reader is in `examples/plugins/markdown_plugin`. Install it with:

```bash
python -m pip install -e examples/plugins/markdown_plugin
file-engine examples/data/plugin_demo.md output/plugin_demo.json
```

The engine and existing readers do not need to be edited. A plugin must be trusted code because Python imports and executes it in the application process.

## Error handling and operational controls

- Missing paths, invalid encodings, malformed JSON, unsupported extensions, and output failures produce domain-specific exceptions.
- The engine rejects files above the configured maximum size before reading them.
- Logs go to the console and a rotating `logs/application.log` file.
- Environment configuration is validated using Pydantic Settings. Production mode cannot run with debug enabled.
- CSV/JSON/TXT are decoded as UTF-8; CSV also accepts a UTF-8 BOM.

## Current scope and limits

The initial engine materializes records in memory for straightforward transformations and CSV field discovery. For multi-gigabyte or streaming workloads, introduce iterator-based readers and streaming exporters, then define limits and back-pressure. Do not treat this learning starter as a hardened multi-tenant upload service without authentication, malware scanning, quotas, and deployment-specific security controls.
