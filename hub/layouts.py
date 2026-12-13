"""The record layouts of the legacy export.

A layout is a list of fields with a 1-based start column and a width, the way the legacy system
documents them in its interface control document. Nothing here knows about the target model; this
is only the wire format.
"""

CUSTOMER = {
    "name": "customer",
    "width": 71,
    "fields": [
        {"name": "customer_id", "start": 1, "length": 8, "type": "int"},
        {"name": "name", "start": 9, "length": 20, "type": "str"},
        {"name": "email", "start": 29, "length": 30, "type": "str"},
        {"name": "country", "start": 59, "length": 2, "type": "str"},
        {"name": "signup_date", "start": 61, "length": 10, "type": "date"},
        {"name": "status", "start": 71, "length": 1, "type": "enum", "values": ["A", "I"]},
    ],
}

ORDER = {
    "name": "order",
    "width": 52,
    "fields": [
        {"name": "order_id", "start": 1, "length": 10, "type": "int"},
        {"name": "customer_id", "start": 11, "length": 8, "type": "int"},
        {"name": "amount_cents", "start": 19, "length": 9, "type": "int"},
        {"name": "currency", "start": 28, "length": 3, "type": "str"},
        {"name": "order_date", "start": 31, "length": 10, "type": "date"},
        {"name": "sku", "start": 41, "length": 12, "type": "str"},
    ],
}

LAYOUTS = {"customer": CUSTOMER, "order": ORDER}
