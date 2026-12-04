from __future__ import annotations

import re
from pathlib import Path

from .database import ALLOWED_TABLES, run_readonly_query, table_schema_text
from .providers import TextGenerator, configured_generators
from .sql_safety import validate_and_limit_select


def rule_based_sql(question: str) -> str | None:
    """Offline NL-to-SQL templates. These are intentionally narrow and auditable."""
    q = question.lower().strip()
    city_match = re.search(r"\b(?:in|from)\s+([a-z][a-z ]{1,30})\s*\??$", q)
    if "customer" in q and city_match and any(city in q for city in ["ahmedabad", "surat", "mumbai", "pune", "delhi"]):
        city = city_match.group(1).strip().title().replace("'", "''")
        return f"SELECT id, name, city, segment FROM customers WHERE city = '{city}' ORDER BY name"
    if "customer" in q and ("all" in q or "list" in q or "show" in q):
        return "SELECT id, name, city, segment FROM customers ORDER BY id"
    if any(term in q for term in ("total sales", "total revenue", "revenue", "sales total")):
        return "SELECT ROUND(SUM(total_amount), 2) AS total_revenue FROM orders WHERE status != 'cancelled'"
    if "pending" in q and "order" in q:
        return "SELECT id, customer_id, order_date, status, total_amount FROM orders WHERE status = 'pending' ORDER BY order_date"
    if "order" in q and ("all" in q or "list" in q or "show" in q):
        return "SELECT id, customer_id, order_date, status, total_amount FROM orders ORDER BY id"
    if "product" in q and ("all" in q or "list" in q or "show" in q):
        return "SELECT id, name, category, unit_price, stock_qty FROM products ORDER BY name"
    if "out of stock" in q or ("stock" in q and "zero" in q):
        return "SELECT id, name, stock_qty FROM products WHERE stock_qty = 0"
    if "ticket" in q and ("open" in q or "unresolved" in q):
        return "SELECT id, customer_id, subject, status, priority FROM support_tickets WHERE status = 'open' ORDER BY priority"
    if "ticket" in q and ("all" in q or "list" in q or "show" in q):
        return "SELECT id, customer_id, subject, status, priority FROM support_tickets ORDER BY id"
    if "average order" in q or "average value" in q:
        return "SELECT ROUND(AVG(total_amount), 2) AS average_order_value FROM orders WHERE status != 'cancelled'"
    return None


def _clean_model_sql(text: str) -> str:
    text = text.strip()
    text = re.sub(r"^```(?:sql)?\s*|\s*```$", "", text, flags=re.IGNORECASE).strip()
    match = re.search(r"\bSELECT\b[\s\S]*", text, flags=re.IGNORECASE)
    return match.group(0).strip() if match else text


def ask_database(question: str, db_path: Path, generator: TextGenerator | None = None,
                  max_rows: int = 100, timeout_seconds: float = 3.0) -> dict:
    sql = None
    source = "rule-based-template"
    if generator is not None and generator.name != "extractive_baseline":
        prompt = (
            "Convert this natural-language question into exactly one SQLite SELECT statement. "
            "Return SQL only, no markdown and no explanation. Never write or modify data.\n\nQUESTION: " + question
        )
        sql_system_prompt = (
            "You are a text-to-SQL component. Generate exactly one SQLite SELECT statement and nothing else. "
            "Never produce INSERT, UPDATE, DELETE, DDL, PRAGMA, comments, or multiple statements. "
            "Use only the allow-listed schema provided in the context."
        )
        if hasattr(generator, "generate_with_system"):
            generated = generator.generate_with_system(prompt, table_schema_text(), sql_system_prompt)
        else:
            generated = generator.generate(prompt, table_schema_text())
        if generated.failed:
            return {"ok": False, "question": question, "error": generated.error,
                    "sql": "", "rows": [], "columns": [], "source": generator.name}
        sql = _clean_model_sql(generated.answer)
        source = generator.name
    if not sql:
        sql = rule_based_sql(question)
    if not sql:
        return {"ok": False, "question": question, "sql": "", "rows": [], "columns": [],
                "source": source,
                "error": "I could not map that question to a supported query. Configure OpenAI/Ollama or try asking about customers, orders, sales, products, or support tickets."}
    try:
        safe_sql = validate_and_limit_select(sql, ALLOWED_TABLES, max_rows=max_rows)
        columns, rows = run_readonly_query(db_path, safe_sql, timeout_seconds=timeout_seconds)
        return {"ok": True, "question": question, "sql": safe_sql, "columns": columns,
                "rows": rows, "source": source, "row_count": len(rows)}
    except Exception as exc:
        return {"ok": False, "question": question, "sql": sql, "columns": [], "rows": [],
                "source": source, "error": f"Query blocked or failed: {exc}"}
