import os
import tempfile

from hub.parser import parse_file

HERE = os.path.dirname(os.path.abspath(__file__))
SAMPLES = os.path.join(os.path.dirname(HERE), "samples")


def _write(text):
    handle = tempfile.NamedTemporaryFile("w", suffix=".dat", delete=False, newline="\n")
    handle.write(text)
    handle.close()
    return handle.name


def test_sample_customers_parse_and_reject():
    records, errors = parse_file(os.path.join(SAMPLES, "legacy_customers.dat"), "customer")
    assert len(records) == 24
    assert len(errors) == 2
    assert errors[0]["line"] == 25 and "not an integer" in errors[0]["message"]
    assert errors[1]["line"] == 26 and "not in" in errors[1]["message"]
    first = records[0]
    assert first["customer_id"] == 1001
    assert first["status"] in ("A", "I")
    assert len(first["signup_date"]) == 10


def test_sample_orders_parse_and_reject():
    records, errors = parse_file(os.path.join(SAMPLES, "legacy_orders.dat"), "order")
    assert len(records) == 39
    assert len(errors) == 1
    assert errors[0]["line"] == 39 and "ISO date" in errors[0]["message"]


def test_short_record_is_an_error_not_a_crash():
    path = _write("1001Asha\n")
    records, errors = parse_file(path, "customer")
    assert records == []
    assert errors and "short record" in errors[0]["message"]


def test_blank_lines_are_skipped():
    line = "    1001Asha Rao            a@example.com                 IN2025-01-01A"
    path = _write(line + "\n\n")
    records, errors = parse_file(path, "customer")
    assert len(records) == 1 and errors == []


def test_every_rejection_carries_its_line_number():
    path = _write("    1001Asha Rao            a@example.com                 IN2025-01-01A\n"
                  "    1002Ravi Iyer           b@example.com                 INnot-a-dateA\n")
    records, errors = parse_file(path, "customer")
    assert len(records) == 1
    assert errors[0]["line"] == 2 and errors[0]["field"] == "signup_date"
