import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from phase56.evaluator import aggregate_results, load_golden_dataset, run_evaluation, score_answer
from phase56.providers import GenerationResult


class FakeGenerator:
    name = "fake"
    model = "test-model"

    def generate(self, question, context, reference_answer=""):
        return GenerationResult(self.name, self.model, reference_answer, 0.01, 5, 6, 0.0)


def test_golden_dataset_has_40_cases_and_required_fields():
    rows = load_golden_dataset(ROOT / "data" / "golden_dataset.jsonl")
    assert len(rows) == 40
    assert all(row["question"] and row["context"] and row["expected_keywords"] for row in rows)


def test_keyword_score_perfect_match():
    score = score_answer("test question", "18 annual paid leave days", ["18", "annual", "paid", "leave", "days"])
    assert score["accuracy"] == 1.0
    assert score["keyword_f1"] == 1.0


def test_evaluation_writes_json_and_csv(tmp_path):
    cases = [{"id": "G001", "question": "What is the annual allowance?", "reference_answer": "18 annual leave days",
              "expected_keywords": ["18", "annual", "leave", "days"], "context": "Policy says 18 annual leave days."}]
    run_id, records = run_evaluation(cases, [FakeGenerator()], tmp_path)
    assert len(records) == 1
    assert (tmp_path / f"evaluation_{run_id}.json").exists()
    assert (tmp_path / f"evaluation_{run_id}.csv").exists()
    assert aggregate_results(records)[0]["accuracy"] == 1.0
