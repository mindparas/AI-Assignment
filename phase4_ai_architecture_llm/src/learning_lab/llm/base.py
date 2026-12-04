"""Provider-neutral LLM contracts and result object."""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass


@dataclass(frozen=True)
class GenerationResult:
    provider: str
    model: str
    text: str
    prompt_tokens: int | None
    completion_tokens: int | None
    latency_seconds: float
    cost_usd: float
    provider_duration_seconds: float | None = None

    @property
    def total_tokens(self) -> int | None:
        if self.prompt_tokens is None or self.completion_tokens is None:
            return None
        return self.prompt_tokens + self.completion_tokens

    def to_dict(self) -> dict:
        result = asdict(self)
        result["total_tokens"] = self.total_tokens
        return result


class LLMProvider(ABC):
    """Small interface shared by every model provider."""

    name: str

    @abstractmethod
    def generate(self, prompt: str, system_prompt: str | None = None) -> GenerationResult:
        raise NotImplementedError
