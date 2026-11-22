"""Central logging configuration with rotating local log files."""

from __future__ import annotations

import logging
import logging.handlers
from pathlib import Path


def configure_logging(level: str = "INFO", log_dir: Path = Path("logs")) -> None:
    """Configure concise console logs and a rotating application log."""

    log_dir.mkdir(parents=True, exist_ok=True)
    root = logging.getLogger()
    root.setLevel(getattr(logging, level.upper(), logging.INFO))

    # Avoid duplicate handlers when the app is reloaded by a development server.
    if getattr(root, "_file_engine_configured", False):
        return

    formatter = logging.Formatter(
        "%(asctime)s | %(levelname)s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    console = logging.StreamHandler()
    console.setFormatter(formatter)
    file_handler = logging.handlers.RotatingFileHandler(
        log_dir / "application.log", maxBytes=2_000_000, backupCount=3, encoding="utf-8"
    )
    file_handler.setFormatter(formatter)
    root.addHandler(console)
    root.addHandler(file_handler)
    setattr(root, "_file_engine_configured", True)
