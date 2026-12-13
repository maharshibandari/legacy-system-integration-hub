"""Load canonical records into SQLite, idempotently.

Re-running the same export must not duplicate anything and must not rewrite rows that did not
change, so every load reports inserted / updated / unchanged and the sync is safe to repeat.
"""

import sqlite3

SCHEMA = """
CREATE TABLE IF NOT EXISTS customers (
    customer_id INTEGER PRIMARY KEY,
    name        TEXT NOT NULL,
    email       TEXT NOT NULL,
    country     TEXT NOT NULL,
    signup_date TEXT NOT NULL,
    status      TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS orders (
    order_id     INTEGER PRIMARY KEY,
    customer_id  INTEGER NOT NULL REFERENCES customers(customer_id),
    amount_cents INTEGER NOT NULL,
    currency     TEXT NOT NULL,
    order_date   TEXT NOT NULL,
    sku          TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sync_runs (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at   TEXT NOT NULL,
    customers    INTEGER NOT NULL,
    orders       INTEGER NOT NULL,
    inserted     INTEGER NOT NULL,
    updated      INTEGER NOT NULL,
    unchanged    INTEGER NOT NULL,
    rejected     INTEGER NOT NULL
);
"""

CUSTOMER_COLUMNS = ("customer_id", "name", "email", "country", "signup_date", "status")
ORDER_COLUMNS = ("order_id", "customer_id", "amount_cents", "currency", "order_date", "sku")


def connect(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def upsert(conn, table, columns, record):
    """Return 'inserted', 'updated' or 'unchanged' for one record."""
    key = columns[0]
    existing = conn.execute(f"SELECT {', '.join(columns)} FROM {table} WHERE {key} = ?",
                            (record[key],)).fetchone()
    values = tuple(record[c] for c in columns)
    if existing is None:
        placeholders = ", ".join("?" for _ in columns)
        conn.execute(f"INSERT INTO {table} ({', '.join(columns)}) VALUES ({placeholders})", values)
        return "inserted"
    if tuple(existing) == values:
        return "unchanged"
    assignments = ", ".join(f"{c} = ?" for c in columns[1:])
    conn.execute(f"UPDATE {table} SET {assignments} WHERE {key} = ?", values[1:] + (record[key],))
    return "updated"


def load(conn, customers, orders):
    """Load customers first, then orders, so the foreign key is satisfied."""
    counts = {"inserted": 0, "updated": 0, "unchanged": 0}
    for record in customers:
        counts[upsert(conn, "customers", CUSTOMER_COLUMNS, record)] += 1
    for record in orders:
        counts[upsert(conn, "orders", ORDER_COLUMNS, record)] += 1
    conn.commit()
    return counts


def orphans(conn, orders):
    known = {row[0] for row in conn.execute("SELECT customer_id FROM customers")}
    return [o for o in orders if o["customer_id"] not in known]


def record_run(conn, started_at, customers, orders, counts, rejected):
    conn.execute(
        "INSERT INTO sync_runs (started_at, customers, orders, inserted, updated, unchanged, rejected)"
        " VALUES (?, ?, ?, ?, ?, ?, ?)",
        (started_at, customers, orders, counts["inserted"], counts["updated"],
         counts["unchanged"], rejected))
    conn.commit()
