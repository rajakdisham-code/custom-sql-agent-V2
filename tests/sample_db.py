"""Small fixed database for the tests, independent of the real dataset."""

import sqlite3

SCRIPT = """
CREATE TABLE customers (
    id INTEGER PRIMARY KEY, name TEXT NOT NULL, email TEXT, city TEXT
);
CREATE TABLE products (
    id INTEGER PRIMARY KEY, name TEXT NOT NULL, category TEXT, price REAL
);
CREATE TABLE orders (
    id INTEGER PRIMARY KEY, customer_id INTEGER, product_id INTEGER,
    quantity INTEGER, order_date TEXT,
    FOREIGN KEY (customer_id) REFERENCES customers(id),
    FOREIGN KEY (product_id) REFERENCES products(id)
);
INSERT INTO customers VALUES
    (1, 'Rahul Sharma', 'rahul@example.com', 'Mumbai'),
    (2, 'Priya Patel', 'priya@example.com', 'Delhi'),
    (3, 'Amit Kumar', 'amit@example.com', 'Pune'),
    (4, 'Neha Singh', 'neha@example.com', 'Mumbai');
INSERT INTO products VALUES
    (1, 'Laptop', 'Electronics', 75000),
    (2, 'Mouse', 'Electronics', 1200),
    (3, 'Keyboard', 'Electronics', 2500),
    (4, 'Monitor', 'Electronics', 18000);
INSERT INTO orders VALUES
    (1, 1, 1, 1, '2026-08-01'),
    (2, 1, 2, 2, '2026-08-02'),
    (3, 2, 3, 1, '2026-08-03'),
    (4, 3, 4, 2, '2026-08-04'),
    (5, 4, 2, 3, '2026-08-05');
"""


def build(path):
    connection = sqlite3.connect(path)
    connection.executescript(SCRIPT)
    connection.close()
