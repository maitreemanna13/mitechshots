"""Landing, bronze, silver, gold: what each layer promises, shown with two rules that can be wrong. Meridale is fictional."""
import csv
import io
import json
import sqlite3

# The till system keeps its files for two days only. After that, our copy is the only one.
FILES = {
    1: 'id,shop,day,amount,kind\n1,S1,1,10.00,sale\n2,S1,1,4.50,sale\n3,S2,1,7.00,sale\n',
    2: 'id,shop,day,amount,kind\n4,S1,2,12.00,sale\n5,S2,2,3.00,refund\n5,S2,2,3.00,refund\n6,S2,2,abc,sale\n',
    3: 'id,shop,day,amount,kind\n7,S2,3,9.00,sale\n8,S1,2,5.00,sale\n',             # row 8 belongs to day 2 and comes late
    4: 'id,shop,day,amount,kind\n9,S1,4,20.00,sale\n10,S1,4,2.00,refund\n',
}
SOURCE_KEEPS_DAYS = 2


def build():
    con = sqlite3.connect(':memory:')
    con.execute('CREATE TABLE bronze (file INT, line INT, raw TEXT, PRIMARY KEY (file, line))')
    con.execute('CREATE TABLE silver (id INT PRIMARY KEY, shop TEXT, day INT, pence INT, kind TEXT, file INT)')
    con.execute('CREATE TABLE rejected (file INT, line INT, reason TEXT, PRIMARY KEY (file, line))')
    con.execute('CREATE TABLE gold (shop TEXT, day INT, pence INT, PRIMARY KEY (shop, day))')
    return con


def to_bronze(con, file):
    """As received, with its origin. No rule is applied here, so nothing can be lost by a wrong rule."""
    for line, row in enumerate(csv.DictReader(io.StringIO(FILES[file])), 1):
        con.execute('INSERT OR IGNORE INTO bronze VALUES (?,?,?)', (file, line, json.dumps(row)))


def clean_v1(row):
    """The first version forgot that a refund takes money away."""
    return round(float(row['amount']) * 100)


def clean_v2(row):
    pence = round(float(row['amount']) * 100)
    return -pence if row['kind'] == 'refund' else pence


def to_silver(con, files, clean):
    """One typed row per sale. Returns the days that changed, including days reached by late rows."""
    changed = set()
    for file in files:
        for line, raw in con.execute('SELECT line, raw FROM bronze WHERE file = ?', (file,)).fetchall():
            row = json.loads(raw)
            try:
                values = (int(row['id']), row['shop'], int(row['day']), clean(row), row['kind'], file)
            except ValueError as e:
                con.execute('INSERT OR IGNORE INTO rejected VALUES (?,?,?)', (file, line, str(e)))
                continue
            con.execute('INSERT OR REPLACE INTO silver VALUES (?,?,?,?,?,?)', values)
            changed.add(values[2])
    return changed


def to_gold(con, days):
    """Rebuild only the days that changed."""
    for day in days:
        con.execute('DELETE FROM gold WHERE day = ?', (day,))
        con.execute('INSERT INTO gold SELECT shop, day, sum(pence) FROM silver WHERE day = ? GROUP BY shop, day', (day,))


def account_for(con):
    """Every bronze row is in silver, a repeat, or rejected."""
    bronze, silver, rejected = (con.execute(f'SELECT count(*) FROM {t}').fetchone()[0] for t in ('bronze', 'silver', 'rejected'))
    return bronze, silver, rejected, bronze - silver - rejected


def available_at_source(today):
    return [f for f in FILES if f > today - SOURCE_KEEPS_DAYS]
