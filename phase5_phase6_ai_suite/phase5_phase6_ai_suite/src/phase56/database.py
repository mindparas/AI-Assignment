from __future__ import annotations

import sqlite3
from pathlib import Path

ALLOWED_TABLES = {"customers", "orders", "products", "support_tickets"}

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS customers (
    id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT NOT NULL, city TEXT NOT NULL,
    segment TEXT NOT NULL, created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS products (
    id INTEGER PRIMARY KEY, name TEXT NOT NULL, category TEXT NOT NULL,
    unit_price REAL NOT NULL, stock_qty INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS orders (
    id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL REFERENCES customers(id),
    order_date TEXT NOT NULL, status TEXT NOT NULL, total_amount REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS support_tickets (
    id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL REFERENCES customers(id),
    subject TEXT NOT NULL, status TEXT NOT NULL, priority TEXT NOT NULL, created_at TEXT NOT NULL
);
"""

SEED_SQL = """
INSERT OR IGNORE INTO customers VALUES
(1,'Aarav Shah','aarav@example.com','Ahmedabad','Gold','2025-01-12'),
(2,'Diya Patel','diya@example.com','Surat','Silver','2025-02-08'),
(3,'Kabir Mehta','kabir@example.com','Ahmedabad','Gold','2025-02-21'),
(4,'Anaya Rao','anaya@example.com','Mumbai','Bronze','2025-03-15'),
(5,'Vivaan Joshi','vivaan@example.com','Pune','Silver','2025-04-02'),
(6,'Ira Desai','ira@example.com','Ahmedabad','Bronze','2025-04-18'),
(7,'Reyansh Kumar','reyansh@example.com','Delhi','Gold','2025-05-06'),
(8,'Sara Khan','sara@example.com','Surat','Silver','2025-05-22');
INSERT OR IGNORE INTO products VALUES
(1,'Wireless Mouse','Accessories',799,45),
(2,'Mechanical Keyboard','Accessories',2499,18),
(3,'USB-C Hub','Accessories',1799,0),
(4,'27-inch Monitor','Displays',14999,12),
(5,'Laptop Stand','Accessories',1299,32),
(6,'Webcam HD','Cameras',3299,7);
INSERT OR IGNORE INTO orders VALUES
(1001,1,'2025-06-01','delivered',3298),
(1002,2,'2025-06-03','pending',1799),
(1003,3,'2025-06-05','delivered',14999),
(1004,1,'2025-06-08','cancelled',799),
(1005,4,'2025-06-10','shipped',5798),
(1006,5,'2025-06-12','delivered',2499),
(1007,6,'2025-06-14','pending',1299),
(1008,7,'2025-06-15','delivered',3299),
(1009,8,'2025-06-18','shipped',1799),
(1010,3,'2025-06-20','delivered',799);
INSERT OR IGNORE INTO support_tickets VALUES
(501,1,'Mouse connectivity issue','open','high','2025-06-02'),
(502,2,'Order delivery status','closed','low','2025-06-04'),
(503,3,'Monitor display issue','in_progress','medium','2025-06-06'),
(504,4,'Refund request','open','high','2025-06-11'),
(505,6,'Product information','closed','low','2025-06-13'),
(506,8,'USB hub stock query','open','medium','2025-06-19');
"""


def initialize_database(path: Path) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(path) as connection:
        connection.executescript(SCHEMA_SQL)
        connection.executescript(SEED_SQL)
        connection.commit()
    return path


def table_schema_text() -> str:
    return """Allowed tables and columns (SQLite):
- customers(id, name, email, city, segment, created_at)
- products(id, name, category, unit_price, stock_qty)
- orders(id, customer_id, order_date, status, total_amount); customer_id references customers.id
- support_tickets(id, customer_id, subject, status, priority, created_at); customer_id references customers.id
Only read-only SELECT queries are permitted. Use explicit JOIN conditions. Maximum result size is 100 rows."""


def run_readonly_query(path: Path, sql: str, timeout_seconds: float = 3.0) -> tuple[list[str], list[tuple]]:
    """Execute a vetted query against a read-only SQLite connection with a timeout."""
    if not path.exists():
        initialize_database(path)
    uri = path.resolve().as_uri() + "?mode=ro"
    connection = sqlite3.connect(uri, uri=True, timeout=timeout_seconds)
    connection.row_factory = None
    try:
        connection.execute("PRAGMA query_only = ON")
        deadline = __import__("time").monotonic() + timeout_seconds
        connection.set_progress_handler(lambda: 1 if __import__("time").monotonic() > deadline else 0, 1000)

        def authorizer(action, arg1, arg2, db_name, trigger):
            allowed = {sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ, sqlite3.SQLITE_FUNCTION}
            if action == sqlite3.SQLITE_FUNCTION and (arg2 or arg1 or "").lower() == "load_extension":
                return sqlite3.SQLITE_DENY
            return sqlite3.SQLITE_OK if action in allowed else sqlite3.SQLITE_DENY

        connection.set_authorizer(authorizer)
        cursor = connection.execute(sql)
        columns = [col[0] for col in (cursor.description or [])]
        rows = cursor.fetchall()
        return columns, rows
    finally:
        connection.close()
