"""From a logical model to physical schemas for OLTP and OLAP.

    python model_lab.py

1. A logical model of a small bank, written as data: entities, attributes, identifiers and relationships with
   cardinality and optionality. check_model() finds the problems a review would find.
2. generate_ddl() derives a normalised physical schema (SQLite) from the logical model: keys, foreign keys,
   NOT NULL for mandatory relationships and an associative table for the many-to-many.
3. The database enforces the model: an orphan row and a duplicate key are rejected.
4. A denormalised copy shows an update anomaly that the normalised model prevents.
5. The same data reshaped for analysis (a small star schema) answers a business question with fewer joins.
All data is synthetic.
"""
import sqlite3

# relationship: (name, parent, child, child_cardinality, child_optional)
#   child_cardinality 'many' means one parent has many children; 'many-to-many' must be resolved before physical design
LOGICAL = {
    'entities': {
        'Branch': {'id': 'branch_id', 'attrs': {'branch_id': 'INTEGER', 'name': 'TEXT', 'region': 'TEXT'}},
        'Customer': {'id': 'customer_id', 'attrs': {'customer_id': 'INTEGER', 'full_name': 'TEXT',
                                                     'date_of_birth': 'TEXT', 'postcode': 'TEXT'}},
        'Product': {'id': 'product_code', 'attrs': {'product_code': 'TEXT', 'product_name': 'TEXT',
                                                     'product_type': 'TEXT'}},
        'Account': {'id': 'account_id', 'attrs': {'account_id': 'TEXT', 'opened_on': 'TEXT', 'status': 'TEXT'}},
        'Posting': {'id': 'posting_id', 'attrs': {'posting_id': 'INTEGER', 'posted_on': 'TEXT',
                                                   'amount': 'NUMERIC'}},
    },
    'relationships': [
        ('holds', 'Customer', 'Account', 'many-to-many', False),   # joint accounts: resolved below
        ('is_of', 'Product', 'Account', 'many', False),
        ('is_managed_at', 'Branch', 'Account', 'many', False),
        ('records', 'Account', 'Posting', 'many', False),
        ('referred', 'Customer', 'Customer', 'many', True),        # optional, recursive
    ],
}


def check_model(model):
    """Returns review findings for a logical model."""
    problems = []
    ents = model['entities']
    for name, e in ents.items():
        for part in (e['id'] if isinstance(e['id'], tuple) else (e['id'],)):
            if part not in e['attrs']:
                problems.append(f'{name}: identifier part {part} is not an attribute')
    for rel, parent, child, card, _ in model['relationships']:
        for side in (parent, child):
            if side not in ents:
                problems.append(f'{rel}: unknown entity {side}')
        if card == 'many-to-many':
            problems.append(f'{rel}: many-to-many between {parent} and {child} must be resolved with an '
                            'associative entity before physical design')
    return problems


def resolve_many_to_many(model):
    """Replaces each many-to-many with an associative entity and two one-to-many relationships."""
    ents = dict(model['entities'])
    rels = []
    for rel, parent, child, card, optional in model['relationships']:
        if card != 'many-to-many':
            rels.append((rel, parent, child, card, optional))
            continue
        assoc = f'{parent}{child}'
        pid, cid = ents[parent]['id'], ents[child]['id']
        ents[assoc] = {'id': (pid, cid), 'attrs': {pid: ents[parent]['attrs'][pid], cid: ents[child]['attrs'][cid],
                                                    'role': 'TEXT'}}
        rels += [(rel, parent, assoc, 'many', False), (rel, child, assoc, 'many', False)]
    return {'entities': ents, 'relationships': rels}


def snake(name):
    return ''.join('_' + c.lower() if c.isupper() else c for c in name).lstrip('_')


def generate_ddl(model):
    ents = model['entities']
    fks = {n: [] for n in ents}
    for rel, parent, child, _, optional in model['relationships']:
        pid = ents[parent]['id']
        col = pid if parent != child else f'{rel}_by_{pid}'
        fks[child].append((col, parent, pid, optional))
    out = []
    for name, e in ents.items():
        cols = [f'    {a} {t} NOT NULL' for a, t in e['attrs'].items()]
        for col, parent, pid, optional in fks[name]:
            if col not in e['attrs']:
                cols.append(f'    {col} {ents[parent]["attrs"][pid]}{"" if optional else " NOT NULL"}')
        key = e['id'] if isinstance(e['id'], tuple) else (e['id'],)
        cols.append(f'    PRIMARY KEY ({", ".join(key)})')
        for col, parent, pid, _ in fks[name]:
            cols.append(f'    FOREIGN KEY ({col}) REFERENCES {snake(parent)} ({pid})')
        out.append(f'CREATE TABLE {snake(name)} (\n' + ',\n'.join(cols) + '\n);')
    return '\n'.join(out)


