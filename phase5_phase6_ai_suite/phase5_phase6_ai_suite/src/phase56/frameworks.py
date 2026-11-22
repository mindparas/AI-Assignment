from __future__ import annotations

import asyncio
import json
import os
from pathlib import Path


def run_ragas(records: list[dict], output_dir: Path, model_name: str | None = None) -> dict:
    """Run a RAGAS DiscreteMetric judge. Requires RAGAS + OpenAI SDK and a configured judge key."""
    try:
        from openai import OpenAI
        from ragas.llms import llm_factory
        from ragas.metrics import DiscreteMetric
    except ImportError as exc:
        raise RuntimeError("Install optional dependencies first: pip install -r requirements-optional.txt") from exc

    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key:
        raise RuntimeError("Set OPENAI_API_KEY in your .env file to run the RAGAS LLM judge.")
    chosen_model = model_name or os.getenv("RAGAS_JUDGE_MODEL", os.getenv("OPENAI_MODEL", "gpt-6-mini"))
    client = OpenAI(api_key=api_key, base_url=os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1"))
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
        return await asyncio.gather(*(score_one(row) for row in records))

    scores = asyncio.run(run_all())
    output_dir.mkdir(parents=True, exist_ok=True)
    target = output_dir / "ragas_scores.json"
    target.write_text(json.dumps(scores, indent=2), encoding="utf-8")
    return {"framework": "RAGAS", "model": chosen_model, "count": len(scores),
            "scores": scores, "path": str(target)}


def run_deepeval(records: list[dict], output_dir: Path, limit: int = 20) -> dict:
    """Run DeepEval Answer Relevancy and Faithfulness metrics against recorded model outputs."""
    try:
        from deepeval.metrics import AnswerRelevancyMetric, FaithfulnessMetric
        from deepeval.test_case import LLMTestCase
    except ImportError as exc:
        raise RuntimeError("Install optional dependencies first: pip install -r requirements-optional.txt") from exc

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
        relevancy = AnswerRelevancyMetric(threshold=None, async_mode=False)
        faithfulness = FaithfulnessMetric(threshold=None, async_mode=False)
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
    return {"framework": "DeepEval", "count": len(output), "scores": output, "path": str(target)}
