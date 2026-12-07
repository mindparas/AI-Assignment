from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path


def _resolve_judge_config(judge_provider: str = "auto", model_name: str | None = None) -> tuple[str, str, str, str]:
    """Return (provider_used, model, base_url, api_key) for OpenAI or Ollama."""
    openai_key = os.getenv("OPENAI_API_KEY", "").strip()
    provider = judge_provider.lower().strip()
    if provider == "auto":
        provider = "openai" if openai_key else "ollama"

    if provider == "openai":
        if not openai_key:
            raise RuntimeError("Set OPENAI_API_KEY in your .env file to use OpenAI as the judge.")
        model = model_name or os.getenv("RAGAS_JUDGE_MODEL", os.getenv("OPENAI_MODEL", "gpt-4o-mini"))
        base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
        return "openai", model, base_url, openai_key

    if provider == "ollama":
        model = model_name or os.getenv("OLLAMA_MODEL", "llama3.2:latest")
        base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1")
        api_key = os.getenv("OLLAMA_API_KEY", "ollama")
        return "ollama", model, base_url, api_key

    raise ValueError(f"Unsupported judge_provider: {judge_provider}. Use 'auto', 'openai', or 'ollama'.")


def run_ragas(
    records: list[dict],
    output_dir: Path,
    model_name: str | None = None,
    judge_provider: str = "auto",
) -> dict:
    """Run a RAGAS DiscreteMetric judge using OpenAI or local Ollama."""
    try:
        from openai import OpenAI
        from ragas.llms import llm_factory
        from ragas.metrics import DiscreteMetric
    except ImportError as exc:
        raise RuntimeError("Install optional dependencies first: pip install -r requirements-optional.txt") from exc

    provider_used, chosen_model, base_url, api_key = _resolve_judge_config(judge_provider, model_name)
    client = OpenAI(api_key=api_key, base_url=base_url)
    judge_llm = llm_factory(chosen_model, provider="openai", client=client)
    metric = DiscreteMetric(
        name="grounded_answer_quality",
        allowed_values=["pass", "fail"],
        prompt=(
            "Evaluate this RAG answer. Return pass only when the answer is relevant to the question, "
            "agrees with the reference answer, and is supported by the context. Otherwise return fail.\n\n"
            "Evaluation record:\n{response}\n\nReturn exactly pass or fail."
        ),
    )

    async def score_one(row: dict) -> dict:
        payload = json.dumps({
            "question": row.get("question", ""), "answer": row.get("answer", ""),
            "reference_answer": row.get("reference_answer", ""), "context": row.get("context", ""),
        }, ensure_ascii=False)
        result = await metric.ascore(llm=judge_llm, response=payload)
        return {"case_id": row.get("case_id"), "provider": row.get("provider"),
                "ragas_grounded_answer_quality": str(getattr(result, "value", result))}

    async def run_all() -> list[dict]:
        # Run sequentially so local Ollama doesn't get overloaded by parallel structured-output calls
        results: list[dict] = []
        for row in records:
            results.append(await score_one(row))
        return results

    scores = asyncio.run(run_all())
    output_dir.mkdir(parents=True, exist_ok=True)
    target = output_dir / "ragas_scores.json"
    target.write_text(json.dumps(scores, indent=2), encoding="utf-8")
    return {
        "framework": "RAGAS",
        "judge_provider": provider_used,
        "model": chosen_model,
        "count": len(scores),
        "scores": scores,
        "path": str(target),
    }


def run_deepeval(
    records: list[dict],
    output_dir: Path,
    limit: int = 20,
    judge_provider: str = "auto",
    model_name: str | None = None,
) -> dict:
    """Run DeepEval Answer Relevancy and Faithfulness metrics using OpenAI or local Ollama."""
    try:
        from deepeval.metrics import AnswerRelevancyMetric, FaithfulnessMetric
        from deepeval.test_case import LLMTestCase
    except ImportError as exc:
        raise RuntimeError("Install optional dependencies first: pip install -r requirements-optional.txt") from exc

    provider_used, chosen_model, base_url, _ = _resolve_judge_config(judge_provider, model_name)
    judge_model = None
    if provider_used == "ollama":
        from deepeval.models import OllamaModel

        ollama_root = base_url.removesuffix("/v1").removesuffix("/")
        judge_model = OllamaModel(model=chosen_model, base_url=ollama_root)

    chosen = records[:limit]
    output: list[dict] = []
    for row in chosen:
        context = row.get("context", "")
        test_case = LLMTestCase(
            input=row.get("question", ""),
            actual_output=row.get("answer", ""),
            expected_output=row.get("reference_answer", ""),
            retrieval_context=[context] if context else [],
        )
        relevancy = AnswerRelevancyMetric(threshold=None, model=judge_model, async_mode=False)
        faithfulness = FaithfulnessMetric(threshold=None, model=judge_model, async_mode=False)
        relevancy.measure(test_case)
        faithfulness.measure(test_case)
        output.append({
            "case_id": row.get("case_id"), "provider": row.get("provider"),
            "answer_relevancy": relevancy.score, "answer_relevancy_reason": relevancy.reason,
            "faithfulness": faithfulness.score, "faithfulness_reason": faithfulness.reason,
        })
    output_dir.mkdir(parents=True, exist_ok=True)
    target = output_dir / "deepeval_scores.json"
    target.write_text(json.dumps(output, indent=2, ensure_ascii=False), encoding="utf-8")
    return {
        "framework": "DeepEval",
        "judge_provider": provider_used,
        "model": chosen_model,
        "count": len(output),
        "scores": output,
        "path": str(target),
    }
