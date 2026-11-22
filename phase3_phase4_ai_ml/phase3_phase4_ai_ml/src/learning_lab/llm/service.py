"""Configuration-only provider switching, metrics, and call logging."""
from __future__ import annotations

import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

from learning_lab.config import ROOT_DIR, Settings
from learning_lab.llm.base import GenerationResult
from learning_lab.llm.providers import OllamaProvider, OpenAIProvider


class LLMService:
    def __init__(self, provider_name: str | None = None, log_path: Path | None = None) -> None:
        self.settings = Settings.load()
        self.provider_name = self.settings.validate_provider(provider_name)
        self.provider = OpenAIProvider(self.settings) if self.provider_name == "openai" else OllamaProvider(self.settings)
        self.log_path = log_path or ROOT_DIR / "logs" / "llm_calls.jsonl"
        self.log_path.parent.mkdir(parents=True, exist_ok=True)

    def generate(self, prompt: str, system_prompt: str | None = None) -> GenerationResult:
        if not prompt.strip():
            raise ValueError("Prompt cannot be empty.")
        result = self.provider.generate(prompt, system_prompt)
        record = {
            "timestamp_utc": datetime.now(timezone.utc).isoformat(),
            "prompt_sha256": hashlib.sha256(prompt.encode("utf-8")).hexdigest(),
            "prompt_characters": len(prompt),
            **result.to_dict(),
        }
        with self.log_path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(record, ensure_ascii=False) + "\n")
        return result
