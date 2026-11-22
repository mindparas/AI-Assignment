from pathlib import Path

from learning_lab.llm.benchmark import _extract_final_number
from learning_lab.ml.customer_segmentation import segment_customers
from learning_lab.ml.email_priority import predict_email, train_email_priority
from learning_lab.similarity.demo import run_similarity_demo

ROOT = Path(__file__).resolve().parents[1]


def test_email_model_trains_and_predicts(tmp_path):
    metrics = train_email_priority(output_dir=tmp_path / "email")
    assert 0.0 <= metrics["macro_f1"] <= 1.0
    assert metrics["test_rows"] > 0
    assert (tmp_path / "email" / "confusion_matrix.png").exists()
    prediction = predict_email(
        "URGENT production outage. Customer payments are failing and must be fixed immediately.",
        model_path=tmp_path / "email" / "email_priority_model.joblib",
    )
    assert prediction in {"High", "Medium", "Low"}


def test_customer_segmentation_creates_actionable_segments(tmp_path):
    result = segment_customers(output_dir=tmp_path / "customers")
    assert 2 <= result["selected_k"] <= 8
    assert result["customers"] > 0
    assert (tmp_path / "customers" / "segment_business_summary.csv").exists()


def test_similarity_demo_always_returns_tfidf(tmp_path):
    result = run_similarity_demo(output_dir=tmp_path / "similarity")
    assert len(result["documents"]) >= 2
    assert all("tfidf_cosine_similarity" in item for item in result["documents"])


def test_numeric_answer_extraction():
    assert _extract_final_number("42") == "42"
    assert _extract_final_number("The answer is 1,250.") == "1250"
    assert _extract_final_number("No number here") is None
