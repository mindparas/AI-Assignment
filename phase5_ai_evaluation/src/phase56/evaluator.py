from __future__ import annotations

import csv
import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Iterable

from .providers import TextGenerator
from .text_utils import keyword_scores, lexical_relevance


def load_golden_dataset(path: Path) -> list[dict]:
    rows: list[dict] = []
    with path.open("r", encoding="utf-8") as handle:
        for line_no, line in enumerate(handle, 1):
            if line.strip():
                row = json.loads(line)
                required = {"id", "question", "reference_answer", "expected_keywords", "context"}
                missing = required - row.keys()
                if missing:
                    raise ValueError(f"Dataset line {line_no} is missing {sorted(missing)}")
                rows.append(row)
    return rows


def score_answer(question: str, answer: str, expected_keywords: list[str]) -> dict[str, float]:
    precision, recall, f1 = keyword_scores(answer, expected_keywords)
    relevance = lexical_relevance(question, answer)
    return {"accuracy": round(recall, 4), "keyword_precision": round(precision, 4),
            "keyword_f1": round(f1, 4), "relevance": round(relevance, 4)}


def run_evaluation(cases: list[dict], generators: Iterable[TextGenerator], output_dir: Path) -> tuple[str, list[dict]]:
    output_dir.mkdir(parents=True, exist_ok=True)
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    records: list[dict] = []
    for generator in generators:
        for case in cases:
            # Identical question + evidence is supplied to every provider.
            result = generator.generate(case["question"], case["context"], case["reference_answer"])
            metrics = score_answer(case["question"], result.answer, case["expected_keywords"])
            records.append({
                "run_id": run_id, "case_id": case["id"], "provider": result.provider,
                "model": result.model, "question": case["question"],
                "reference_answer": case["reference_answer"], "answer": result.answer,
                "context": case["context"], "latency_seconds": round(result.latency_seconds, 4),
                "prompt_tokens": result.prompt_tokens, "completion_tokens": result.completion_tokens,
                "cost_usd": round(result.cost_usd, 8), "failed": result.failed,
                "error": result.error, **metrics,
            })
    json_path = output_dir / f"evaluation_{run_id}.json"
    csv_path = output_dir / f"evaluation_{run_id}.csv"
    json_path.write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")
    if records:
        with csv_path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(records[0].keys()))
            writer.writeheader()
            writer.writerows(records)
    latest = output_dir / "latest_evaluation.json"
    latest.write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")
    return run_id, records


def run_rag_evaluation(cases: list[dict], docs_dir: Path, generator: TextGenerator,
                      output_dir: Path, embedding_mode: str = "tfidf") -> tuple[str, list[dict]]:
    """Evaluate the real retriever+generator path against the same golden questions."""
    import time
    from .document_chat import DocumentationChatbot

    output_dir.mkdir(parents=True, exist_ok=True)
    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "_rag"
    chatbot = DocumentationChatbot(docs_dir, generator=generator, embedding_mode=embedding_mode)
    records: list[dict] = []
    for case in cases:
        started = time.perf_counter()
        response = chatbot.ask(case["question"])
        elapsed = time.perf_counter() - started
        answer = response.get("answer", "")
        # Remove the appended citation footer before lexical answer scoring.
        scored_answer = answer.split("\n\nSources:", 1)[0]
        metrics = score_answer(case["question"], scored_answer, case["expected_keywords"])
        retrieved_context = "\n\n---\n\n".join(response.get("contexts", []))
        records.append({
            "run_id": run_id, "case_id": case["id"], "provider": generator.name,
            "model": generator.model, "question": case["question"],
            "reference_answer": case["reference_answer"], "answer": answer,
            "context": retrieved_context, "sources": response.get("sources", []),
            "retrieval_relevance": response.get("relevance", 0.0),
            "latency_seconds": round(response.get("latency_seconds", elapsed), 4),
            "end_to_end_seconds": round(elapsed, 4),
            "prompt_tokens": response.get("prompt_tokens", 0),
            "completion_tokens": response.get("completion_tokens", 0),
            "cost_usd": response.get("cost_usd", 0.0),
            "failed": response.get("failed", False), "error": response.get("error", ""),
            **metrics,
        })
    json_path = output_dir / f"rag_evaluation_{run_id}.json"
    csv_path = output_dir / f"rag_evaluation_{run_id}.csv"
    json_path.write_text(json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")
    if records:
        with csv_path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(records[0].keys()))
            writer.writeheader()
            writer.writerows(records)
    (output_dir / "latest_rag_evaluation.json").write_text(
        json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return run_id, records


def aggregate_results(records: list[dict]) -> list[dict]:
    grouped: dict[str, list[dict]] = {}
    for row in records:
        grouped.setdefault(row["provider"], []).append(row)
    summary = []
    for provider, rows in grouped.items():
        n = len(rows) or 1
        summary.append({
            "provider": provider,
            "model": rows[0].get("model", ""),
            "accuracy": round(sum(r["accuracy"] for r in rows) / n, 4),
            "relevance": round(sum(r["relevance"] for r in rows) / n, 4),
            "avg_latency_seconds": round(sum(r["latency_seconds"] for r in rows) / n, 4),
            "total_cost_usd": round(sum(r["cost_usd"] for r in rows), 6),
            "failure_rate": round(sum(bool(r["failed"]) for r in rows) / n, 4),
            "cases": len(rows),
        })
    return sorted(summary, key=lambda item: (item["failure_rate"], -item["accuracy"]))
