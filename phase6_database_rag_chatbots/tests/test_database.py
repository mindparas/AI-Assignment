import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from phase56.database import initialize_database, run_readonly_query
from phase56.database_chat import ask_database, rule_based_sql


def test_seeded_database_and_read_only_query(tmp_path):
    path = initialize_database(tmp_path / "business.db")
    columns, rows = run_readonly_query(path, "SELECT name, city FROM customers ORDER BY id LIMIT 3")
    assert columns == ["name", "city"]
    assert len(rows) == 3


def test_rule_based_database_chat(tmp_path):
    path = initialize_database(tmp_path / "business.db")
    result = ask_database("Show all customers in Ahmedabad", path)
    assert result["ok"] is True
    assert len(result["rows"]) == 3
    assert "LIMIT 100" in result["sql"]


def test_unknown_question_does_not_guess_sql(tmp_path):
    path = initialize_database(tmp_path / "business.db")
    result = ask_database("What is the weather today?", path)
    assert result["ok"] is False
    assert result["sql"] == ""


def test_write_operation_is_politely_refused(tmp_path):
    path = initialize_database(tmp_path / "business.db")
    for q in [
        "In customer table u have to delete Diya Patel",
        "Update Diya Patel city to Mumbai",
        "Drop table customers",
    ]:
        result = ask_database(q, path)
        assert result["ok"] is False
        assert result.get("refused") is True
        assert result["sql"] == ""
        assert "not permitted" in result["error"].lower()


def test_table_list_question_returns_allowed_schema(tmp_path):
    path = initialize_database(tmp_path / "business.db")
    result = ask_database("what all tables are there ?", path)
    assert result["ok"] is True
    assert result["row_count"] == 4
    table_names = [row[0] for row in result["rows"]]
    assert set(table_names) == {"customers", "products", "orders", "support_tickets"}


def test_fuzzy_typo_correction_finds_city_and_customer(tmp_path):
    path = initialize_database(tmp_path / "business.db")
    res = ask_database("Show all customers from ahemdabad", path)
    assert res["ok"] is True
    assert res["row_count"] == 3


def test_fuzzy_schema_typo_count_customers(tmp_path):
    path = initialize_database(tmp_path / "business.db")
    res = ask_database("count all custoemr", path)
    assert res["ok"] is True
    assert res["rows"] == [(8,)]
