from __future__ import annotations

from pathlib import Path


def ingest_uploaded_file(filename: str, raw_bytes: bytes, destination: Path) -> Path:
    """Save a user document into the local corpus. Supports Markdown, text and PDF."""
    suffix = Path(filename).suffix.lower()
    if suffix not in {".md", ".txt", ".pdf"}:
        raise ValueError("Only .md, .txt and .pdf files are supported.")
    destination.mkdir(parents=True, exist_ok=True)
    safe_name = Path(filename).name.replace("..", "_")
    target = destination / safe_name
    if suffix in {".md", ".txt"}:
        target.write_bytes(raw_bytes)
    else:
        try:
            from pypdf import PdfReader
            from io import BytesIO
        except ImportError as exc:
            raise RuntimeError("Install pypdf to ingest PDF files: pip install pypdf") from exc
        reader = PdfReader(BytesIO(raw_bytes))
        text = "\n\n".join(page.extract_text() or "" for page in reader.pages)
        target = target.with_suffix(".txt")
        target.write_text(text, encoding="utf-8")
    return target
