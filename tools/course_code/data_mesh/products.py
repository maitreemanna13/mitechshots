"""Data products: each domain publishes tables with a description, and shared rules are checked by the platform. Meridale is fictional."""
import sqlite3

PRODUCTS = {  # name -> description written by the domain
    'orders.daily_sales': dict(domain='orders', owner='Orders data', table='daily_sales', purpose='sales by customer and day',
                               key='customer_id', personal=['customer_id'], fresh_hours=24, uses=[]),
    'loyalty.members': dict(domain='loyalty', owner='Loyalty data', table='members', purpose='members and their level',
                            key='member_no', personal=['member_no', 'email'], fresh_hours=24, uses=[]),
    'stock.levels': dict(domain='stock', owner='', table='levels', purpose='stock per shop', key='sku', personal=[], fresh_hours=1, uses=[]),
    'finance.margin': dict(domain='finance', owner='Finance data', table='margin', purpose='margin by day', key='day', personal=[],
                           fresh_hours=48, uses=['orders.daily_sales', 'tmp.cost_upload']),
}


def build(shared_id=False):
    con = sqlite3.connect(':memory:')
    con.execute('CREATE TABLE daily_sales (customer_id TEXT, day INT, pence INT, hours_old INT)')
    con.executemany('INSERT INTO daily_sales VALUES (?,?,?,5)', [('C-001', 1, 5000), ('C-002', 1, 900), ('C-003', 2, 2500), ('C-001', 2, 100)])
    con.execute('CREATE TABLE members (member_no TEXT, email TEXT, level TEXT, hours_old INT)')
    rows = [('77', 'ann@example.com', 'gold'), ('78', 'bo@example.com', 'silver')]
    con.executemany('INSERT INTO members VALUES (?,?,?,30)', rows)
    con.execute('CREATE TABLE levels (sku TEXT, shop TEXT, items INT, hours_old INT)')
    con.execute("INSERT INTO levels VALUES ('S9', 'S1', 4, 0)")
    con.execute('CREATE TABLE margin (day INT, pence INT, hours_old INT)')
    con.execute('INSERT INTO margin VALUES (1, 1200, 20)')
    if shared_id:                         # the loyalty domain adds the company-wide customer number beside its own
        con.execute('ALTER TABLE members ADD COLUMN customer_id TEXT')
        con.executemany('UPDATE members SET customer_id = ? WHERE member_no = ?', [('C-001', '77'), ('C-003', '78')])
    return con
