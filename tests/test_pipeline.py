import os
import sqlite3
import tempfile

from hub.pipeline import stats, sync

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLES = os.path.join(os.path.dirname(HERE), "samples")
CUSTOMERS = os.path.join(SAMPLES, "legacy_customers.dat")
ORDERS = os.path.join(SAMPLES, "legacy_orders.dat")


def _db():
    handle = tempfile.NamedTemporaryFile(suffix=".db", delete=False)
    handle.close()
    return handle.name


def test_first_sync_inserts_everything_valid():
    db = _db()
    result = sync(db, CUSTOMERS, ORDERS)
    assert result["customers"]["accepted"] == 24
    assert result["orders"]["accepted"] == 38
    assert result["load"] == {"inserted": 62, "updated": 0, "unchanged": 0}


def test_second_sync_changes_nothing():
    db = _db()
    sync(db, CUSTOMERS, ORDERS)
    result = sync(db, CUSTOMERS, ORDERS)
    assert result["load"] == {"inserted": 0, "updated": 0, "unchanged": 62}


def test_orphan_order_is_reported_and_not_loaded():
    db = _db()
    result = sync(db, CUSTOMERS, ORDERS)
    assert len(result["orders"]["orphans"]) == 1
    orphan = result["orders"]["orphans"][0]
    assert orphan["order_id"] == 599999 and orphan["customer_id"] == 7777
    conn = sqlite3.connect(db)
    assert conn.execute("SELECT count(*) FROM orders WHERE order_id = 599999").fetchone()[0] == 0


def test_rejections_are_counted_in_the_run_log():
    db = _db()
    result = sync(db, CUSTOMERS, ORDERS)
    rejected = len(result["customers"]["rejected"]) + len(result["orders"]["rejected"]) \
        + len(result["orders"]["orphans"])
    conn = sqlite3.connect(db)
    assert conn.execute("SELECT rejected FROM sync_runs").fetchone()[0] == rejected == 4


def test_stats_match_the_loaded_rows():
    db = _db()
    sync(db, CUSTOMERS, ORDERS)
    result = stats(db)
    assert result["customers"] == 24
    assert result["orders"] == 38
    assert result["inr_orders"] == 22
    assert result["inr_cents"] == 12039100
    assert result["runs"] == 1


def test_a_changed_row_is_updated_not_duplicated(tmp_path):
    db = _db()
    sync(db, CUSTOMERS, ORDERS)
    text = open(CUSTOMERS).read().splitlines()
    text[0] = text[0][:8] + "Asha Renamed".ljust(20) + text[0][28:]
    changed = tmp_path / "customers.dat"
    changed.write_text("\n".join(text) + "\n")
    result = sync(db, str(changed), ORDERS)
    assert result["load"]["inserted"] == 0
    assert result["load"]["updated"] == 1
    conn = sqlite3.connect(db)
    assert conn.execute("SELECT name FROM customers WHERE customer_id = 1001").fetchone()[0] == "Asha Renamed"
