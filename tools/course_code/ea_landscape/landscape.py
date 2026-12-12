"""One bank in four linked layers: business, data, application, technology. Northmoor Bank is fictional."""
import sqlite3

NODES = {
    'business': ['open account', 'lend money', 'report liquidity', 'answer complaints'],
    'data': ['customer', 'account', 'loan', 'liquidity position', 'complaint'],
    'application': ['core UK', 'core PL', 'loan system', 'treasury app', 'CRM', 'liquidity workbook'],
    'technology': ['mainframe', 'Oracle 11', 'cloud warehouse', 'file share'],
}
USES = [  # (what depends, on what)
    ('open account', 'customer'), ('open account', 'account'), ('lend money', 'customer'), ('lend money', 'loan'),
    ('report liquidity', 'liquidity position'), ('answer complaints', 'customer'),
    ('customer', 'core UK'), ('customer', 'core PL'), ('customer', 'CRM'), ('account', 'core UK'), ('account', 'core PL'),
    ('loan', 'loan system'), ('liquidity position', 'liquidity workbook'),
    ('liquidity workbook', 'treasury app'), ('liquidity workbook', 'core UK'), ('liquidity workbook', 'core PL'),
    ('core UK', 'mainframe'), ('core PL', 'Oracle 11'), ('loan system', 'Oracle 11'), ('treasury app', 'cloud warehouse'),
    ('CRM', 'cloud warehouse'), ('liquidity workbook', 'file share'),
]
CUSTOMERS = [  # (application, local id, KYC reference, name, e-mail)
    ('core UK', 'U1', 'K100', 'Ada Cole', 'ada@example.com'), ('core UK', 'U2', 'K200', 'Ben Hart', 'ben@example.com'),
    ('core UK', 'U3', 'K300', 'Cara Dunn', 'cara@example.com'),
    ('core PL', 'P1', 'K300', 'Cara Dunn', 'cara.d@example.com'), ('core PL', 'P2', 'K400', 'Dawid Nowak', 'dawid@example.com'),
    ('CRM', 'C1', 'K100', 'Ada Cole', 'ada@example.com'), ('CRM', 'C2', 'K200', 'Ben Hart', 'b.hart@example.com'),
    ('CRM', 'C3', 'K300', 'Cara Dunn', 'cara@example.com'), ('CRM', 'C4', None, 'Eve Moss', 'eve@example.com'),
]


def build():
    con = sqlite3.connect(':memory:')
    con.executescript("""CREATE TABLE node (name TEXT PRIMARY KEY, layer TEXT);
                         CREATE TABLE uses (item TEXT, needs TEXT);
                         CREATE TABLE customer (app TEXT, local_id TEXT, kyc_ref TEXT, name TEXT, email TEXT);""")
    con.executemany('INSERT INTO node VALUES (?, ?)', [(n, layer) for layer, names in NODES.items() for n in names])
    con.executemany('INSERT INTO uses VALUES (?, ?)', USES)
    con.executemany('INSERT INTO customer VALUES (?, ?, ?, ?, ?)', CUSTOMERS)
    return con


def affected(con, name):
    """Everything that depends on an item, directly or not, as {layer: [names]}."""
    rows = con.execute("""WITH RECURSIVE up(name) AS (SELECT ? UNION SELECT u.item FROM uses u JOIN up ON u.needs = up.name)
                          SELECT layer, name FROM up JOIN node USING (name) WHERE name <> ? ORDER BY layer, name""", (name, name))
    out = {}
    for layer, n in rows:
        out.setdefault(layer, []).append(n)
    return out


def checks(con):
    """Data held by several applications, data that no application holds, and items nothing depends on."""
    several = con.execute("""SELECT u.item, group_concat(u.needs, ', ') FROM uses u JOIN node n ON n.name = u.item
                             WHERE n.layer = 'data' GROUP BY u.item HAVING count(*) > 1 ORDER BY u.item""").fetchall()
    unused = [n for n, in con.execute("""SELECT name FROM node WHERE layer <> 'business'
                                         AND name NOT IN (SELECT needs FROM uses) ORDER BY name""")]
    homeless = [n for n, in con.execute("""SELECT name FROM node WHERE layer = 'data'
                                           AND name NOT IN (SELECT item FROM uses) ORDER BY name""")]
    return several, homeless, unused


def customer_overlap(con):
    """How many real customers hide behind the local records, matched on KYC reference?"""
    records, people, no_key = con.execute('SELECT count(*), count(DISTINCT kyc_ref), sum(kyc_ref IS NULL) FROM customer').fetchone()
    conflicts = con.execute("""SELECT kyc_ref, count(DISTINCT app), group_concat(DISTINCT email) FROM customer WHERE kyc_ref IS NOT NULL
                               GROUP BY kyc_ref HAVING count(DISTINCT email) > 1 ORDER BY kyc_ref""").fetchall()
    return records, people, no_key, conflicts
