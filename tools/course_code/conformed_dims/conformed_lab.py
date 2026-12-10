"""Conformed dimensions and keys: one customer dimension for two source systems.

    python conformed_lab.py

Two synthetic source systems know the same customers under different natural keys and spell attributes differently:
the card system (card_customer_no, email, tier 'GOLD') and the loan system (loan_party_id, national_id, tier 'Gold').
1. Non-conformed: each fact has its own customer dimension; drilling across by tier does not line up.
2. Key map: (source_system, source_key) -> one surrogate key, using a matching rule. Reloading never renumbers.
3. Conformed dimension: standardised attributes; drill-across aggregates each fact separately, then joins.
4. Hash keys versus sequence keys.
5. The bus matrix: which business processes share which conformed dimensions.
All data is invented.
"""
import hashlib
import sqlite3

CARD_CUSTOMERS = [('CC-01', 'asha.rao@example.com', 'AB123456C', 'GOLD'), ('CC-02', 'ben.h@example.com', None, 'STD'),
                  ('CC-03', 'Chen.Li@Example.com', 'CD654321A', 'GOLD')]
LOAN_PARTIES = [('LP-9', 'AB123456C', 'asha.rao@example.com', 'Gold'), ('LP-7', 'CD654321A', 'chen.li@example.com',
                                                                         'Gold'),
                ('LP-5', 'EF111222B', 'dara@example.com', 'Standard')]
CARD_SPEND = [('CC-01', 120.0), ('CC-01', 80.0), ('CC-02', 45.0), ('CC-03', 300.0)]
LOAN_BALANCES = [('LP-9', 9000.0), ('LP-7', 4000.0), ('LP-5', 2500.0)]
TIER_MAP = {'GOLD': 'Gold', 'Gold': 'Gold', 'STD': 'Standard', 'Standard': 'Standard'}


def norm_email(e):
    return e.strip().lower() if e else None


def build_key_map(con):
    """Assign surrogate keys. Matching rule: same national ID, else same normalised email. Existing mappings are
    kept, so a reload never changes a key that facts already use."""
    con.execute('CREATE TABLE IF NOT EXISTS key_map (source_system TEXT, source_key TEXT, customer_key INTEGER, '
                'PRIMARY KEY (source_system, source_key))')
    con.execute('CREATE TABLE IF NOT EXISTS key_seq (next_key INTEGER)')
    if not con.execute('SELECT COUNT(*) FROM key_seq').fetchone()[0]:
        con.execute('INSERT INTO key_seq VALUES (1)')
    records = [('card', k, nid, norm_email(e)) for k, e, nid, _ in CARD_CUSTOMERS] + \
              [('loan', k, nid, norm_email(e)) for k, nid, e, _ in LOAN_PARTIES]
    by_nid, by_email = {}, {}
    for sys_, key, nid, email in records:                      # what is already mapped stays mapped
        row = con.execute('SELECT customer_key FROM key_map WHERE source_system = ? AND source_key = ?',
                          (sys_, key)).fetchone()
        if row:
            if nid:
                by_nid[nid] = row[0]
            if email:
                by_email[email] = row[0]
    for sys_, key, nid, email in records:
        if con.execute('SELECT 1 FROM key_map WHERE source_system = ? AND source_key = ?', (sys_, key)).fetchone():
            continue
        ck = (nid and by_nid.get(nid)) or (email and by_email.get(email))
        if not ck:
            ck = con.execute('SELECT next_key FROM key_seq').fetchone()[0]
            con.execute('UPDATE key_seq SET next_key = next_key + 1')
        con.execute('INSERT INTO key_map VALUES (?, ?, ?)', (sys_, key, ck))
        if nid:
            by_nid[nid] = ck
        if email:
            by_email[email] = ck


def build_dim(con):
    con.execute('DROP TABLE IF EXISTS dim_customer')
    con.execute('CREATE TABLE dim_customer (customer_key INTEGER PRIMARY KEY, tier TEXT, email TEXT, '
                'in_card INTEGER, in_loan INTEGER)')
    attrs = {}
    for k, e, _, tier in CARD_CUSTOMERS:
        ck = con.execute("SELECT customer_key FROM key_map WHERE source_system='card' AND source_key=?", (k,)).fetchone()[0]
        attrs.setdefault(ck, {'tier': TIER_MAP[tier], 'email': norm_email(e), 'card': 0, 'loan': 0})['card'] = 1
    for k, _, e, tier in LOAN_PARTIES:                         # survivorship: the loan system wins for tier
        ck = con.execute("SELECT customer_key FROM key_map WHERE source_system='loan' AND source_key=?", (k,)).fetchone()[0]
        a = attrs.setdefault(ck, {'tier': TIER_MAP[tier], 'email': norm_email(e), 'card': 0, 'loan': 0})
        a['tier'], a['loan'] = TIER_MAP[tier], 1
    con.executemany('INSERT INTO dim_customer VALUES (?, ?, ?, ?, ?)',
                    [(k, a['tier'], a['email'], a['card'], a['loan']) for k, a in sorted(attrs.items())])


