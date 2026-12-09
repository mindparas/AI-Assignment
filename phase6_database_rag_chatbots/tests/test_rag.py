import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from phase56.document_chat import DocumentationChatbot


def test_document_chat_returns_answer_with_citation():
    bot = DocumentationChatbot(ROOT / "data" / "docs")
    result = bot.ask("How many annual leave days do full-time employees get?")
    assert "18" in result["answer"]
    assert "leave_policy.md" in result["answer"]
    assert result["sources"]


def test_document_chat_says_unknown_without_context():
    bot = DocumentationChatbot(ROOT / "data" / "docs")
    result = bot.ask("What is the population of Mars in the year 2090?")
    assert result["answer"].startswith("I don't know")
    chat_result = bot.ask("How are you?")
    assert chat_result["answer"].startswith("I don't know")


def test_document_chat_handles_plurals_typos_synonyms_and_parameters():
    docs_dir = ROOT / "data" / "docs"
    bot = DocumentationChatbot(docs_dir, top_k=3, min_relevance=0.035, embedding_mode="tfidf")

    for q, expected_source in [
        ("count all leaves for year", "leave_policy.md"),
        ("expenses we do in a year", "expense_policy.md"),
        ("expences in a year", "expense_policy.md"),
        ("wifi reimbursement", "expense_policy.md"),
        ("receipt deadline", "expense_policy.md"),
        ("refund policy", "customer_support_guide.md"),
        ("customer support", "customer_support_guide.md"),
        ("expense policy", "expense_policy.md"),
        ("reimbursing for employee for expenses", "expense_policy.md"),
    ]:
        res = bot.ask(q)
        assert not res["answer"].startswith("I don't know"), f"Unexpected unknown for {q!r}"
        assert expected_source in res["sources"], f"Expected {expected_source} for {q!r}, got {res['sources']}"
        assert 1 <= len(res["contexts"]) <= 3

    strict_bot = DocumentationChatbot(docs_dir, top_k=2, min_relevance=0.95, embedding_mode="tfidf")
    strict_res = strict_bot.ask("wifi reimbursement")
    assert strict_res["answer"].startswith("I don't know")


def test_rag_pipeline_evaluation_uses_retrieved_context(tmp_path):
    import json
    from phase56.evaluator import run_rag_evaluation
    from phase56.providers import ExtractiveBaseline

    case = {
        "id": "G001",
        "question": "How many annual leave days do full-time employees receive?",
        "reference_answer": "Full-time employees receive 18 paid annual leave days per calendar year.",
        "expected_keywords": ["18", "paid", "annual", "leave", "days"],
        "context": "This field is not used by the RAG pipeline; it retrieves the real document chunks.",
    }
    run_id, records = run_rag_evaluation(
        [case], ROOT / "data" / "docs", ExtractiveBaseline(), tmp_path
    )
    assert records[0]["sources"]
    assert records[0]["context"]
    assert records[0]["accuracy"] > 0.5
    assert (tmp_path / "latest_rag_evaluation.json").exists()
