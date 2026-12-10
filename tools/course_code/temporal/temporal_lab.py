"""Temporal lab: a bitemporal table with retroactive corrections, and late-arriving facts and dimensions
against a Type 2 dimension (point-in-time lookup, inferred members, splitting a version and re-pointing facts).

Standard library only. The customers and amounts are invented.
Run:  python temporal_lab.py
"""
import sqlite3

HIGH = '9999-12-31'

# ===================================================================== part A: bitemporal
# valid time  = when the fact was true in the business (valid_from, valid_to)
# record time = when the database believed it          (rec_from, rec_to)
BT_DDL = '''
CREATE TABLE customer_segment_bt (
    customer_id TEXT NOT NULL, segment TEXT NOT NULL,
    valid_from TEXT NOT NULL, valid_to TEXT NOT NULL,
    rec_from   TEXT NOT NULL, rec_to   TEXT NOT NULL);
'''

# Each assertion: (recorded_at, customer, segment, valid_from, valid_to)
ASSERTIONS = [
    ('2026-01-05', 'C1', 'Mass', '2026-01-01', HIGH),
    ('2026-02-03', 'C1', 'Affluent', '2026-02-01', HIGH),
    # Discovered on 10 March: C1 had in fact been Affluent since 20 January.
    ('2026-03-10', 'C1', 'Affluent', '2026-01-20', '2026-02-01'),
]

# Rows currently believed (rec_to = HIGH) whose valid period overlaps the new assertion.
BT_OVERLAP = '''
SELECT rowid, segment, valid_from, valid_to FROM customer_segment_bt
WHERE customer_id = :cid AND rec_to = :high AND valid_from < :vt AND valid_to > :vf'''
# Nothing is deleted or changed except closing record time.
BT_CLOSE = 'UPDATE customer_segment_bt SET rec_to = :at WHERE rowid = :rid'
BT_INSERT = '''INSERT INTO customer_segment_bt VALUES (:cid, :seg, :vf, :vt, :at, :high)'''

# The bitemporal question: what was true on :valid_date, as we knew it on :known_at?
BT_AS_OF = '''
SELECT segment FROM customer_segment_bt
WHERE customer_id = :cid
  AND valid_from <= :valid_date AND :valid_date < valid_to
  AND rec_from   <= :known_at   AND :known_at   < rec_to'''

BT_CHECKS = {
    # Among current beliefs, valid periods for one customer must not overlap.
    'overlapping current valid periods': '''
SELECT COUNT(*) FROM customer_segment_bt a JOIN customer_segment_bt b
  ON a.customer_id = b.customer_id AND a.rowid < b.rowid
 AND a.rec_to = :high AND b.rec_to = :high
 AND a.valid_from < b.valid_to AND b.valid_from < a.valid_to''',
    # No (valid date, known date) point may be covered by two rows.
    'overlapping bitemporal rectangles': '''
SELECT COUNT(*) FROM customer_segment_bt a JOIN customer_segment_bt b
  ON a.customer_id = b.customer_id AND a.rowid < b.rowid
 AND a.valid_from < b.valid_to AND b.valid_from < a.valid_to
 AND a.rec_from < b.rec_to AND b.rec_from < a.rec_to''',
}


def bt_assert(con, recorded_at, cid, segment, vf, vt):
    """Record that cid had segment during [vf, vt), as learnt at recorded_at."""
    p = {'cid': cid, 'vf': vf, 'vt': vt, 'high': HIGH, 'at': recorded_at}
    for rid, seg, ovf, ovt in con.execute(BT_OVERLAP, p).fetchall():
        con.execute(BT_CLOSE, {'at': recorded_at, 'rid': rid})
        # Re-assert the parts of the old belief that the new assertion does not cover.
        if ovf < vf:
            con.execute(BT_INSERT, {**p, 'seg': seg, 'vf': ovf, 'vt': vf})
        if ovt > vt:
            con.execute(BT_INSERT, {**p, 'seg': seg, 'vf': vt, 'vt': ovt})
    con.execute(BT_INSERT, {**p, 'seg': segment})


def build_bitemporal():
    con = sqlite3.connect(':memory:')
    con.executescript(BT_DDL)
    for a in ASSERTIONS:
        bt_assert(con, *a)
    con.commit()
    return con


def bt_as_of(con, cid, valid_date, known_at):
    row = con.execute(BT_AS_OF, {'cid': cid, 'valid_date': valid_date, 'known_at': known_at}).fetchone()
    return row[0] if row else None


VALID_DATES = ['2026-01-10', '2026-01-25', '2026-02-10']
KNOWN_DATES = ['2026-01-31', '2026-02-28', '2026-03-31']


def bt_grid(con, cid='C1'):
    return {(v, k): bt_as_of(con, cid, v, k) for v in VALID_DATES for k in KNOWN_DATES}