def main():
    con = sqlite3.connect(':memory:')

    print('1. Non-conformed: each system\'s own tier labels')
    card = {}
    for (k, amt) in CARD_SPEND:
        tier = next(t for c, _, _, t in CARD_CUSTOMERS if c == k)
        card[tier] = card.get(tier, 0) + amt
    loan = {}
    for (k, bal) in LOAN_BALANCES:
        tier = next(t for p, _, _, t in LOAN_PARTIES if p == k)
        loan[tier] = loan.get(tier, 0) + bal
    print(f'   card spend by tier: {card}')
    print(f'   loan balance by tier: {loan}')
    print(f'   tiers in common: {sorted(set(card) & set(loan)) or "none"}: the two reports cannot be combined\n')

    print('2. Key map (source_system, source_key) -> customer_key')
    build_key_map(con)
    for r in con.execute('SELECT * FROM key_map ORDER BY customer_key, source_system'):
        print(f'   {r[0]:<4} {r[1]:<6} -> {r[2]}')
    before = con.execute('SELECT * FROM key_map ORDER BY 1, 2').fetchall()
    build_key_map(con)                                         # a reload
    print(f'   reload: keys unchanged = {before == con.execute("SELECT * FROM key_map ORDER BY 1, 2").fetchall()}\n')

    print('3. Conformed dimension and drill-across')
    build_dim(con)
    for r in con.execute('SELECT * FROM dim_customer ORDER BY 1'):
        print(f'   key {r[0]}: tier {r[1]:<8} email {r[2]:<22} card {r[3]} loan {r[4]}')
    con.execute('CREATE TABLE fact_card_spend (customer_key INTEGER, amount NUMERIC)')
    con.execute('CREATE TABLE fact_loan_balance (customer_key INTEGER, balance NUMERIC)')
    con.executemany('INSERT INTO fact_card_spend SELECT customer_key, ? FROM key_map WHERE source_system = '
                    "'card' AND source_key = ?", [(a, k) for k, a in CARD_SPEND])
    con.executemany('INSERT INTO fact_loan_balance SELECT customer_key, ? FROM key_map WHERE source_system = '
                    "'loan' AND source_key = ?", [(b, k) for k, b in LOAN_BALANCES])
    # drill-across: aggregate each fact to the conformed attribute separately, then join the results
    rows = con.execute('''
        WITH s AS (SELECT d.tier, SUM(f.amount) AS card_spend FROM fact_card_spend f
                   JOIN dim_customer d USING (customer_key) GROUP BY d.tier),
             l AS (SELECT d.tier, SUM(f.balance) AS loan_balance FROM fact_loan_balance f
                   JOIN dim_customer d USING (customer_key) GROUP BY d.tier)
        SELECT COALESCE(s.tier, l.tier), COALESCE(card_spend, 0), COALESCE(loan_balance, 0)
        FROM s FULL OUTER JOIN l ON l.tier = s.tier ORDER BY 1''').fetchall()
    for r in rows:
        print(f'   {r[0]:<8} card spend {r[1]:>7.2f}   loan balance {r[2]:>8.2f}')
    both = con.execute('SELECT COUNT(*) FROM dim_customer WHERE in_card = 1 AND in_loan = 1').fetchone()[0]
    print(f'   customers with both products: {both} (only countable once identities are conformed)')
    wrong = con.execute('''SELECT d.tier, SUM(s.amount), SUM(l.balance) FROM dim_customer d
                           JOIN fact_card_spend s USING (customer_key) JOIN fact_loan_balance l USING (customer_key)
                           GROUP BY d.tier''').fetchall()
    print(f'   joining both facts directly instead (fan-out, and card-only or loan-only customers dropped): {wrong}\n')

    print('4. Surrogate key styles')
    for sys_, key in [('card', 'CC-01'), ('loan', 'LP-9')]:
        h = hashlib.sha256(f'{sys_}|{key}'.encode()).hexdigest()[:16]
        print(f'   hash of ({sys_}, {key}): {h}  (deterministic, but differs per source: matching still needed)')
    print('   sequence keys: compact integers, need the key map to stay stable across reloads\n')

    print('5. Bus matrix (business processes x conformed dimensions)')
    dims = ['date', 'customer', 'product', 'branch', 'merchant']
    matrix = {'card transactions': {'date', 'customer', 'product', 'merchant'},
              'loan repayments': {'date', 'customer', 'product', 'branch'},
              'account balances (month-end)': {'date', 'customer', 'product', 'branch'},
              'complaints': {'date', 'customer', 'product', 'branch'}}
    print(('   ' + ' ' * 30 + ' '.join(f'{d:<9}' for d in dims)).rstrip())
    for proc, ds in matrix.items():
        print((f'   {proc:<30}' + ' '.join(f'{"X" if d in ds else ".":<9}' for d in dims)).rstrip())


if __name__ == '__main__':
    main()
