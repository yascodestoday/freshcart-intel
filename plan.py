import time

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
