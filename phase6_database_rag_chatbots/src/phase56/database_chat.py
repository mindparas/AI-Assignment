from __future__ import annotations

import difflib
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
    if "customer" in q and ("count" in q or "how many" in q):
        return "SELECT COUNT(*) AS total_customers FROM customers"
    if "customer" in q and ("all" in q or "list" in q or "show" in q):
        return "SELECT id, name, city, segment FROM customers ORDER BY id"
    if any(term in q for term in ("total sales", "total revenue", "revenue", "sales total")):
        return "SELECT ROUND(SUM(total_amount), 2) AS total_revenue FROM orders WHERE status != 'cancelled'"
    if "pending" in q and "order" in q:
        return "SELECT id, customer_id, order_date, status, total_amount FROM orders WHERE status = 'pending' ORDER BY order_date"
    if "order" in q and ("count" in q or "how many" in q):
        return "SELECT COUNT(*) AS total_orders FROM orders"
    if "order" in q and ("all" in q or "list" in q or "show" in q):
        return "SELECT id, customer_id, order_date, status, total_amount FROM orders ORDER BY id"
    if "product" in q and ("count" in q or "how many" in q):
        return "SELECT COUNT(*) AS total_products FROM products"
    if "product" in q and ("all" in q or "list" in q or "show" in q):
        return "SELECT id, name, category, unit_price, stock_qty FROM products ORDER BY name"
    if "out of stock" in q or ("stock" in q and "zero" in q):
        return "SELECT id, name, stock_qty FROM products WHERE stock_qty = 0"
    if "ticket" in q and ("open" in q or "unresolved" in q) and ("count" in q or "how many" in q):
        return "SELECT COUNT(*) AS open_tickets FROM support_tickets WHERE status = 'open'"
    if "ticket" in q and ("open" in q or "unresolved" in q):
        return "SELECT id, customer_id, subject, status, priority FROM support_tickets WHERE status = 'open' ORDER BY priority"
    if "ticket" in q and ("count" in q or "how many" in q):
        return "SELECT COUNT(*) AS total_tickets FROM support_tickets"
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


COMMON_QUERY_WORDS = {
    "show", "list", "give", "find", "get", "tell", "count", "all", "the", "from", "with", "for",
    "customer", "customers", "product", "products", "order", "orders", "ticket", "tickets",
    "support", "status", "total", "revenue", "sales", "price", "stock", "city", "segment",
    "open", "closed", "pending", "delivered", "cancelled", "shipped", "named", "name",
    "there", "any", "is", "are", "me", "in", "of", "and", "or", "to", "a", "an",
    "average", "category", "email", "priority", "how", "many",
}

SCHEMA_QUERY_TERMS = sorted({
    "customer", "customers", "product", "products", "order", "orders", "ticket", "tickets",
    "support", "count", "total", "average", "revenue", "sales", "price", "stock",
    "category", "segment", "email", "status", "priority", "pending", "delivered",
    "cancelled", "shipped", "open", "closed",
})


def _load_known_entities(db_path: Path) -> list[str]:
    """Fetch distinct searchable names, cities, categories, and segments from the DB."""
    entities: list[str] = []
    queries = [
        "SELECT DISTINCT city FROM customers",
        "SELECT DISTINCT segment FROM customers",
        "SELECT DISTINCT name FROM customers",
        "SELECT DISTINCT category FROM products",
        "SELECT DISTINCT name FROM products",
    ]
    for q in queries:
        try:
            _, rows = run_readonly_query(db_path, q, timeout_seconds=1.0)
            entities.extend(str(r[0]) for r in rows if r and r[0])
        except Exception:
            continue
    # Also include individual words from multi-word customer/product names
    tokens: set[str] = set(entities)
    for ent in entities:
        for part in ent.split():
            if len(part) >= 4:
                tokens.add(part)
    return sorted(tokens, key=len, reverse=True)


