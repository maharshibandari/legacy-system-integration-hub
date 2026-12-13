"""Read-only HTTP API over the loaded database, standard library only.

    GET /health
    GET /stats
    GET /customers?limit=10
    GET /customers/<id>
    GET /orders?customer_id=<id>
"""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

from .loader import connect


def make_handler(db_path):
    class Handler(BaseHTTPRequestHandler):
        server_version = "legacy-hub/1.0"

        def _send(self, code, payload):
            body = json.dumps(payload).encode()
            self.send_response(code)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            parsed = urlparse(self.path)
            query = parse_qs(parsed.query)
            conn = connect(db_path)
            try:
                if parsed.path == "/health":
                    self._send(200, {"status": "ok"})
                elif parsed.path == "/stats":
                    self._send(200, self._stats(conn))
                elif parsed.path == "/customers":
                    limit = min(int(query.get("limit", ["20"])[0]), 200)
                    rows = conn.execute(
                        "SELECT * FROM customers ORDER BY customer_id LIMIT ?", (limit,)).fetchall()
                    self._send(200, {"count": len(rows), "customers": [dict(r) for r in rows]})
                elif parsed.path.startswith("/customers/"):
                    try:
                        customer_id = int(parsed.path.rsplit("/", 1)[1])
                    except ValueError:
                        self._send(400, {"error": "customer id must be an integer"})
                        return
                    row = conn.execute("SELECT * FROM customers WHERE customer_id = ?",
                                       (customer_id,)).fetchone()
                    if row is None:
                        self._send(404, {"error": "no such customer"})
                    else:
                        self._send(200, dict(row))
                elif parsed.path == "/orders":
                    if "customer_id" not in query:
                        self._send(400, {"error": "customer_id is required"})
                        return
                    customer_id = int(query["customer_id"][0])
                    rows = conn.execute(
                        "SELECT * FROM orders WHERE customer_id = ? ORDER BY order_id",
                        (customer_id,)).fetchall()
                    self._send(200, {"count": len(rows), "orders": [dict(r) for r in rows]})
                else:
                    self._send(404, {"error": "not found"})
            finally:
                conn.close()

        def _stats(self, conn):
            row = conn.execute(
                "SELECT (SELECT count(*) FROM customers) AS customers,"
                "       (SELECT count(*) FROM orders) AS orders,"
                "       (SELECT count(*) FROM sync_runs) AS sync_runs").fetchone()
            return dict(row)

        def log_message(self, fmt, *args):
            return

    return Handler


def serve(db_path, port=8000, host="127.0.0.1"):
    return ThreadingHTTPServer((host, port), make_handler(db_path))