# ===================================================================== part B: late-arriving data
DIM_DDL = '''
CREATE TABLE dim_customer (
    customer_key INTEGER PRIMARY KEY, customer_id TEXT NOT NULL, segment TEXT NOT NULL,
    valid_from TEXT NOT NULL, valid_to TEXT NOT NULL, is_current INTEGER NOT NULL, is_inferred INTEGER NOT NULL);
CREATE TABLE fact_txn (
    txn_id TEXT PRIMARY KEY, customer_key INTEGER NOT NULL, txn_date TEXT NOT NULL,
    amount INTEGER NOT NULL, loaded_on TEXT NOT NULL);
CREATE TABLE stg_txn (txn_id TEXT, customer_id TEXT, txn_date TEXT, amount INTEGER);
'''

INITIAL_DIM = [
    (1, 'C1', 'Mass', '2026-01-01', '2026-02-01', 0, 0),
    (2, 'C2', 'Mass', '2026-01-01', HIGH, 1, 0),
    (3, 'C1', 'Affluent', '2026-02-01', HIGH, 1, 0),
]

# Facts arriving per load date. t5 is for C9, who is not in the dimension yet.
FACT_BATCHES = {
    '2026-02-05': [('t1', 'C1', '2026-01-10', 100), ('t2', 'C1', '2026-01-25', 200),
                   ('t3', 'C1', '2026-02-03', 300), ('t4', 'C2', '2026-01-28', 50),
                   ('t5', 'C9', '2026-02-04', 80)],
    # t6 happened in early January but arrives in March: a late-arriving fact.
    '2026-03-10': [('t6', 'C2', '2026-01-05', 40)],
}

# 1. Early-arriving fact: create an inferred member for any customer the dimension does not know.
INFER_MEMBERS = '''
INSERT INTO dim_customer (customer_id, segment, valid_from, valid_to, is_current, is_inferred)
SELECT DISTINCT s.customer_id, 'Unknown', '1900-01-01', :high, 1, 1
FROM stg_txn s
WHERE NOT EXISTS (SELECT 1 FROM dim_customer d WHERE d.customer_id = s.customer_id)'''

# 2. Point-in-time lookup: the version valid on the transaction date, whatever the load date.
LOAD_FACTS = '''
INSERT INTO fact_txn (txn_id, customer_key, txn_date, amount, loaded_on)
SELECT s.txn_id, d.customer_key, s.txn_date, s.amount, :load_date
FROM stg_txn s
JOIN dim_customer d ON d.customer_id = s.customer_id
                   AND s.txn_date >= d.valid_from AND s.txn_date < d.valid_to
WHERE NOT EXISTS (SELECT 1 FROM fact_txn f WHERE f.txn_id = s.txn_id)'''

# 3. The real record for an inferred member arrives: overwrite it in place (Type 1 on the inferred row),
#    so facts already pointing at it keep their key.
RESOLVE_INFERRED = '''
UPDATE dim_customer SET segment = :segment, is_inferred = 0
WHERE customer_id = :cid AND is_inferred = 1'''

# 4. A late dimension change: split the version that covers the effective date.
SPLIT_FIND = '''
SELECT customer_key, segment, valid_from, valid_to, is_current FROM dim_customer
WHERE customer_id = :cid AND valid_from < :eff AND :eff < valid_to'''
SPLIT_END = 'UPDATE dim_customer SET valid_to = :eff, is_current = 0 WHERE customer_key = :key'
SPLIT_INSERT = '''
INSERT INTO dim_customer (customer_id, segment, valid_from, valid_to, is_current, is_inferred)
VALUES (:cid, :segment, :eff, :old_to, :is_current, 0)'''
# Facts dated inside the new version's range move to it.
REPOINT = '''
UPDATE fact_txn SET customer_key = :new_key
WHERE customer_key = :old_key AND txn_date >= :eff AND txn_date < :old_to'''

SPEND_AS_WAS = '''
SELECT d.segment, SUM(f.amount) AS spend, COUNT(*) AS txns
FROM fact_txn f JOIN dim_customer d ON d.customer_key = f.customer_key
GROUP BY d.segment ORDER BY d.segment'''

DIM_CHECKS = {
    'one current row per customer': '''SELECT COUNT(*) FROM (SELECT customer_id FROM dim_customer
                                       WHERE is_current = 1 GROUP BY 1 HAVING COUNT(*) <> 1)''',
    'overlapping versions': '''SELECT COUNT(*) FROM dim_customer a JOIN dim_customer b
                               ON a.customer_id = b.customer_id AND a.customer_key < b.customer_key
                              AND a.valid_from < b.valid_to AND b.valid_from < a.valid_to''',
    'facts outside their version': '''SELECT COUNT(*) FROM fact_txn f JOIN dim_customer d
                                      ON d.customer_key = f.customer_key
                                      WHERE NOT (f.txn_date >= d.valid_from AND f.txn_date < d.valid_to)''',
    'unresolved inferred members': 'SELECT COUNT(*) FROM dim_customer WHERE is_inferred = 1',
}


def new_dim():
    con = sqlite3.connect(':memory:')
    con.executescript(DIM_DDL)
    con.executemany('INSERT INTO dim_customer VALUES (?,?,?,?,?,?,?)', INITIAL_DIM)
    return con


