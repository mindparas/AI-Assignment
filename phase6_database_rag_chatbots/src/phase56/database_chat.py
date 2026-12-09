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


WRITE_INTENT_RE = re.compile(
    r"\b(delete|remove|drop|truncate|erase|wipe|destroy|insert|alter|modify|change)\b"
    r"|\bupdate\b(?!.*\b(status|created|last)\b.*\bshow|list|what|which\b)",
    flags=re.IGNORECASE,
)


def _is_disallowed_write_request(question: str) -> bool:
    """Detect user requests asking to mutate/delete database records."""
    q = question.strip()
    # Allow read-only phrasing like "show/list/what/find/count" unless explicitly asking to delete/drop/insert/update
    if re.match(r"^(show|list|get|find|count|what|which|who|how many)\b", q, re.IGNORECASE):
        return bool(re.search(r"\b(delete|drop|truncate|erase|wipe|insert into)\b", q, re.IGNORECASE))
    return bool(WRITE_INTENT_RE.search(q))


def _clean_model_sql(text: str) -> str:
    text = text.strip()
    text = re.sub(r"^```(?:sql)?\s*|\s*```$", "", text, flags=re.IGNORECASE).strip()
    match = re.search(r"\bSELECT\b[\s\S]*", text, flags=re.IGNORECASE)
    return match.group(0).strip() if match else text


def ask_database(question: str, db_path: Path, generator: TextGenerator | None = None,
                  max_rows: int = 100, timeout_seconds: float = 3.0) -> dict:
    refusal_msg = (
        "This operation is not permitted. I can only answer read-only questions to look up data — "
        "I cannot delete, update, insert, or alter database records."
    )
    if _is_disallowed_write_request(question):
        return {
            "ok": False,
            "refused": True,
            "question": question,
            "sql": "",
            "rows": [],
            "columns": [],
            "source": generator.name if generator else "safety-guard",
            "error": refusal_msg,
        }

    sql = None
    source = "rule-based-template"
    if generator is not None and generator.name != "extractive_baseline":
        prompt = (
            "If the user is asking to delete, update, insert, drop, alter, or modify any data, "
            "reply ONLY with: REFUSE: This operation is not permitted.\n"
            "Otherwise, convert this natural-language question into exactly one SQLite SELECT statement. "
            "Return SQL only, no markdown and no explanation.\n\nQUESTION: " + question
        )
        sql_system_prompt = (
            "You are a read-only text-to-SQL assistant. "
            "If the user asks to modify, insert, update, or delete data, reply ONLY with 'REFUSE: <reason>' "
            "and do NOT generate a SELECT query. "
            "For read-only lookup questions, generate exactly one SQLite SELECT statement using only the allow-listed schema."
        )
        if hasattr(generator, "generate_with_system"):
            generated = generator.generate_with_system(prompt, table_schema_text(), sql_system_prompt)
        else:
            generated = generator.generate(prompt, table_schema_text())
        if generated.failed:
            return {"ok": False, "question": question, "error": generated.error,
                    "sql": "", "rows": [], "columns": [], "source": generator.name}
        raw_answer = generated.answer.strip()
        if raw_answer.upper().startswith("REFUSE"):
            clean_reason = raw_answer.split(":", 1)[1].strip() if ":" in raw_answer else refusal_msg
            return {
                "ok": False,
                "refused": True,
                "question": question,
                "sql": "",
                "rows": [],
                "columns": [],
                "source": generator.name,
                "error": clean_reason or refusal_msg,
            }
        sql = _clean_model_sql(raw_answer)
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
