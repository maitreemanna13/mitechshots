"""Slowly changing dimensions in SQL (SQLite): Types 0, 1, 2, 3 and 6 on one customer dimension, plus a Type 4
mini-dimension.

    python scd_lab.py

Daily change batches from a synthetic bank's customer system are applied with set-based SQL:
    Type 0  date_of_birth and original_segment: never change after first load
    Type 1  email: overwritten, no history
    Type 2  segment and city: a new row per change, with valid_from, valid_to and is_current
    Type 3  previous_segment: the value before the latest change, on the current row
    Type 6  current_segment: Type 1 overwrite of the current value onto every historical row (1 + 2 + 3)
    Type 4  credit_band: a rapidly changing attribute moved to a mini-dimension referenced by the fact
Applying the same batch twice changes nothing. Facts are joined to the version valid on their date ("as was") or to
current_segment ("as is").
"""
import sqlite3

BATCHES = {
    '2026-01-01': [('C1', 'Asha', '1985-04-02', 'asha@example.com', 'Mass', 'Leeds', 'B'),
                   ('C2', 'Ben', '1990-09-12', 'ben@example.com', 'Mass', 'York', 'C')],
    '2026-02-01': [('C1', 'Asha', '1985-04-02', 'asha@example.com', 'Affluent', 'Leeds', 'A'),
                   ('C2', 'Ben', '1990-09-12', 'ben.hall@example.com', 'Mass', 'York', 'C')],
    '2026-03-01': [('C1', 'Asha', '1985-04-02', 'asha@example.com', 'Affluent', 'London', 'A'),
                   ('C2', 'Ben', '1999-01-01', 'ben.hall@example.com', 'Mass', 'York', 'B'),   # DOB "correction"
                   ('C3', 'Chen', '1978-01-30', 'chen@example.com', 'Private', 'Bristol', 'A')],
}
TXNS = [('C1', '2026-01-15', 100), ('C1', '2026-02-10', 250), ('C1', '2026-03-05', 400),
        ('C2', '2026-01-20', 60), ('C2', '2026-03-02', 90), ('C3', '2026-03-03', 700)]
HIGH_DATE = '9999-12-31'

DDL = '''
CREATE TABLE stg_customer (customer_id TEXT, name TEXT, date_of_birth TEXT, email TEXT, segment TEXT, city TEXT,
                           credit_band TEXT);
CREATE TABLE dim_customer (
    customer_key INTEGER PRIMARY KEY AUTOINCREMENT,
    customer_id TEXT NOT NULL,             -- natural key
    name TEXT, date_of_birth TEXT,         -- Type 0
    original_segment TEXT,                 -- Type 0
    email TEXT,                            -- Type 1
    segment TEXT, city TEXT,               -- Type 2
    previous_segment TEXT,                 -- Type 3
    current_segment TEXT,                  -- Type 6
    valid_from TEXT NOT NULL, valid_to TEXT NOT NULL, is_current INTEGER NOT NULL);
CREATE TABLE dim_credit_band (credit_band_key INTEGER PRIMARY KEY AUTOINCREMENT, credit_band TEXT UNIQUE);
CREATE TABLE fact_txn (customer_id TEXT, txn_date TEXT, amount NUMERIC, customer_key INTEGER, credit_band_key INTEGER);
CREATE TABLE customer_credit_band (customer_id TEXT, as_of TEXT, credit_band_key INTEGER,
                                   PRIMARY KEY (customer_id, as_of));
'''

# One batch, set-based. :d is the batch (business effective) date.
APPLY = [
    # Type 1: overwrite email on every row of the customer (history rows too, so no old email survives)
    '''UPDATE dim_customer SET email = (SELECT s.email FROM stg_customer s WHERE s.customer_id = dim_customer.customer_id)
       WHERE customer_id IN (SELECT s.customer_id FROM stg_customer s JOIN dim_customer d
                             ON d.customer_id = s.customer_id AND d.is_current = 1 AND d.email <> s.email)''',
    # Type 2: expire the current row when a Type 2 attribute changed (and only if the batch is newer)
    '''UPDATE dim_customer SET valid_to = :d, is_current = 0
       WHERE is_current = 1 AND valid_from < :d AND customer_id IN (
           SELECT s.customer_id FROM stg_customer s JOIN dim_customer d
           ON d.customer_id = s.customer_id AND d.is_current = 1
           WHERE d.segment <> s.segment OR d.city <> s.city)''',
    # Type 2 insert: new customers, and customers whose current row was just expired. Type 0 attributes are
    # copied from the first row; Type 3 previous_segment comes from the expired row.
    '''INSERT INTO dim_customer (customer_id, name, date_of_birth, original_segment, email, segment, city,
                                 previous_segment, current_segment, valid_from, valid_to, is_current)
       SELECT s.customer_id,
              COALESCE(f.name, s.name), COALESCE(f.date_of_birth, s.date_of_birth),
              COALESCE(f.original_segment, s.segment), s.email, s.segment, s.city,
              CASE WHEN p.segment <> s.segment THEN p.segment ELSE p.previous_segment END,
              s.segment, :d, :hi, 1
       FROM stg_customer s
       LEFT JOIN dim_customer cur ON cur.customer_id = s.customer_id AND cur.is_current = 1
       LEFT JOIN dim_customer p ON p.customer_id = s.customer_id AND p.valid_to = :d
       LEFT JOIN dim_customer f ON f.customer_id = s.customer_id
            AND f.valid_from = (SELECT MIN(valid_from) FROM dim_customer x WHERE x.customer_id = s.customer_id)
       WHERE cur.customer_key IS NULL''',
    # Type 6: copy the current segment onto every row of the customer
    '''UPDATE dim_customer SET current_segment = (SELECT c.segment FROM dim_customer c
                                                  WHERE c.customer_id = dim_customer.customer_id AND c.is_current = 1)''',
    # Type 4: credit band lives in a mini-dimension; record the band per customer per batch
    '''INSERT OR IGNORE INTO dim_credit_band (credit_band) SELECT DISTINCT credit_band FROM stg_customer''',
    '''INSERT OR IGNORE INTO customer_credit_band
       SELECT s.customer_id, :d, b.credit_band_key FROM stg_customer s JOIN dim_credit_band b USING (credit_band)''',
]


