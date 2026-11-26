import sqlite3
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
