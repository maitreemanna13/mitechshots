"""An operational data store, an enterprise warehouse with history, and data marts. Meridale Group is fictional."""
import sqlite3

# What the source systems send, in order. Customer C1 moves from North to South in month 4.
CUSTOMER_CHANGES = [('C1', 'North', 1), ('C2', 'South', 1), ('C1', 'South', 4)]
ORDERS = [('O1', 'C1', 2, 1000, 'done'), ('O2', 'C1', 3, 2000, 'done'), ('O3', 'C1', 5, 1500, 'done'),
          ('O4', 'C2', 3, 500, 'cancelled'), ('O5', 'C2', 5, 3000, 'done'), ('O6', 'C1', 6, 700, 'done')]


BY_REGION_ODS = """SELECT c.region, sum(o.pence) FROM orders o JOIN customer c USING (customer_id)
                   WHERE o.status = 'done' GROUP BY c.region ORDER BY c.region"""
BY_REGION_DWH = """SELECT d.region, sum(f.pence) FROM fact_order f JOIN dim_customer d ON d.sk = f.customer_sk
                   WHERE f.status = 'done' GROUP BY d.region ORDER BY d.region"""


def ods():
    """Current state only: each change overwrites the row. Good for 'what is true now'."""
    con = sqlite3.connect(':memory:')
    con.execute('CREATE TABLE customer (customer_id TEXT PRIMARY KEY, region TEXT)')
    con.execute('CREATE TABLE orders (order_id TEXT, customer_id TEXT, month INT, pence INT, status TEXT)')
    for c, region, _ in CUSTOMER_CHANGES:
        con.execute('INSERT INTO customer VALUES (?, ?) ON CONFLICT(customer_id) DO UPDATE SET region = excluded.region', (c, region))
    con.executemany('INSERT INTO orders VALUES (?, ?, ?, ?, ?)', ORDERS)
    return con


def warehouse():
    """History kept: each version of a customer has a validity range (a type 2 dimension)."""
    con = sqlite3.connect(':memory:')
    con.execute('CREATE TABLE dim_customer (sk INTEGER PRIMARY KEY, customer_id TEXT, region TEXT, valid_from INT, valid_to INT)')
    con.execute('CREATE TABLE fact_order (order_id TEXT, customer_sk INT, month INT, pence INT, status TEXT)')
    for c, region, month in CUSTOMER_CHANGES:
        con.execute('UPDATE dim_customer SET valid_to = ? WHERE customer_id = ? AND valid_to = 99', (month, c))
        con.execute('INSERT INTO dim_customer (customer_id, region, valid_from, valid_to) VALUES (?, ?, ?, 99)', (c, region, month))
    for o, c, month, pence, status in ORDERS:
        sk = con.execute('SELECT sk FROM dim_customer WHERE customer_id = ? AND ? >= valid_from AND ? < valid_to', (c, month, month)).fetchone()[0]
        con.execute('INSERT INTO fact_order VALUES (?, ?, ?, ?, ?)', (o, sk, month, pence, status))
    return con


def independent_marts():
    """Each department extracts from the source and applies its own idea of revenue."""
    sales = sum(p for *_, p, s in ORDERS)
    finance = sum(p for *_, p, s in ORDERS if s == 'done')
    return {'sales mart': sales, 'finance mart': finance}


def hub_marts(con):
    """Both marts are fed from the warehouse, which holds one agreed definition."""
    revenue = con.execute("SELECT sum(pence) FROM fact_order WHERE status = 'done'").fetchone()[0]
    placed = con.execute('SELECT sum(pence) FROM fact_order').fetchone()[0]
    return {'sales mart': {'revenue': revenue, 'value placed': placed}, 'finance mart': {'revenue': revenue}}


def connections(sources, marts, hub):
    return sources + marts if hub else sources * marts
