import sqlite3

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