def apply_batch(con, d):
    con.execute('DELETE FROM stg_customer')
    con.executemany('INSERT INTO stg_customer VALUES (?, ?, ?, ?, ?, ?, ?)', BATCHES[d])
    for sql in APPLY:
        con.execute(sql, {'d': d, 'hi': HIGH_DATE})


def load_facts(con):
    con.execute('DELETE FROM fact_txn')
    con.executemany('INSERT INTO fact_txn (customer_id, txn_date, amount) VALUES (?, ?, ?)', TXNS)
    # point-in-time key lookup: the version valid on the transaction date (half-open range)
    con.execute('''UPDATE fact_txn SET customer_key = (
                       SELECT d.customer_key FROM dim_customer d WHERE d.customer_id = fact_txn.customer_id
                       AND fact_txn.txn_date >= d.valid_from AND fact_txn.txn_date < d.valid_to),
                   credit_band_key = (
                       SELECT b.credit_band_key FROM customer_credit_band b WHERE b.customer_id = fact_txn.customer_id
                       AND b.as_of = (SELECT MAX(as_of) FROM customer_credit_band x
                                      WHERE x.customer_id = fact_txn.customer_id AND x.as_of <= fact_txn.txn_date))''')


CHECKS = {
    'one current row per customer':
        'SELECT COUNT(*) FROM (SELECT customer_id FROM dim_customer WHERE is_current = 1 GROUP BY 1 HAVING COUNT(*) <> 1)',
    'no overlapping validity ranges':
        '''SELECT COUNT(*) FROM dim_customer a JOIN dim_customer b ON a.customer_id = b.customer_id
           AND a.customer_key < b.customer_key AND a.valid_from < b.valid_to AND b.valid_from < a.valid_to''',
    'no gaps between versions':
        '''SELECT COUNT(*) FROM dim_customer a WHERE a.is_current = 0 AND NOT EXISTS (
           SELECT 1 FROM dim_customer b WHERE b.customer_id = a.customer_id AND b.valid_from = a.valid_to)''',
    'every fact found its version': 'SELECT COUNT(*) FROM fact_txn WHERE customer_key IS NULL',
}


def show_dim(con):
    cols = ['customer_key', 'customer_id', 'date_of_birth', 'original_segment', 'email', 'segment', 'city',
            'previous_segment', 'current_segment', 'valid_from', 'valid_to', 'is_current']
    print('   ' + ' | '.join(['key', 'id', 'dob(0)', 'orig(0)', 'email(1)', 'seg(2)', 'city(2)', 'prev(3)',
                              'curr(6)', 'from', 'to', 'cur']))
    for r in con.execute(f'SELECT {", ".join(cols)} FROM dim_customer ORDER BY customer_id, valid_from'):
        print('   ' + ' | '.join('-' if v is None else str(v) for v in r))


def main():
    con = sqlite3.connect(':memory:')
    con.executescript(DDL)
    for d in BATCHES:
        apply_batch(con, d)
    print('1. Dimension after three batches (column type in brackets)')
    show_dim(con)
    before = con.execute('SELECT * FROM dim_customer ORDER BY customer_key').fetchall()
    apply_batch(con, '2026-03-01')                          # the last batch arrives again
    print(f'\n2. Re-applying the 2026-03-01 batch: dimension unchanged = '
          f'{before == con.execute("SELECT * FROM dim_customer ORDER BY customer_key").fetchall()}')
    print('   Ben\'s date of birth stays 1990-09-12 (Type 0): a "correction" in a Type 0 column needs a '
          'deliberate, audited fix, not a silent overwrite')

    load_facts(con)
    print('\n3. Checks (each must be 0)')
    for name, sql in CHECKS.items():
        print(f'   {name}: {con.execute(sql).fetchone()[0]}')

    print('\n4. Spend by segment: as was (Type 2 version on the transaction date) versus as is (Type 6)')
    was = con.execute('''SELECT d.segment, SUM(f.amount) FROM fact_txn f JOIN dim_customer d USING (customer_key)
                         GROUP BY 1 ORDER BY 1''').fetchall()
    now = con.execute('''SELECT d.current_segment, SUM(f.amount) FROM fact_txn f JOIN dim_customer d
                         USING (customer_key) GROUP BY 1 ORDER BY 1''').fetchall()
    print(f'   as was: {was}')
    print(f'   as is:  {now}')

    print('\n5. Type 4 mini-dimension: credit band on each transaction date')
    for r in con.execute('''SELECT f.customer_id, f.txn_date, b.credit_band FROM fact_txn f
                            JOIN dim_credit_band b USING (credit_band_key) ORDER BY 1, 2'''):
        print(f'   {r[0]} {r[1]} band {r[2]}')
    print(f'   customer rows: {con.execute("SELECT COUNT(*) FROM dim_customer").fetchone()[0]} '
          '(credit band changes did not add any)')


if __name__ == '__main__':
    main()
