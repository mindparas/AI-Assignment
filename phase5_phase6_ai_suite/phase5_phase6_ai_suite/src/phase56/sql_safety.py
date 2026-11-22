from __future__ import annotations

import re

FORBIDDEN_WORDS = {
    "INSERT", "UPDATE", "DELETE", "DROP", "ALTER", "CREATE", "REPLACE", "TRUNCATE",
    "ATTACH", "DETACH", "PRAGMA", "VACUUM", "REINDEX", "ANALYZE", "GRANT", "REVOKE",
    "BEGIN", "COMMIT", "ROLLBACK", "SAVEPOINT", "RELEASE", "LOAD_EXTENSION",
}


def validate_and_limit_select(sql: str, allowed_tables: set[str], max_rows: int = 100) -> str:
    """Fail-closed SQL guard. Accept one SELECT and only allow-listed table references."""
    if not isinstance(sql, str) or not sql.strip():
        raise ValueError("No SQL statement was generated.")
    statement = sql.strip()
    statement = re.sub(r"^```(?:sql)?\s*|\s*```$", "", statement, flags=re.IGNORECASE).strip()
    # A single trailing semicolon is okay; all other semicolons indicate multiple statements.
    if ";" in statement.rstrip(";"):
        raise ValueError("Multiple SQL statements are not allowed.")
    statement = statement.rstrip(";").strip()
    if not re.match(r"^SELECT\b", statement, flags=re.IGNORECASE):
        raise ValueError("Only SELECT statements are allowed.")
    if "--" in statement or "/*" in statement or "*/" in statement:
        raise ValueError("SQL comments are not allowed.")
    words = {word.upper() for word in re.findall(r"[A-Za-z_]+", statement)}
    blocked = words & FORBIDDEN_WORDS
    if blocked:
        raise ValueError(f"Forbidden SQL operation or keyword: {sorted(blocked)[0]}.")
    if re.search(r"\b(sqlite_master|sqlite_schema|sqlite_temp_master|sqlite_temp_schema)\b", statement, re.I):
        raise ValueError("System catalog tables are not allowed.")
    if re.search(r"\b(load_extension|readfile|writefile)\s*\(", statement, re.I):
        raise ValueError("Potentially unsafe SQLite function is not allowed.")

    references = re.findall(r"\b(?:FROM|JOIN)\s+([A-Za-z_][A-Za-z0-9_]*)", statement, re.I)
    if not references:
        raise ValueError("A SELECT must read from an approved table.")
    unknown = {name.lower() for name in references} - {name.lower() for name in allowed_tables}
    if unknown:
        raise ValueError(f"Table is not allow-listed: {sorted(unknown)[0]}.")
    # Disallow table-valued subqueries and comma joins so every source is visible to the guard.
    if re.search(r"\bFROM\s*\(", statement, re.I) or re.search(r",\s*[A-Za-z_][A-Za-z0-9_]*\s*(?:WHERE|ON|$)", statement, re.I):
        raise ValueError("Subqueries and comma joins are not supported by this demo guard.")

    limit_match = re.search(r"\bLIMIT\s+(\d+)\b", statement, re.I)
    if limit_match:
        if int(limit_match.group(1)) > max_rows:
            statement = statement[:limit_match.start(1)] + str(max_rows) + statement[limit_match.end(1):]
    else:
        statement += f" LIMIT {max_rows}"
    return statement
