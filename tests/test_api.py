import json
import os
import tempfile
import threading
import urllib.error
import urllib.request

from hub.api import serve
from hub.pipeline import sync

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLES = os.path.join(os.path.dirname(HERE), "samples")


def _server():
    handle = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    handle.close()
    sync(handle.name, os.path.join(SAMPLES, "legacy_customers.dat"),
         os.path.join(SAMPLES, "legacy_orders.dat"))
    httpd = serve(handle.name, port=0)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, f"http://127.0.0.1:{httpd.server_address[1]}"


def _get(url):
    with urllib.request.urlopen(url) as resp:
        return json.loads(resp.read())


def test_health_and_stats():
    httpd, base = _server()
    try:
        assert _get(base + "/health")["status"] == "ok"
        stats = _get(base + "/stats")
        assert stats["customers"] == 24 and stats["orders"] == 38
    finally:
        httpd.shutdown()


def test_customers_list_respects_limit():
    httpd, base = _server()
    try:
        body = _get(base + "/customers?limit=3")
        assert body["count"] == 3
        assert body["customers"][0]["customer_id"] == 1001
    finally:
        httpd.shutdown()


def test_one_customer_and_their_orders():
    httpd, base = _server()
    try:
        assert _get(base + "/customers/1001")["name"].startswith("Asha")
        orders = _get(base + "/orders?customer_id=1001")
        assert orders["count"] >= 1
        assert all(o["customer_id"] == 1001 for o in orders["orders"])
    finally:
        httpd.shutdown()


def test_unknown_customer_is_404_and_bad_route_is_404():
    httpd, base = _server()
    try:
        for path in ("/customers/999999", "/nope"):
            try:
                _get(base + path)
            except urllib.error.HTTPError as exc:
                assert exc.code == 404
            else:
                raise AssertionError(f"{path} should be a 404")
    finally:
        httpd.shutdown()


def test_orders_without_customer_id_is_400():
    httpd, base = _server()
    try:
        try:
            _get(base + "/orders")
        except urllib.error.HTTPError as exc:
            assert exc.code == 400
        else:
            raise AssertionError("missing customer_id should be a 400")
    finally:
        httpd.shutdown()
