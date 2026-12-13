"""One sync, start to finish: parse, transform, check references, load, report."""

from datetime import datetime, timezone

from . import loader, transform
from .parser import parse_file


def sync(db_path, customers_path, orders_path):
    customer_records, customer_errors = parse_file(customers_path, "customer")
    order_records, order_errors = parse_file(orders_path, "order")

    customers = [transform.customer(r) for r in customer_records]
    orders = [transform.order(r) for r in order_records]

    known_customers = {c["customer_id"] for c in customers}
    orphan_orders = [o for o in orders if o["customer_id"] not in known_customers]
    orphan_ids = {o["order_id"] for o in orphan_orders}
    orders = [o for o in orders if o["order_id"] not in orphan_ids]

    conn = loader.connect(db_path)
    counts = loader.load(conn, customers, orders)
    rejected = len(customer_errors) + len(order_errors) + len(orphan_orders)
    loader.record_run(conn, datetime.now(timezone.utc).isoformat(timespec="seconds"),
                      len(customers), len(orders), counts, rejected)
    conn.close()

    return {
        "customers": {"read": len(customer_records) + len(customer_errors),
                      "accepted": len(customers), "rejected": customer_errors},
        "orders": {"read": len(order_records) + len(order_errors),
                   "accepted": len(orders), "rejected": order_errors,
                   "orphans": [{"line": o["_line"], "order_id": o["order_id"],
                                "customer_id": o["customer_id"]} for o in orphan_orders]},
        "load": counts,
    }


def stats(db_path):
    conn = loader.connect(db_path)
    row = conn.execute(
        "SELECT (SELECT count(*) FROM customers) AS customers,"
        "       (SELECT count(*) FROM orders) AS orders,"
        "       (SELECT count(*) FROM orders WHERE currency = 'INR') AS inr_orders,"
        "       (SELECT coalesce(sum(amount_cents), 0) FROM orders WHERE currency = 'INR') AS inr_cents,"
        "       (SELECT count(*) FROM sync_runs) AS runs"
    ).fetchone()
    conn.close()
    return dict(row)
