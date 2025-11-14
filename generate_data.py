import os
import csv
import random
from datetime import datetime, timedelta
from collections import defaultdict

from faker import Faker


# ------------------------------
# Configuration (confirmed specs)
# ------------------------------
SEED = 42  # reproducibility
LOCALE = "en_US"

# Row counts (confirmed)
N_CUSTOMERS = 200
N_PRODUCTS = 100
N_ORDERS = 300
N_ORDER_ITEMS = 700
N_PAYMENTS = 300  # one per order

# Date ranges
TODAY = datetime.now()
ORDER_WINDOW_DAYS = 18 * 30  # ~18 months
CUSTOMER_HISTORY_DAYS = 24 * 30  # customers can predate orders by up to ~24 months
PRODUCT_HISTORY_DAYS = 24 * 30

# Pricing and quantity rules
PRICE_MIN = 5.0
PRICE_MAX = 500.0
COST_MIN_RATIO = 0.5
COST_MAX_RATIO = 0.8
DISCOUNT_MIN = 0.0
DISCOUNT_MAX = 0.30
QTY_MIN = 1
QTY_MAX = 5

# Payment methods and statuses
PAYMENT_METHODS = ["card", "upi", "paypal", "netbanking", "cod"]
# Weighted distribution for realism
PAYMENT_METHOD_WEIGHTS = [0.55, 0.10, 0.15, 0.10, 0.10]
PAYMENT_STATUSES = ["paid", "pending", "failed", "refunded"]
PAYMENT_STATUS_WEIGHTS = [0.80, 0.08, 0.06, 0.06]

# Output directory
DATA_DIR = os.path.join(os.path.dirname(__file__), "data")


def iso_dt(dt: datetime) -> str:
    """Return ISO 8601 string with seconds precision."""
    return dt.replace(microsecond=0).isoformat()


def ensure_dir(path: str) -> None:
    if not os.path.exists(path):
        os.makedirs(path, exist_ok=True)


def seeded_faker(seed: int = SEED, locale: str = LOCALE) -> Faker:
    fake = Faker(locale)
    Faker.seed(seed)
    random.seed(seed)
    return fake


def generate_customers(fake: Faker):
    customers = []
    for cid in range(1, N_CUSTOMERS + 1):
        # created_at across previous CUSTOMER_HISTORY_DAYS
        created_at = TODAY - timedelta(days=random.randint(0, CUSTOMER_HISTORY_DAYS))
        first = fake.first_name()
        last = fake.last_name()
        email = f"{first}.{last}{cid}@example.com".lower()
        phone = fake.phone_number()
        street = fake.street_address()
        city = fake.city()
        state = fake.state_abbr()
        country = "USA"
        customers.append({
            "id": cid,
            "first_name": first,
            "last_name": last,
            "email": email,
            "phone": phone,
            "address": street,
            "city": city,
            "state": state,
            "country": country,
            "created_at": iso_dt(created_at),
        })
    return customers


def generate_products(fake: Faker):
    categories = [
        "Electronics", "Home", "Sports", "Fashion", "Toys",
        "Beauty", "Automotive", "Grocery", "Books", "Pets"
    ]
    products = []
    for pid in range(1, N_PRODUCTS + 1):
        created_at = TODAY - timedelta(days=random.randint(0, PRODUCT_HISTORY_DAYS))
        name = f"{fake.color_name()} {fake.word().title()}"
        category = random.choice(categories)
        price = round(random.uniform(PRICE_MIN, PRICE_MAX), 2)
        cost_ratio = random.uniform(COST_MIN_RATIO, COST_MAX_RATIO)
        cost = round(price * cost_ratio, 2)
        stock = random.randint(0, 1000)
        products.append({
            "id": pid,
            "name": name,
            "category": category,
            "price": price,
            "cost": cost,
            "stock": stock,
            "created_at": iso_dt(created_at),
        })
    return products


def generate_orders(fake: Faker, customers):
    # Map customer id to created_at for ensuring order_date is after customer creation
    cust_created = {c["id"]: datetime.fromisoformat(c["created_at"]) for c in customers}
    orders = []
    statuses = ["pending", "shipped", "delivered", "cancelled"]
    for oid in range(1, N_ORDERS + 1):
        customer_id = random.randint(1, N_CUSTOMERS)
        # Draw an order date within last ORDER_WINDOW_DAYS but after customer creation
        min_order_date = cust_created[customer_id] + timedelta(days=1)
        max_order_date = TODAY
        # if min > max due to created_at being in future edge cases, clamp
        if min_order_date > max_order_date:
            min_order_date = TODAY - timedelta(days=random.randint(0, ORDER_WINDOW_DAYS))
        base_date = TODAY - timedelta(days=random.randint(0, ORDER_WINDOW_DAYS))
        order_date = max(min_order_date, base_date)

        status = random.choices(statuses, weights=[0.10, 0.25, 0.55, 0.10], k=1)[0]
        addr = fake.street_address()
        city = fake.city()
        state = fake.state_abbr()
        country = "USA"
        orders.append({
            "id": oid,
            "customer_id": customer_id,
            "order_date": iso_dt(order_date),
            "status": status,
            "shipping_address": addr,
            "city": city,
            "state": state,
            "country": country,
        })
    return orders


