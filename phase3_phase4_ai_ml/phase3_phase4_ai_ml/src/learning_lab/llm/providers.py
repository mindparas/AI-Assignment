"""Hosted OpenAI and local Ollama provider implementations."""
from __future__ import annotations

import json
import time
import urllib.error
import urllib.request
from typing import Any

from learning_lab.config import Settings
from learning_lab.llm.base import GenerationResult, LLMProvider


class OpenAIProvider(LLMProvider):
    name = "openai"

    def __init__(self, settings: Settings) -> None:
        if not settings.openai_api_key:
            raise ValueError("OPENAI_API_KEY is not configured.")
        try:
            from openai import OpenAI
        except ImportError as exc:
            raise RuntimeError("The OpenAI SDK is missing. Install project dependencies with pip install -e .") from exc
        self.settings = settings
        self.model = settings.openai_model
        self.client = OpenAI(api_key=settings.openai_api_key, timeout=settings.request_timeout_seconds)

    def generate(self, prompt: str, system_prompt: str | None = None) -> GenerationResult:
        start = time.perf_counter()
        response = self.client.responses.create(
            model=self.model,
            instructions=system_prompt or "You are a helpful assistant. Be clear and accurate.",
            input=prompt,
            max_output_tokens=self.settings.max_output_tokens,
        )
        latency = time.perf_counter() - start
        usage = getattr(response, "usage", None)
        input_tokens = getattr(usage, "input_tokens", None) if usage is not None else None
        output_tokens = getattr(usage, "output_tokens", None) if usage is not None else None
        input_tokens = int(input_tokens) if input_tokens is not None else None
        output_tokens = int(output_tokens) if output_tokens is not None else None
        cost = 0.0
        if input_tokens is not None and output_tokens is not None:
            cost = (
                input_tokens * self.settings.openai_input_usd_per_million
                + output_tokens * self.settings.openai_output_usd_per_million
            ) / 1_000_000
        return GenerationResult(
            provider=self.name,
            model=self.model,
            text=str(getattr(response, "output_text", "") or "").strip(),
            prompt_tokens=input_tokens,
            completion_tokens=output_tokens,
            latency_seconds=latency,
            cost_usd=cost,
        )


class OllamaProvider(LLMProvider):
    name = "ollama"

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.model = settings.ollama_model
        self.endpoint = f"{settings.ollama_base_url}/api/chat"

    def generate(self, prompt: str, system_prompt: str | None = None) -> GenerationResult:
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {"temperature": 0, "num_predict": self.settings.max_output_tokens},
        }
        request = urllib.request.Request(
            self.endpoint,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        start = time.perf_counter()
        try:
            with urllib.request.urlopen(request, timeout=self.settings.request_timeout_seconds) as response:
                body = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            details = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"Ollama returned HTTP {exc.code}: {details[:600]}") from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(
                f"Could not connect to Ollama at {self.settings.ollama_base_url}. "
                "Install/start Ollama and make sure the configured model has been pulled."
            ) from exc
        latency = time.perf_counter() - start

        message: dict[str, Any] = body.get("message") or {}
        prompt_tokens = body.get("prompt_eval_count")
        completion_tokens = body.get("eval_count")
        total_duration = body.get("total_duration")
        provider_duration = float(total_duration) / 1_000_000_000 if total_duration is not None else None
        return GenerationResult(
            provider=self.name,
            model=str(body.get("model") or self.model),
            text=str(message.get("content") or "").strip(),
            prompt_tokens=int(prompt_tokens) if prompt_tokens is not None else None,
            completion_tokens=int(completion_tokens) if completion_tokens is not None else None,
            latency_seconds=latency,
            cost_usd=0.0,  # Local inference has no per-token API bill; electricity is not estimated.
            provider_duration_seconds=provider_duration,
        )
