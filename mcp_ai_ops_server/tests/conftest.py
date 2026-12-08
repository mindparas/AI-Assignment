"""Test configuration: keep MCP unit tests deterministic and offline-safe."""

import os

os.environ["EMBEDDING_PROVIDER"] = "deterministic"
os.environ["STORAGE_BACKEND"] = "local"