def load_facts(con, load_date):
    con.execute('DELETE FROM stg_txn')
    con.executemany('INSERT INTO stg_txn VALUES (?,?,?,?)', FACT_BATCHES[load_date])
    inferred = con.execute(INFER_MEMBERS, {'high': HIGH}).rowcount
    loaded = con.execute(LOAD_FACTS, {'load_date': load_date}).rowcount
    con.commit()
    return inferred, loaded


def resolve_inferred(con, cid, segment):
    n = con.execute(RESOLVE_INFERRED, {'cid': cid, 'segment': segment}).rowcount
    con.commit()
    return n


def late_change(con, cid, segment, eff):
    """Apply a change effective on eff that arrived after later versions exist. Returns facts re-pointed."""
    row = con.execute(SPLIT_FIND, {'cid': cid, 'eff': eff}).fetchone()
    if row is None:
        return 0                      # eff is already a version boundary, or before history: nothing to split
    old_key, old_segment, _, old_to, is_current = row
    if old_segment == segment:
        return 0                      # no actual change: re-applying the same late change is a no-op
    con.execute(SPLIT_END, {'eff': eff, 'key': old_key})
    new_key = con.execute(SPLIT_INSERT, {'cid': cid, 'segment': segment, 'eff': eff, 'old_to': old_to,
                                         'is_current': is_current}).lastrowid
    moved = con.execute(REPOINT, {'new_key': new_key, 'old_key': old_key, 'eff': eff, 'old_to': old_to}).rowcount
    con.commit()
    return moved


def checks(con):
    return {name: con.execute(sql).fetchone()[0] for name, sql in DIM_CHECKS.items()}


def spend(con):
    return con.execute(SPEND_AS_WAS).fetchall()


def build_late():
    """Run part B end to end and return the connection."""
    con = new_dim()
    load_facts(con, '2026-02-05')
    resolve_inferred(con, 'C9', 'Mass')
    load_facts(con, '2026-03-10')
    late_change(con, 'C1', 'Affluent', '2026-01-20')
    return con


def table(con, sql, params=()):
    cur = con.execute(sql, params)
    cols = [d[0] for d in cur.description]
    rows = [['' if v is None else str(v) for v in r] for r in cur.fetchall()]
    widths = [max(len(c), *(len(r[i]) for r in rows)) if rows else len(c) for i, c in enumerate(cols)]
    out = ['  '.join(c.ljust(w) for c, w in zip(cols, widths)).rstrip(), '  '.join('-' * w for w in widths)]
    out += ['  '.join(v.ljust(w) for v, w in zip(r, widths)).rstrip() for r in rows]
    return '\n'.join(out)


def main():
    print('PART A: bitemporal')
    con = build_bitemporal()
    print(table(con, '''SELECT customer_id, segment, valid_from, valid_to, rec_from, rec_to
                        FROM customer_segment_bt ORDER BY rec_from, valid_from'''))
    print('\nSegment of C1 on a valid date (rows) as known on a date (columns)')
    grid = bt_grid(con)
    print('valid date   ' + '  '.join(f'known {k}' for k in KNOWN_DATES))
    for v in VALID_DATES:
        print(f'{v}   ' + '  '.join(f'{grid[(v, k)]:<16}' for k in KNOWN_DATES).rstrip())
    print('Checks (all 0):', {n: con.execute(s, {'high': HIGH}).fetchone()[0] for n, s in BT_CHECKS.items()})

    print('\nPART B: late-arriving data against a Type 2 dimension')
    con = new_dim()
    inferred, loaded = load_facts(con, '2026-02-05')
    print(f'Load 02-05: {loaded} facts loaded, {inferred} inferred member created (C9)')
    print(table(con, '''SELECT f.txn_id, f.txn_date, d.customer_id, f.customer_key, d.segment, d.is_inferred
                        FROM fact_txn f JOIN dim_customer d USING (customer_key) ORDER BY f.txn_id'''))
    print('Spend as was:', spend(con))

    print('\n02-07: C9\'s record arrives (Mass); inferred rows updated in place:', resolve_inferred(con, 'C9', 'Mass'))
    inferred, loaded = load_facts(con, '2026-03-10')
    print(f'Load 03-10: {loaded} late fact loaded (t6, dated 2026-01-05), {inferred} inferred members')
    print('t6 joined to key', con.execute("SELECT customer_key FROM fact_txn WHERE txn_id = 't6'").fetchone()[0],
          '(C2\'s version valid on 2026-01-05)')
    print('Spend as was:', spend(con))

    print('\n03-10: late change, C1 Affluent effective 2026-01-20 (after the 02-01 version exists)')
    print('Facts re-pointed:', late_change(con, 'C1', 'Affluent', '2026-01-20'))
    print('Re-applying the same late change re-points:', late_change(con, 'C1', 'Affluent', '2026-01-20'))
    print(table(con, 'SELECT * FROM dim_customer ORDER BY customer_id, valid_from'))
    print('Spend as was:', spend(con))
    print('Checks (all 0):', checks(con))


if __name__ == '__main__':
    main()
