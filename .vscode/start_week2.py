
from pathlib import Path

FILES = {}

FILES['shopintel/warehouse.py'] = r'''"""SQLite warehouse. Run: python -m shopintel.warehouse build | summary | search TEXT"""
import argparse
import csv
import sqlite3
from pathlib import Path

DB = Path("data/warehouse.db")
CLEAN = Path("data/clean")

SCHEMA = """
CREATE TABLE IF NOT EXISTS customers (
    customer_id TEXT PRIMARY KEY,
    name        TEXT NOT NULL,
    email       TEXT,
    city        TEXT,
    signup_date TEXT
);
-- TODO (Build 1, you write this): the orders table.
--   Columns: order_id, customer_id, order_date, amount, category, channel, delivery_days.
--   Rules:  order_id is the primary key;
--           customer_id, order_date and amount can never be empty;
--           customer_id must exist in customers (a foreign key);
--           amount is a decimal number, delivery_days a whole number, the rest text.
--   Then add two indexes, named idx_orders_customer (on customer_id)
--   and idx_orders_date (on order_date).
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
DROP VIEW IF EXISTS customer_stats;
-- TODO (Build 2, you write this): CREATE VIEW customer_stats AS ...
--   One row per customer, EVERY customer (also those with no order), with:
--   customer_id, name, city,
--   n_orders     number of orders                      (0 if none)
--   total_spent  sum of amount, rounded to 2 decimals  (0 if none)
--   first_order  date of the first order
--   last_order   date of the last order
--   late_orders  number of orders with delivery_days > 3 (0 if none)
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
    # TODO (Build 3, you write this): sql = """...""" then return conn.execute(sql).fetchall()
    raise NotImplementedError("monthly_revenue is not written yet")


def top_customers(conn, n=5):
    """The n customers who spent the most, biggest first.

    Columns: customer_id, name, n_orders, total_spent (read them from customer_stats).
    Pass n to the query as a ? parameter.
    """
    # TODO (Build 3, you write this)
    raise NotImplementedError("top_customers is not written yet")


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
    # TODO (Build 4, you write this)
    raise NotImplementedError("search_customers is not written yet")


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
'''

FILES['tests/test_warehouse.py'] = r'''import sqlite3

import pytest

from shopintel.warehouse import connect, create_schema, monthly_revenue, search_customers, top_customers


def make_db():
    conn = connect(":memory:")
    create_schema(conn)
    conn.executemany("INSERT INTO customers VALUES (?, ?, ?, ?, ?)", [
        ("C1", "Sara Martin", "s@m.com", "Lyon", "2023-01-01"),
        ("C2", "Amine Benali", "a@b.com", "Paris", "2023-02-01"),
        ("C3", "Lina Martin", "l@m.com", "Lyon", "2023-03-01"),
    ])
    conn.executemany("INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?, ?)", [
        ("O1", "C1", "2024-01-10", 10.0, "fresh", "web", 2),
        ("O2", "C1", "2024-02-05", 30.0, "fresh", "web", 5),
        ("O3", "C2", "2024-02-07", 20.0, "dairy", "app", 1),
    ])
    conn.commit()
    return conn


def test_monthly_revenue():
    rows = monthly_revenue(make_db())
    assert [(r["month"], r["revenue"]) for r in rows] == [("2024-01", 10.0), ("2024-02", 50.0)]


def test_top_customers():
    top = top_customers(make_db(), 1)
    assert top[0]["customer_id"] == "C1" and top[0]["total_spent"] == 40.0


def test_customer_without_orders_is_kept():
    row = make_db().execute("SELECT * FROM customer_stats WHERE customer_id = 'C3'").fetchone()
    assert row is not None, "C3 has no orders but must still be in customer_stats"
    assert row["n_orders"] == 0 and row["total_spent"] == 0 and row["late_orders"] == 0


def test_late_orders_are_counted():
    row = make_db().execute("SELECT late_orders FROM customer_stats WHERE customer_id = 'C1'").fetchone()
    assert row["late_orders"] == 1


def test_search_by_name_and_city():
    conn = make_db()
    assert {r["customer_id"] for r in search_customers(conn, "martin")} == {"C1", "C3"}
    assert [r["customer_id"] for r in search_customers(conn, "paris")] == ["C2"]


def test_search_is_safe_from_injection():
    assert search_customers(make_db(), "x' OR '1'='1") == []


def test_order_needs_a_known_customer():
    with pytest.raises(sqlite3.IntegrityError):
        make_db().execute("INSERT INTO orders VALUES ('O9', 'C9', '2024-03-01', 5.0, 'fresh', 'web', 1)")


def test_order_id_is_unique():
    with pytest.raises(sqlite3.IntegrityError):
        make_db().execute("INSERT INTO orders VALUES ('O1', 'C2', '2024-03-01', 5.0, 'fresh', 'web', 1)")
'''

FILES['plan.py'] = r'''import time

from shopintel.warehouse import connect


def plan(conn, cid):
    sql = f"EXPLAIN QUERY PLAN SELECT COUNT(*) FROM orders WHERE customer_id = '{cid}'"
    return conn.execute(sql).fetchone()["detail"]


def timed(conn):
    start = time.perf_counter()
    for i in range(1, 501):
        conn.execute("SELECT COUNT(*) FROM orders WHERE customer_id = ?", (f"C{i:04d}",)).fetchone()
    return time.perf_counter() - start


conn = connect()
print("with index:   ", plan(conn, "C0001"), f"{timed(conn):.3f} s")
conn.execute("DROP INDEX idx_orders_customer")
conn.commit()
print("without index:", plan(conn, "C0002"), f"{timed(conn):.3f} s")
'''

FILES['checks/week2.py'] = r'''import sqlite3
from pathlib import Path


def count(conn, table):
    try:
        return conn.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
    except sqlite3.Error:
        return -1


def run():
    out = [("file shopintel/warehouse.py exists", Path("shopintel/warehouse.py").exists(), "create this file"),
           ("file tests/test_warehouse.py exists", Path("tests/test_warehouse.py").exists(), "create this file")]
    db = Path("data/warehouse.db")
    out.append(("database data/warehouse.db exists", db.exists(), "run python -m shopintel.warehouse build"))
    if db.exists():
        conn = sqlite3.connect(db)
        out.append(("table customers has 2000 rows", count(conn, "customers") == 2000, "rebuild the warehouse"))
        out.append(("table orders has 42411 rows", count(conn, "orders") == 42411, "rebuild the warehouse"))
        out.append(("view customer_stats has 2000 rows", count(conn, "customer_stats") == 2000, "check VIEWS in warehouse.py"))
        conn.close()
    return out
'''

README_STAGE_2 = r'''
## Stage 2: SQLite warehouse
    python -m shopintel.warehouse build
    python -m shopintel.warehouse summary
    python -m shopintel.warehouse search Haddad
'''


created, kept = [], []
for name, text in FILES.items():
    path = Path(name)
    if path.exists():
        kept.append(name)
        continue
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text.lstrip("\n"), encoding="utf-8")
    created.append(name)

readme = Path("README.md")
if readme.exists() and "Stage 2" not in readme.read_text(encoding="utf-8"):
    with open(readme, "a", encoding="utf-8") as f:
        f.write(README_STAGE_2)
    created.append("README.md (Stage 2 lines added)")

print(f"added {len(created)}, kept {len(kept)} you already had")
for name in created:
    print("  added:", name)
for name in kept:
    print("  kept: ", name)