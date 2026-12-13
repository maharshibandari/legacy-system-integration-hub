"""Map a legacy record onto the canonical model the hub exposes.

The legacy export is flat and uses its own vocabulary; the hub speaks one shape. This is where
the translation lives, so a second source format would only need its own mapper.
"""

STATUS = {"A": "active", "I": "inactive"}


def customer(record):
    return {
        "customer_id": record["customer_id"],
        "name": record["name"],
        "email": record["email"],
        "country": record["country"],
        "signup_date": record["signup_date"],
        "status": STATUS[record["status"]],
        "_line": record.get("_line"),
    }


def order(record):
    return {
        "order_id": record["order_id"],
        "customer_id": record["customer_id"],
        "amount_cents": record["amount_cents"],
        "currency": record["currency"],
        "order_date": record["order_date"],
        "sku": record["sku"],
        "_line": record.get("_line"),
    }