def _correct_entity_typos(question: str, db_path: Path) -> str:
    """Fuzzy-match misspelled city, customer, or product names against real DB values."""
    known = _load_known_entities(db_path)
    if not known:
        return question
    known_lower = {k.lower(): k for k in known}
    known_keys = list(known_lower.keys())

    # First check 2-word spans (e.g., "sara kan" -> "Sara Khan", "wireles mous" -> "Wireless Mouse")
    words = re.findall(r"[A-Za-z0-9'-]+|\s+|[^\w\s]+", question)
    word_indices = [i for i, tok in enumerate(words) if re.match(r"^[A-Za-z][A-Za-z'-]{2,}$", tok)]

    skip_indices: set[int] = set()
    for pos in range(len(word_indices) - 1):
        i1, i2 = word_indices[pos], word_indices[pos + 1]
        if i1 in skip_indices:
            continue
        w1, w2 = words[i1].lower(), words[i2].lower()
        if w1 in COMMON_QUERY_WORDS or w2 in COMMON_QUERY_WORDS:
            continue
        phrase = f"{w1} {w2}"
        if phrase in known_lower:
            continue
        matches = difflib.get_close_matches(phrase, known_keys, n=1, cutoff=0.76)
        if matches:
            words[i1] = known_lower[matches[0]]
            words[i2] = ""
            skip_indices.update({i1, i2})

    # Then check single words (schema/query keywords first, then DB entities)
    for idx in word_indices:
        if idx in skip_indices:
            continue
        tok_lower = words[idx].lower()
        if tok_lower in COMMON_QUERY_WORDS or tok_lower in known_lower or len(tok_lower) < 4:
            continue
        schema_matches = difflib.get_close_matches(tok_lower, SCHEMA_QUERY_TERMS, n=1, cutoff=0.75)
        if schema_matches:
            words[idx] = schema_matches[0]
            continue
        matches = difflib.get_close_matches(tok_lower, known_keys, n=1, cutoff=0.74)
        if matches:
            words[idx] = known_lower[matches[0]]

    return re.sub(r"\s{2,}", " ", "".join(words)).strip()


def _is_table_list_request(question: str) -> bool:
    """Detect user questions asking which tables or schema exist."""
    q = question.strip().lower()
    return bool(
        re.search(r"\b(what|which|list|show|all)\b.*\btables\b", q)
        or re.search(r"\b(show|view|what is the)\b.*\bschema\b", q)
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

    if _is_table_list_request(question):
        schema_rows = [
            ("customers", "id, name, email, city, segment, created_at"),
            ("products", "id, name, category, unit_price, stock_qty"),
            ("orders", "id, customer_id, order_date, status, total_amount"),
            ("support_tickets", "id, customer_id, subject, status, priority, created_at"),
        ]
        return {
            "ok": True,
            "question": question,
            "sql": "-- Returned allow-listed schema metadata (sqlite_master remains blocked)",
            "columns": ["table_name", "columns"],
            "rows": schema_rows,
            "source": "schema-metadata",
            "row_count": len(schema_rows),
        }

    normalized_question = _correct_entity_typos(question, db_path)
    sql = None
    source = "rule-based-template"
    if generator is not None and generator.name != "extractive_baseline":
        prompt = (
            "Convert this natural-language question into exactly one SQLite SELECT statement. "
            "When the user asks to count, total, sum, or average, use SQL aggregates such as SELECT COUNT(*) AS total_count, SUM(...), or AVG(...). "
            "Otherwise select the actual table columns (use SELECT * or named columns; NEVER use SELECT 1 or SELECT EXISTS). "
            "Use case-insensitive matching (LIKE or LOWER) for names and text values, and fix obvious spelling typos in city/status names "
            "(known cities: Ahmedabad, Surat, Mumbai, Pune, Delhi; order statuses: delivered, pending, cancelled, shipped; "
            "ticket statuses: open, closed, in_progress; segments: Gold, Silver, Bronze). "
            "If the input is purely a greeting, compliment, or completely unrelated to customers, products, orders, or support_tickets, "
            "reply ONLY with: NOT_DB_QUERY\n"
            "Return SQL only, no markdown and no explanation. Never write or modify data.\n\nQUESTION: " + normalized_question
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
        raw_answer = generated.answer.strip()
        domain_terms = (
            "customer", "product", "order", "ticket", "sale", "revenue",
            "stock", "price", "city", "segment", "status", "email",
        )
        has_domain_term = any(term in normalized_question.lower() for term in domain_terms)
        if raw_answer.upper().startswith("NOT_DB_QUERY") and not has_domain_term:
            return {
                "ok": False,
                "question": question,
                "sql": "",
                "rows": [],
                "columns": [],
                "source": generator.name,
                "error": (
                    "This looks like a general message rather than a database question. "
                    "Please ask about customers, products, orders, or support tickets."
                ),
            }
        if raw_answer.upper().startswith("NOT_DB_QUERY") and has_domain_term:
            return {
                "ok": False,
                "question": question,
                "sql": "",
                "rows": [],
                "columns": [],
                "source": generator.name,
                "error": (
                    "Please ask one database question at a time (only one SELECT query can run per request). "
                    "For example, ask about open support tickets and pending orders separately."
                ),
            }
        sql = _clean_model_sql(raw_answer)
        source = generator.name
    if not sql:
        sql = rule_based_sql(normalized_question)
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
