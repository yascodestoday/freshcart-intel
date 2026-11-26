"""SQLite warehouse. Run: python -m shopintel.warehouse build | summary | search TEXT"""
import argparse
import csv
import sqlite3
from pathlib import Path

DB = Path("data/warehouse.db")
CLEAN = Path("data/clean")

SCHEMA = """
CREATE TABLE IF NOT EXISTS customers (
    customer_id   TEXT PRIMARY KEY,
    name          TEXT NOT NULL,
    email         TEXT,
    city          TEXT,
    signup_date   TEXT
);

CREATE TABLE IF NOT EXISTS orders (
    order_id      TEXT PRIMARY KEY,
    customer_id   TEXT NOT NULL REFERENCES customers(customer_id),
    order_date    TEXT NOT NULL,
    amount        REAL NOT NULL,
    category      TEXT NOT NULL,
    channel       TEXT NOT NULL,
    delivery_days INTEGER NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_orders_customer ON orders(customer_id);
CREATE INDEX IF NOT EXISTS idx_orders_date ON orders(order_date);
"""


def connect(path=DB):
    """Open the database (use ':memory:' for a throw-away one in tests)."""
    if str(path) != ":memory:":
        Path(path).parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row          # rows behave like dicts
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


VIEWS = """


CREATE VIEW IF NOT EXISTS customer_stats AS
SELECT c.customer_id, c.name, c.city,
       COUNT(o.order_id)                          AS n_orders,
       ROUND(COALESCE(SUM(o.amount), 0), 2)       AS total_spent,
       MIN(o.order_date)                          AS first_order,
       MAX(o.order_date)                          AS last_order,
       COALESCE(SUM(o.delivery_days > 3), 0)      AS late_orders
FROM customers c
LEFT JOIN orders o ON o.customer_id = c.customer_id
GROUP BY c.customer_id;
         
"""


def create_schema(conn):
    conn.executescript(SCHEMA)
    conn.executescript(VIEWS)


def load_csv(conn, table, path):
    """Insert every row of a CSV file into a table. Returns the row count."""
    with open(path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    cols = list(rows[0])
    marks = ", ".join("?" for _ in cols)
    sql = f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({marks})"
    conn.executemany(sql, [tuple(r[c] for c in cols) for r in rows])
    return len(rows)


def build(path=DB):
    """Create the warehouse from scratch from data/clean/."""
    Path(path).unlink(missing_ok=True)
    conn = connect(path)
    create_schema(conn)
    n_c = load_csv(conn, "customers", CLEAN / "customers.csv")
    n_o = load_csv(conn, "orders", CLEAN / "orders.csv")
    conn.commit()
    return conn, n_c, n_o


def monthly_revenue(conn):
    """Revenue per month, oldest month first.

    One row per month with the columns:
      month    "2024-01" (the first 7 characters of order_date)
      orders   number of orders that month
      revenue  sum of amount, rounded to 2 decimals
    """
    sql = """
        SELECT substr(order_date, 1, 7)      AS month,
               COUNT(*)                      AS orders,
               ROUND(SUM(amount), 2)         AS revenue
        FROM orders
        GROUP BY month
        ORDER BY month
    """
    return conn.execute(sql).fetchall()


def top_customers(conn, n=5):
    """The n customers who spent the most, biggest first.

    Columns: customer_id, name, n_orders, total_spent (read them from customer_stats).
    Pass n to the query as a ? parameter.
    """
    sql = """
        SELECT customer_id, name, n_orders, total_spent
        FROM customer_stats
        ORDER BY total_spent DESC
        LIMIT ?
    """
    return conn.execute(sql, (n,)).fetchall()


def show(rows):
    for r in rows:
        print("  ".join(f"{k}={r[k]}" for k in r.keys()))


def search_customers(conn, text, limit=10):
    """Find customers by part of a name, part of a city, or an exact id.

    search_customers(conn, "martin")  -> every customer whose name contains "martin"
    search_customers(conn, "lyon")    -> every customer whose city contains "lyon"
    search_customers(conn, "c0001")   -> the customer C0001
    Columns: customer_id, name, city, n_orders, total_spent, last_order (from customer_stats),
    biggest total_spent first, at most `limit` rows.
    Never put `text` inside the SQL string: pass it as ? parameters.
    """
    sql = """
        SELECT customer_id, name, city, n_orders, total_spent, last_order
        FROM customer_stats
        WHERE customer_id = ? COLLATE NOCASE
           OR name LIKE '%' || ? || '%'
           OR city LIKE '%' || ? || '%'
        ORDER BY total_spent DESC
        LIMIT ?
    """
    return conn.execute(sql, (text, text, text, limit)).fetchall()


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m shopintel.warehouse")
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("build")
    sub.add_parser("summary")
    find = sub.add_parser("search")
    find.add_argument("text")
    args = parser.parse_args(argv)

    if args.cmd == "build":
        _, n_c, n_o = build()
        print(f"built {DB}: customers {n_c}, orders {n_o}")
        return
    if not DB.exists():
        raise SystemExit("No warehouse yet. Run: python -m shopintel.warehouse build")
    conn = connect()
    if args.cmd == "summary":
        print("--- revenue by month ---")
        show(monthly_revenue(conn))
        print("--- top 5 customers ---")
        show(top_customers(conn))
    elif args.cmd == "search":
        show(search_customers(conn, args.text))


if __name__ == "__main__":
    main()