def load(con):
    con.executemany('INSERT INTO branch VALUES (?, ?, ?)', [(1, 'Leeds Central', 'North'), (2, 'Bristol', 'South')])
    con.executemany('INSERT INTO customer VALUES (?, ?, ?, ?, ?)', [
        (1, 'Asha Rao', '1985-04-02', 'LS1 4AB', None), (2, 'Ben Hall', '1990-09-12', 'LS6 2CD', 1),
        (3, 'Chen Li', '1978-01-30', 'BS1 5EF', None)])
    con.executemany('INSERT INTO product VALUES (?, ?, ?)', [('CUR', 'Current account', 'deposit'),
                                                            ('SAV', 'Easy saver', 'deposit')])
    con.executemany('INSERT INTO account VALUES (?, ?, ?, ?, ?)', [
        ('A1', '2024-02-01', 'open', 'CUR', 1), ('A2', '2025-07-15', 'open', 'SAV', 1),
        ('A3', '2023-11-03', 'open', 'CUR', 2)])
    con.executemany('INSERT INTO customer_account VALUES (?, ?, ?)', [
        (1, 'A1', 'primary'), (2, 'A1', 'joint'), (1, 'A2', 'primary'), (3, 'A3', 'primary')])
    con.executemany('INSERT INTO posting VALUES (?, ?, ?, ?)', [
        (1, '2026-01-03', 1200, 'A1'), (2, '2026-01-09', -300, 'A1'), (3, '2026-01-10', 500, 'A2'),
        (4, '2026-01-12', 800, 'A3'), (5, '2026-02-01', -150, 'A1'), (6, '2026-02-04', -200, 'A3')])


def main():
    print('1. Review the logical model')
    for p in check_model(LOGICAL):
        print('  finding: ' + p)
    model = resolve_many_to_many(LOGICAL)
    print(f'  after resolving: {len(model["entities"])} entities, findings: {check_model(model) or "none"}\n')

    print('2. Physical DDL generated from the logical model')
    ddl = generate_ddl(model)
    print('\n'.join('  ' + line for line in ddl.splitlines()))
    print()

    print('3. The database enforces the model')
    con = sqlite3.connect(':memory:')
    con.execute('PRAGMA foreign_keys = ON')
    con.executescript(ddl)
    load(con)
    for label, sql in [('posting for an account that does not exist', "INSERT INTO posting VALUES (7, '2026-02-05', 10, 'A9')"),
                       ('the same customer added twice to one account', "INSERT INTO customer_account VALUES (1, 'A1', 'joint')"),
                       ('account without a product', "INSERT INTO account VALUES ('A4', '2026-01-01', 'open', NULL, 1)")]:
        try:
            con.execute(sql)
            print(f'  {label}: accepted (unexpected)')
        except sqlite3.IntegrityError as e:
            print(f'  {label}: rejected ({e})')
    print()

    print('4. Update anomaly in a denormalised copy')
    con.execute('''CREATE TABLE posting_wide AS
                   SELECT p.posting_id, p.posted_on, p.amount, a.account_id, c.customer_id, c.full_name, c.postcode
                   FROM posting p JOIN account a ON a.account_id = p.account_id
                   JOIN customer_account h ON h.account_id = a.account_id AND h.role = 'primary'
                   JOIN customer c ON c.customer_id = h.customer_id''')
    n = con.execute('SELECT COUNT(*) FROM posting_wide WHERE customer_id = 1').fetchone()[0]
    print(f"  Asha's postcode is stored in {n} rows of posting_wide and 1 row of customer")
    con.execute("UPDATE posting_wide SET postcode = 'LS2 9ZZ' WHERE posting_id = 1")   # an application updates one row
    vals = con.execute('SELECT DISTINCT postcode FROM posting_wide WHERE customer_id = 1 ORDER BY 1').fetchall()
    print(f"  after updating one row, Asha has {len(vals)} postcodes: {', '.join(v[0] for v in vals)}")
    con.execute("UPDATE customer SET postcode = 'LS2 9ZZ' WHERE customer_id = 1")
    print("  in the normalised model the same change is one row: no conflicting copies\n")

    print('5. OLAP: the same data as a star schema')
    con.executescript('''
        CREATE TABLE dim_account AS
        SELECT a.account_id, p.product_name, p.product_type, b.name AS branch_name, b.region,
               c.full_name AS primary_holder
        FROM account a JOIN product p ON p.product_code = a.product_code
        JOIN branch b ON b.branch_id = a.branch_id
        JOIN customer_account h ON h.account_id = a.account_id AND h.role = 'primary'
        JOIN customer c ON c.customer_id = h.customer_id;
        CREATE TABLE dim_date AS
        SELECT DISTINCT posted_on AS date_key, substr(posted_on, 1, 7) AS month FROM posting;
        CREATE TABLE fact_posting AS SELECT posting_id, posted_on AS date_key, account_id, amount FROM posting;
    ''')
    oltp = '''SELECT b.region, substr(p.posted_on, 1, 7) AS month, SUM(p.amount) AS net
              FROM posting p JOIN account a ON a.account_id = p.account_id
              JOIN branch b ON b.branch_id = a.branch_id
              GROUP BY b.region, month ORDER BY b.region, month'''
    olap = '''SELECT d.region, t.month, SUM(f.amount) AS net
              FROM fact_posting f JOIN dim_account d ON d.account_id = f.account_id
              JOIN dim_date t ON t.date_key = f.date_key
              GROUP BY d.region, t.month ORDER BY d.region, t.month'''
    a, b = con.execute(oltp).fetchall(), con.execute(olap).fetchall()
    print('  net flow by region and month (normalised and star give the same answer):')
    for r in a:
        print(f'    {r[0]:<6} {r[1]}  {r[2]:>6}')
    print(f'  identical: {a == b}')
    q = "SELECT product_type, region, primary_holder FROM dim_account ORDER BY account_id"
    print(f'  dim_account row for A1: {con.execute(q).fetchall()[0]}: attributes from 5 normalised tables, '
          'read with no joins')


if __name__ == '__main__':
    main()
