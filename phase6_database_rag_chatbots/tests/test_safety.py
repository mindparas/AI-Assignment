import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import pytest
from phase56.sql_safety import validate_and_limit_select

ALLOWED = {"customers", "orders", "products", "support_tickets"}


def test_select_is_limited():
    sql = validate_and_limit_select("SELECT id, name FROM customers", ALLOWED, max_rows=25)
    assert sql.endswith("LIMIT 25")


def test_large_limit_is_clamped():
    sql = validate_and_limit_select("SELECT id FROM orders LIMIT 10000", ALLOWED, max_rows=40)
    assert "LIMIT 40" in sql


@pytest.mark.parametrize("sql", [
    "DELETE FROM customers",
    "UPDATE customers SET city='x'",
    "SELECT * FROM customers; DROP TABLE customers",
    "SELECT * FROM sqlite_master",
    "SELECT * FROM secrets",
    "SELECT load_extension('x') FROM customers",
    "SELECT * FROM customers -- comment",
])
def test_unsafe_sql_is_rejected(sql):
    with pytest.raises(ValueError):
        validate_and_limit_select(sql, ALLOWED)
