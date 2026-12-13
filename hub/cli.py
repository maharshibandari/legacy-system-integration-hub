"""Command line for the hub.

    python -m hub.cli sync --db build/hub.db
    python -m hub.cli report --db build/hub.db
    python -m hub.cli serve --db build/hub.db --port 8000
"""

import argparse
import json
import os

from .api import serve as serve_api
from .pipeline import stats, sync as run_sync

DEFAULT_CUSTOMERS = os.path.join("samples", "legacy_customers.dat")
DEFAULT_ORDERS = os.path.join("samples", "legacy_orders.dat")


def _print_sync(result):
    customers, orders, load = result["customers"], result["orders"], result["load"]
    print(f"customers: read {customers['read']}  accepted {customers['accepted']}  "
          f"rejected {len(customers['rejected'])}")
    for error in customers["rejected"]:
        print(f"  rejected line {error['line']} {error['field']}: {error['message']}")
    print(f"orders:    read {orders['read']}  accepted {orders['accepted']}  "
          f"rejected {len(orders['rejected'])}  orphans {len(orders['orphans'])}")
    for error in orders["rejected"]:
        print(f"  rejected line {error['line']} {error['field']}: {error['message']}")
    for orphan in orders["orphans"]:
        print(f"  orphan line {orphan['line']}: order {orphan['order_id']} points at "
              f"customer {orphan['customer_id']}, which is not in the customer file")
    print(f"load:      inserted {load['inserted']}  updated {load['updated']}  "
          f"unchanged {load['unchanged']}")


def main(argv=None):
    parser = argparse.ArgumentParser(prog="hub", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    p_sync = sub.add_parser("sync", help="parse both exports and load them")
    p_sync.add_argument("--db", default="build/hub.db")
    p_sync.add_argument("--customers", default=DEFAULT_CUSTOMERS)
    p_sync.add_argument("--orders", default=DEFAULT_ORDERS)
    p_sync.add_argument("--json", action="store_true")

    p_report = sub.add_parser("report", help="counts from the loaded database")
    p_report.add_argument("--db", default="build/hub.db")
    p_report.add_argument("--json", action="store_true")

    p_serve = sub.add_parser("serve", help="run the read API")
    p_serve.add_argument("--db", default="build/hub.db")
    p_serve.add_argument("--port", type=int, default=8000)

    args = parser.parse_args(argv)

    if args.command == "sync":
        os.makedirs(os.path.dirname(args.db) or ".", exist_ok=True)
        result = run_sync(args.db, args.customers, args.orders)
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            _print_sync(result)
        return 0

    if args.command == "report":
        result = stats(args.db)
        if args.json:
            print(json.dumps(result, indent=2))
        else:
            print("legacy-system-integration-hub - loaded data")
            print(f"  customers        {result['customers']}")
            print(f"  orders           {result['orders']}")
            print(f"  INR orders       {result['inr_orders']}")
            print(f"  INR value        {result['inr_cents'] / 100:.2f}")
            print(f"  sync runs        {result['runs']}")
            print()
            print("reproduce: python -m hub.cli sync --db build/hub.db && python -m hub.cli report --db build/hub.db")
        return 0

    if args.command == "serve":
        httpd = serve_api(args.db, port=args.port)
        print(f"serving on http://127.0.0.1:{args.port}  (GET /health /stats /customers /orders)")
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass
        return 0

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