def generate_order_items(products, orders):
    # Map product id to price and created_at
    prod_price = {p["id"]: p["price"] for p in products}
    prod_created = {p["id"]: datetime.fromisoformat(p["created_at"]) for p in products}
    order_date = {o["id"]: datetime.fromisoformat(o["order_date"]) for o in orders}

    order_items = []
    # Distribute items across orders roughly evenly
    for iid in range(1, N_ORDER_ITEMS + 1):
        order_id = random.randint(1, N_ORDERS)
        product_id = random.randint(1, N_PRODUCTS)
        # Ensure product exists before the order date; if not, re-pick
        od = order_date[order_id]
        tries = 0
        while prod_created[product_id] > od and tries < 10:
            product_id = random.randint(1, N_PRODUCTS)
            tries += 1

        quantity = random.randint(QTY_MIN, QTY_MAX)
        unit_price = round(float(prod_price[product_id]), 2)  # price at order time
        discount = round(random.uniform(DISCOUNT_MIN, DISCOUNT_MAX), 2)
        order_items.append({
            "id": iid,
            "order_id": order_id,
            "product_id": product_id,
            "quantity": quantity,
            "unit_price": unit_price,
            "discount": discount,
        })
    return order_items


def compute_order_totals(order_items):
    totals = defaultdict(float)
    for it in order_items:
        subtotal = it["quantity"] * it["unit_price"] * (1.0 - it["discount"])
        totals[it["order_id"]] += subtotal
    # round to two decimals for currency
    return {oid: round(amount, 2) for oid, amount in totals.items()}


def generate_payments(orders, order_totals):
    payments = []
    for pid, order in enumerate(orders, start=1):
        oid = order["id"]
        odt = datetime.fromisoformat(order["order_date"])
        # Payment date same day or shortly after order date
        payment_date = odt + timedelta(days=random.randint(0, 7))
        status = random.choices(PAYMENT_STATUSES, weights=PAYMENT_STATUS_WEIGHTS, k=1)[0]
        amount = round(order_totals.get(oid, 0.0), 2)
        method = random.choices(PAYMENT_METHODS, weights=PAYMENT_METHOD_WEIGHTS, k=1)[0]
        txn_id = f"TXN-{oid:05d}-{random.randint(10000, 99999)}"
        payments.append({
            "id": pid,
            "order_id": oid,
            "payment_date": iso_dt(payment_date),
            "amount": amount,
            "method": method,
            "status": status,
            "transaction_id": txn_id,
        })
    # Ensure we produce exactly N_PAYMENTS (one per order); if spec and count differ, trim/pad
    if len(payments) > N_PAYMENTS:
        payments = payments[:N_PAYMENTS]
    elif len(payments) < N_PAYMENTS:
        # pad by duplicating last and bumping ids (rare given N_PAYMENTS == len(orders))
        last_id = payments[-1]["id"] if payments else 0
        for i in range(N_PAYMENTS - len(payments)):
            base = payments[-1].copy()
            base["id"] = last_id + i + 1
            base["transaction_id"] = f"TXN-PAD-{base['id']:05d}"
            payments.append(base)
    return payments


def write_csv(path: str, rows: list, headers: list) -> None:
    with open(path, mode="w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=headers)
        writer.writeheader()
        for r in rows:
            writer.writerow(r)


def main():
    fake = seeded_faker()
    ensure_dir(DATA_DIR)

    # 1) Customers and products
    customers = generate_customers(fake)
    products = generate_products(fake)

    # 2) Orders
    orders = generate_orders(fake, customers)

    # 3) Order items
    order_items = generate_order_items(products, orders)

    # 4) Compute order totals
    order_totals = compute_order_totals(order_items)

    # 5) Payments (one per order)
    payments = generate_payments(orders, order_totals)

    # Write CSVs
    write_csv(
        os.path.join(DATA_DIR, "customers.csv"),
        customers,
        ["id", "first_name", "last_name", "email", "phone", "address", "city", "state", "country", "created_at"],
    )
    write_csv(
        os.path.join(DATA_DIR, "products.csv"),
        products,
        ["id", "name", "category", "price", "cost", "stock", "created_at"],
    )
    write_csv(
        os.path.join(DATA_DIR, "orders.csv"),
        orders,
        ["id", "customer_id", "order_date", "status", "shipping_address", "city", "state", "country"],
    )
    write_csv(
        os.path.join(DATA_DIR, "order_items.csv"),
        order_items,
        ["id", "order_id", "product_id", "quantity", "unit_price", "discount"],
    )
    write_csv(
        os.path.join(DATA_DIR, "payments.csv"),
        payments,
        ["id", "order_id", "payment_date", "amount", "method", "status", "transaction_id"],
    )

    print("CSV generation completed:")
    print(f" - customers: {len(customers)}")
    print(f" - products: {len(products)}")
    print(f" - orders: {len(orders)}")
    print(f" - order_items: {len(order_items)}")
    print(f" - payments: {len(payments)}")


if __name__ == "__main__":
    main()

