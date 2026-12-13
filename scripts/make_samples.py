"""Regenerate the sample exports. Deterministic: the same seed gives the same bytes.

    python scripts/make_samples.py

The files contain 26 customer records (2 of them deliberately invalid) and 40 order records
(1 invalid, 1 pointing at a customer that does not exist), so the validation path has something
real to reject.
"""

import os
import random

FIRST = ["Asha", "Ravi", "Meera", "Kiran", "Nisha", "Arjun", "Divya", "Rahul", "Sneha", "Vikram",
         "Priya", "Anil", "Kavya", "Suresh", "Latha", "Manoj", "Rekha", "Sanjay", "Deepa", "Ajay",
         "Shruti", "Naveen", "Bhavna", "Prasad", "Isha", "Gopal"]
LAST = ["Rao", "Kumar", "Iyer", "Nair", "Reddy", "Menon", "Sharma", "Patel", "Verma", "Bose"]
COUNTRIES = ["IN", "IN", "IN", "US", "GB", "AE"]
SKUS = ["SKU-1001", "SKU-1002", "SKU-1003", "SKU-2001", "SKU-2002", "SKU-3001"]


def customer_line(cid, name, email, country, signup, status):
    return f"{cid:>8}{name:<20}{email:<30}{country:<2}{signup:<10}{status:<1}"


def order_line(oid, cid, cents, currency, order_date, sku):
    return f"{oid:>10}{cid:>8}{cents:>9}{currency:<3}{order_date:<10}{sku:<12}"


def main():
    rng = random.Random(7)
    os.makedirs("samples", exist_ok=True)

    customers = []
    for i in range(1, 25):
        name = f"{FIRST[i - 1]} {rng.choice(LAST)}"
        email = f"user{i}@example.com"
        country = rng.choice(COUNTRIES)
        signup = f"2025-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}"
        status = "A" if i % 7 else "I"
        customers.append(customer_line(1000 + i, name[:20], email[:30], country, signup, status))
    # two deliberately broken records
    customers.append(customer_line("ABCD1234", "Broken Id", "broken@example.com", "IN",
                                   "2025-05-05", "A"))
    customers.append(customer_line(1099, "Bad Status", "status@example.com", "IN",
                                   "2025-06-06", "X"))
    with open("samples/legacy_customers.dat", "w", newline="\n") as fh:
        fh.write("\n".join(customers) + "\n")

    orders = []
    for i in range(1, 39):
        oid = 500000 + i
        cid = 1000 + rng.randint(1, 24)
        cents = rng.choice([49900, 129900, 25000, 79900, 1500000, 305000])
        currency = "INR" if rng.random() < 0.75 else "USD"
        order_date = f"2025-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}"
        orders.append(order_line(oid, cid, cents, currency, order_date, rng.choice(SKUS)))
    orders.append(order_line(599998, 1005, 25000, "INR", "2025-13-40", "SKU-1001"))  # bad date
    orders.append(order_line(599999, 7777, 25000, "INR", "2025-07-07", "SKU-1001"))  # orphan
    with open("samples/legacy_orders.dat", "w", newline="\n") as fh:
        fh.write("\n".join(orders) + "\n")

    print(f"wrote {len(customers)} customer records and {len(orders)} order records")


if __name__ == "__main__":
    main()
