import os
import sqlite3
from typing import Tuple

import pandas as pd


DATA_DIR = os.path.join(os.path.dirname(__file__), "data")
DB_PATH = os.path.join(os.path.dirname(__file__), "ecommerce.db")


def get_conn(db_path: str) -> sqlite3.Connection:
    conn = sqlite3.connect(db_path)
    # Ensure foreign keys are enforced
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


def create_schema(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.executescript(
        """
        DROP TABLE IF EXISTS payments;
        DROP TABLE IF EXISTS order_items;
        DROP TABLE IF EXISTS orders;
        DROP TABLE IF EXISTS products;
        DROP TABLE IF EXISTS customers;

        CREATE TABLE customers (
            id INTEGER PRIMARY KEY,
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            email TEXT NOT NULL,
            phone TEXT,
            address TEXT,
            city TEXT,
            state TEXT,
            country TEXT,
            created_at DATETIME
        );

        CREATE TABLE products (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            category TEXT,
            price REAL NOT NULL,
            cost REAL NOT NULL,
            stock INTEGER NOT NULL,
            created_at DATETIME
        );

        CREATE TABLE orders (
            id INTEGER PRIMARY KEY,
            customer_id INTEGER NOT NULL,
            order_date DATETIME,
            status TEXT,
            shipping_address TEXT,
            city TEXT,
            state TEXT,
            country TEXT,
            FOREIGN KEY (customer_id) REFERENCES customers(id)
        );

        CREATE TABLE order_items (
            id INTEGER PRIMARY KEY,
            order_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            unit_price REAL NOT NULL,
            discount REAL NOT NULL,
            FOREIGN KEY (order_id) REFERENCES orders(id),
            FOREIGN KEY (product_id) REFERENCES products(id)
        );

        CREATE TABLE payments (
            id INTEGER PRIMARY KEY,
            order_id INTEGER NOT NULL,
            payment_date DATETIME,
            amount REAL NOT NULL,
            method TEXT,
            status TEXT,
            transaction_id TEXT,
            FOREIGN KEY (order_id) REFERENCES orders(id)
        );

        -- Indices on foreign keys for join performance
        CREATE INDEX idx_orders_customer_id ON orders(customer_id);
        CREATE INDEX idx_order_items_order_id ON order_items(order_id);
        CREATE INDEX idx_order_items_product_id ON order_items(product_id);
        CREATE INDEX idx_payments_order_id ON payments(order_id);
        """
    )
    conn.commit()


def load_csvs_into_db(conn: sqlite3.Connection, data_dir: str) -> None:
    # Load in parent tables first to satisfy FK constraints
    customers = pd.read_csv(os.path.join(data_dir, "customers.csv"))
    products = pd.read_csv(os.path.join(data_dir, "products.csv"))
    orders = pd.read_csv(os.path.join(data_dir, "orders.csv"))
    order_items = pd.read_csv(os.path.join(data_dir, "order_items.csv"))
    payments = pd.read_csv(os.path.join(data_dir, "payments.csv"))

    # Ensure dtypes are sensible (SQLite is dynamic, but we align basics)
    for df in (customers, products, orders, order_items, payments):
        # Strip possible whitespace in headers from external editors
        df.columns = [c.strip() for c in df.columns]

    customers.to_sql("customers", conn, if_exists="append", index=False)
    products.to_sql("products", conn, if_exists="append", index=False)
    orders.to_sql("orders", conn, if_exists="append", index=False)
    order_items.to_sql("order_items", conn, if_exists="append", index=False)
    payments.to_sql("payments", conn, if_exists="append", index=False)


def validate_foreign_keys(conn: sqlite3.Connection) -> Tuple[int, int, int]:
    cur = conn.cursor()
    # Count orphans for quick validation (should be zero)
    cur.execute(
        """
        SELECT COUNT(*)
        FROM orders o
        LEFT JOIN customers c ON o.customer_id = c.id
        WHERE c.id IS NULL;
        """
    )
    orphan_orders = cur.fetchone()[0]

    cur.execute(
        """
        SELECT COUNT(*)
        FROM order_items oi
        LEFT JOIN orders o ON oi.order_id = o.id
        WHERE o.id IS NULL;
        """
    )
    orphan_items_orders = cur.fetchone()[0]

    cur.execute(
        """
        SELECT COUNT(*)
        FROM order_items oi
        LEFT JOIN products p ON oi.product_id = p.id
        WHERE p.id IS NULL;
        """
    )
    orphan_items_products = cur.fetchone()[0]

    cur.execute(
        """
        SELECT COUNT(*)
        FROM payments pay
        LEFT JOIN orders o ON pay.order_id = o.id
        WHERE o.id IS NULL;
        """
    )
    orphan_payments_orders = cur.fetchone()[0]

    total_orphans = orphan_orders + orphan_items_orders + orphan_items_products + orphan_payments_orders
    return total_orphans, orphan_orders, orphan_items_orders + orphan_items_products + orphan_payments_orders


def print_summary(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    tables = ["customers", "products", "orders", "order_items", "payments"]
    print("Row counts:")
    for t in tables:
        cur.execute(f"SELECT COUNT(*) FROM {t};")
        cnt = cur.fetchone()[0]
        print(f" - {t}: {cnt}")


def main():
    if not os.path.isdir(DATA_DIR):
        raise SystemExit(f"Data directory not found: {DATA_DIR}")

    conn = get_conn(DB_PATH)
    try:
        create_schema(conn)
        load_csvs_into_db(conn, DATA_DIR)
        total_orphans, orphan_orders, orphan_other = validate_foreign_keys(conn)

        print("\nSQLite database created at:", DB_PATH)
        print_summary(conn)
        if total_orphans == 0:
            print("\nForeign key integrity: OK (no orphans)")
        else:
            print("\nForeign key integrity: Issues detected")
            print(f" - Orphan orders (no customer): {orphan_orders}")
            print(f" - Other FK issues (items/payments): {orphan_other}")
    finally:
        conn.close()


if __name__ == "__main__":
    main()

