"""Compare providers using a small exact-match benchmark."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pandas as pd

from learning_lab.config import ROOT_DIR
from learning_lab.llm.service import LLMService

SYSTEM_PROMPT = "Solve the task. Return only the final answer requested. Do not include an explanation."


def _extract_final_number(text: str) -> str | None:
    cleaned = text.replace(",", "")
    matches = re.findall(r"(?<![A-Za-z])[-+]?(?:\d+\.?\d*|\.\d+)", cleaned)
    return matches[-1].rstrip(".") if matches else None


def run_llm_benchmark(
    providers: list[str] | None = None,
    benchmark_path: Path | None = None,
    output_dir: Path | None = None,
    limit: int | None = None,
) -> dict[str, Any]:
    providers = providers or ["openai", "ollama"]
    benchmark_path = benchmark_path or ROOT_DIR / "data" / "llm_benchmark.json"
    output_dir = output_dir or ROOT_DIR / "outputs" / "llm_benchmark"
    output_dir.mkdir(parents=True, exist_ok=True)
    cases = json.loads(benchmark_path.read_text(encoding="utf-8"))
    if limit:
        cases = cases[:limit]
    if not cases:
        raise ValueError("The benchmark dataset is empty.")

    all_rows: list[dict[str, Any]] = []
    summaries: list[dict[str, Any]] = []
    for provider_name in providers:
        provider_rows = []
        try:
            service = LLMService(provider_name=provider_name)
        except Exception as exc:
            summaries.append({"provider": provider_name, "status": "configuration_error", "error": str(exc)})
            continue
        for case in cases:
            try:
                result = service.generate(case["prompt"], system_prompt=SYSTEM_PROMPT)
                predicted = _extract_final_number(result.text)
                row = {
                    "provider": provider_name,
                    "model": result.model,
                    "case_id": case["id"],
                    "expected": case["expected"],
                    "predicted": predicted,
                    "correct": predicted == str(case["expected"]),
                    "response": result.text,
                    "prompt_tokens": result.prompt_tokens,
                    "completion_tokens": result.completion_tokens,
                    "latency_seconds": round(result.latency_seconds, 4),
                    "cost_usd": result.cost_usd,
                }
            except Exception as exc:
                row = {
                    "provider": provider_name,
                    "model": None,
                    "case_id": case["id"],
                    "expected": case["expected"],
                    "predicted": None,
                    "correct": False,
                    "response": None,
                    "prompt_tokens": None,
                    "completion_tokens": None,
                    "latency_seconds": None,
                    "cost_usd": None,
                    "error": f"{type(exc).__name__}: {exc}",
                }
            provider_rows.append(row)
            all_rows.append(row)

        successful = [row for row in provider_rows if row.get("error") is None]
        if successful:
            accuracy = sum(bool(row["correct"]) for row in successful) / len(successful)
            latency_values = [row["latency_seconds"] for row in successful if row["latency_seconds"] is not None]
            token_values = [row["prompt_tokens"] + row["completion_tokens"] for row in successful if row["prompt_tokens"] is not None and row["completion_tokens"] is not None]
            cost_values = [row["cost_usd"] for row in successful if row["cost_usd"] is not None]
            summaries.append({
                "provider": provider_name,
                "model": successful[0]["model"],
                "status": "completed",
                "cases_completed": len(successful),
                "accuracy": round(accuracy, 4),
                "average_latency_seconds": round(sum(latency_values) / len(latency_values), 4) if latency_values else None,
                "average_total_tokens": round(sum(token_values) / len(token_values), 2) if token_values else None,
                "total_estimated_cost_usd": round(sum(cost_values), 8) if cost_values else None,
            })
        else:
            summaries.append({"provider": provider_name, "status": "failed", "cases_completed": 0})

    pd.DataFrame(all_rows).to_csv(output_dir / "benchmark_responses.csv", index=False)
    pd.DataFrame(summaries).to_csv(output_dir / "provider_comparison.csv", index=False)
    report = {
        "benchmark": "10 deterministic numeric reasoning tasks; accuracy is exact-match on the final numeric answer.",
        "note": "Latency is measured from the client. OpenAI cost is estimated from configured per-million token rates. Ollama API cost is recorded as $0 and excludes electricity/hardware.",
        "providers": summaries,
        "responses_file": str(output_dir / "benchmark_responses.csv"),
    }
    (output_dir / "benchmark_summary.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    print("\nLLM PROVIDER COMPARISON")
    print(pd.DataFrame(summaries).to_string(index=False))
    print(f"\nSaved outputs to: {output_dir}")
    return report
