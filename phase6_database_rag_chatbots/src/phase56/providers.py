from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import asdict, dataclass
from typing import Protocol

from .text_utils import rough_token_count


@dataclass
class GenerationResult:
    provider: str
    model: str
    answer: str
    latency_seconds: float
    prompt_tokens: int = 0
    completion_tokens: int = 0
    cost_usd: float = 0.0
    failed: bool = False
    error: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


class TextGenerator(Protocol):
    name: str
    model: str

    def generate(self, question: str, context: str, reference_answer: str = "") -> GenerationResult: ...


class ExtractiveBaseline:
    """Transparent offline baseline: returns the supplied evidence, not an LLM answer."""
    name = "extractive_baseline"
    model = "context-only-baseline"

    def generate(self, question: str, context: str, reference_answer: str = "") -> GenerationResult:
        start = time.perf_counter()
        answer = context.strip() or "I don't know based on the supplied context."
        elapsed = time.perf_counter() - start
        prompt_tokens = rough_token_count(question + "\n" + context)
        return GenerationResult(self.name, self.model, answer, elapsed, prompt_tokens,
                                rough_token_count(answer), 0.0)


class OpenAICompatibleGenerator:
    """Calls an OpenAI-compatible /chat/completions endpoint using the stdlib."""
    def __init__(self, name: str, base_url: str, api_key: str, model: str,
                 input_price_per_million: float = 0.0, output_price_per_million: float = 0.0,
                 timeout: int = 90):
        self.name = name
        self.base_url = base_url.rstrip("/")
        self.api_key = api_key
        self.model = model
        self.input_price = input_price_per_million
        self.output_price = output_price_per_million
        self.timeout = timeout

    def generate(self, question: str, context: str, reference_answer: str = "") -> GenerationResult:
        system = (
            "Answer the user using only the supplied context. Do not invent facts. "
            "If the user asks to count, list, or summarize items (such as leave allowances or limits), "
            "extract every relevant number and category from the context, list each item clearly "
            "(noting which are annual quotas and which are event-based or statutory), and compute totals for the items that can be summed. "
            "Treat closely related terms as equivalent when supported by the context (e.g., WiFi = broadband internet, stipend = allowance or reimbursement). "
            "Never say 'I don't know' when the context contains relevant facts about the topic; share the exact facts present in the context. "
            "Only if the context truly has no information related to the question at all, say: I don't know based on the provided context. "
            "Keep your answer brief and direct (2-5 short bullet points or 2-3 sentences max) and include source filenames in square brackets when shown in the context."
        )
        return self.generate_with_system(question, context, system)

    def generate_with_system(self, question: str, context: str, system_prompt: str) -> GenerationResult:
        user = f"QUESTION:\n{question}\n\nCONTEXT:\n{context}"
        payload = {
            "model": self.model,
            "messages": [{"role": "system", "content": system_prompt}, {"role": "user", "content": user}],
            "temperature": 0,
        }
        if self.name == "ollama":
            payload["reasoning_effort"] = "none"
            payload["max_tokens"] = 250
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        request = urllib.request.Request(
            f"{self.base_url}/chat/completions", data=json.dumps(payload).encode("utf-8"),
            headers=headers, method="POST"
        )
        start = time.perf_counter()
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                data = json.loads(response.read().decode("utf-8"))
            elapsed = time.perf_counter() - start
            answer = data["choices"][0]["message"].get("content", "") or ""
            usage = data.get("usage") or {}
            prompt_tokens = int(usage.get("prompt_tokens") or rough_token_count(user))
            completion_tokens = int(usage.get("completion_tokens") or rough_token_count(answer))
            cost = (prompt_tokens * self.input_price + completion_tokens * self.output_price) / 1_000_000
            return GenerationResult(self.name, self.model, answer.strip(), elapsed,
                                    prompt_tokens, completion_tokens, cost)
        except (urllib.error.URLError, TimeoutError, KeyError, ValueError, json.JSONDecodeError) as exc:
            elapsed = time.perf_counter() - start
            return GenerationResult(self.name, self.model, "", elapsed, failed=True,
                                    error=f"{type(exc).__name__}: {exc}")


def configured_generators(include_baseline: bool = True) -> dict[str, TextGenerator]:
    """Return only providers whose credentials/configuration are present, plus offline baseline."""
    generators: dict[str, TextGenerator] = {}
    if include_baseline:
        generators["extractive_baseline"] = ExtractiveBaseline()

    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if api_key:
        generators["openai"] = OpenAICompatibleGenerator(
            "openai", os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1"), api_key,
            os.getenv("OPENAI_MODEL", "gpt-6-mini"),
            float(os.getenv("OPENAI_INPUT_PRICE_PER_MILLION", "0")),
            float(os.getenv("OPENAI_OUTPUT_PRICE_PER_MILLION", "0")),
            int(os.getenv("LLM_TIMEOUT_SECONDS", "90")),
        )

    if os.getenv("ENABLE_OLLAMA", "false").lower() in {"true", "1", "yes"}:
        generators["ollama"] = OpenAICompatibleGenerator(
            "ollama", os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1"),
            os.getenv("OLLAMA_API_KEY", "ollama"), os.getenv("OLLAMA_MODEL", "qwen3.5:0.8b"),
            0.0, 0.0, int(os.getenv("LLM_TIMEOUT_SECONDS", "120")),
        )
    return generators
