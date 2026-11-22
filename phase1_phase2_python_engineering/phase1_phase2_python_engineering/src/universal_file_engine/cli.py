"""Command-line entry point for the Universal File Processing Engine."""

from __future__ import annotations

import argparse
import json
import logging
from pathlib import Path

from universal_file_engine.config import get_settings
from universal_file_engine.engine import FileProcessingEngine
from universal_file_engine.exceptions import FileEngineError
from universal_file_engine.logging_config import configure_logging


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Normalize CSV, JSON, or TXT files.")
    parser.add_argument("input", type=Path, help="Input file (.csv, .json, or .txt)")
    parser.add_argument(
        "output",
        type=Path,
        nargs="?",
        help="Destination file (defaults to APP_OUTPUT_DIR/<input>.normalized.<format>)",
    )
    parser.add_argument("--format", choices=("json", "csv"), default="json")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    settings = get_settings()
    configure_logging(settings.log_level)
    try:
        output_path = args.output or (
            settings.output_dir / f"{args.input.stem}.normalized.{args.format}"
        )
        result = FileProcessingEngine(max_file_size_mb=settings.max_file_size_mb).process(
            args.input, output_path, args.format
        )
        print(json.dumps(result.model_dump(mode="json", exclude={"records"}), indent=2))
        return 0
    except FileEngineError as exc:
        logging.getLogger(__name__).error("Processing failed: %s", exc)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
