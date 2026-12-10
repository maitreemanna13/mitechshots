"""Three fact table types from one event stream: loan applications at a synthetic lender.

    python fact_types_lab.py

Source events: application submitted, credit checked, approved or declined, funds paid out, repayments.
1. Transaction fact: one row per event.
2. Periodic snapshot: one row per loan per month-end, carrying the balance forward when nothing happens.
3. Accumulating snapshot: one row per application, updated as milestones occur, with lag measures.
   Applying the same events twice, or out of order, gives the same rows (idempotent).
4. Factless fact: which applications were eligible for a promotion, including those that did not take it.
All data is invented.
"""
import sqlite3
from datetime import date

EVENTS = [
    # (event_id, application_id, event_type, event_date, amount)
    (1, 'APP1', 'submitted', '2026-01-05', 10000), (2, 'APP1', 'credit_checked', '2026-01-06', None),
    (3, 'APP1', 'approved', '2026-01-09', 10000), (4, 'APP1', 'paid_out', '2026-01-12', 10000),
    (5, 'APP2', 'submitted', '2026-01-08', 5000), (6, 'APP2', 'credit_checked', '2026-01-08', None),
    (7, 'APP2', 'declined', '2026-01-10', None),
    (8, 'APP3', 'submitted', '2026-01-20', 8000), (9, 'APP3', 'credit_checked', '2026-01-27', None),
    (10, 'APP3', 'approved', '2026-02-03', 7500), (11, 'APP3', 'paid_out', '2026-02-10', 7500),
    (12, 'APP4', 'submitted', '2026-02-25', 3000),
    (13, 'APP1', 'repayment', '2026-02-12', -450), (14, 'APP1', 'repayment', '2026-03-12', -450),
    (15, 'APP3', 'repayment', '2026-03-10', -400),
]
MILESTONES = ['submitted', 'credit_checked', 'approved', 'declined', 'paid_out']
PROMOTION = {'name': 'Spring rate', 'from': '2026-01-15', 'to': '2026-03-01'}


def days(a, b):
    return (date.fromisoformat(b) - date.fromisoformat(a)).days if a and b else None


def build(con, events):
    con.executescript('''
        DROP TABLE IF EXISTS fact_loan_event;
        CREATE TABLE fact_loan_event (event_id INTEGER PRIMARY KEY, application_id TEXT, event_type TEXT,
                                      event_date TEXT, amount NUMERIC);
        CREATE TABLE IF NOT EXISTS fact_application_pipeline (
            application_id TEXT PRIMARY KEY, submitted_date TEXT, credit_checked_date TEXT, approved_date TEXT,
            declined_date TEXT, paid_out_date TEXT, requested_amount NUMERIC, approved_amount NUMERIC,
            days_to_decision INTEGER, days_to_payout INTEGER, status TEXT);
    ''')
    con.executemany('INSERT OR IGNORE INTO fact_loan_event VALUES (?, ?, ?, ?, ?)', events)
    # accumulating snapshot: one row per application, each milestone fills its own column once
    for _, app, kind, d, amt in events:                 # processed in the order given, deliberately
        if kind not in MILESTONES:
            continue
        con.execute('INSERT OR IGNORE INTO fact_application_pipeline (application_id) VALUES (?)', (app,))
        # MIN keeps the earliest date if an event is replayed or arrives late
        con.execute(f'UPDATE fact_application_pipeline SET {kind}_date = '
                    f'COALESCE(MIN({kind}_date, ?), ?) WHERE application_id = ?', (d, d, app))
        if kind == 'submitted':
            con.execute('UPDATE fact_application_pipeline SET requested_amount = ? WHERE application_id = ?', (amt, app))
        if kind == 'approved':
            con.execute('UPDATE fact_application_pipeline SET approved_amount = ? WHERE application_id = ?', (amt, app))
    for row in con.execute('SELECT application_id, submitted_date, approved_date, declined_date, paid_out_date '
                           'FROM fact_application_pipeline').fetchall():
        app, sub, appr, dec, paid = row
        status = 'paid out' if paid else 'approved' if appr else 'declined' if dec else 'in progress'
        con.execute('UPDATE fact_application_pipeline SET days_to_decision = ?, days_to_payout = ?, status = ? '
                    'WHERE application_id = ?', (days(sub, appr or dec), days(sub, paid), status, app))


def periodic_snapshot(con, month_ends):
    """One row per paid-out loan per month-end: balance carried forward even in months with no events."""
    con.execute('DROP TABLE IF EXISTS fact_loan_month_end')
    con.execute('CREATE TABLE fact_loan_month_end (month_end TEXT, application_id TEXT, balance NUMERIC, '
                'repayments_in_month INTEGER, PRIMARY KEY (month_end, application_id))')
    for me in month_ends:
        con.execute('''INSERT INTO fact_loan_month_end
                       SELECT ?, application_id,
                              SUM(CASE WHEN event_type IN ('paid_out', 'repayment') THEN amount ELSE 0 END),
                              SUM(CASE WHEN event_type = 'repayment' AND substr(event_date, 1, 7) = substr(?, 1, 7)
                                       THEN 1 ELSE 0 END)
                       FROM fact_loan_event
                       WHERE event_date <= ?
                       GROUP BY application_id
                       HAVING SUM(event_type = 'paid_out') > 0''', (me, me, me))


def main():
    con = sqlite3.connect(':memory:')
    build(con, EVENTS)

    print('1. Transaction fact: one row per event')
    print(f'   {con.execute("SELECT COUNT(*) FROM fact_loan_event").fetchone()[0]} rows; events by type: ' +
          ', '.join(f'{t} {n}' for t, n in con.execute(
              'SELECT event_type, COUNT(*) FROM fact_loan_event GROUP BY 1 ORDER BY 1')))
    print()

    print('2. Periodic snapshot: one row per loan per month-end')
    periodic_snapshot(con, ['2026-01-31', '2026-02-28', '2026-03-31'])
    for r in con.execute('SELECT * FROM fact_loan_month_end ORDER BY 2, 1'):
        print(f'   {r[1]} {r[0]}: balance {r[2]:>6}, repayments in month {r[3]}')
    print()

    print('3. Accumulating snapshot: one row per application')
    cols = ['application_id', 'submitted_date', 'approved_date', 'declined_date', 'paid_out_date',
            'days_to_decision', 'days_to_payout', 'status']
    for r in con.execute(f'SELECT {", ".join(cols)} FROM fact_application_pipeline ORDER BY 1'):
        print('   ' + ' | '.join('-' if v is None else str(v) for v in r))
    avg = con.execute('SELECT ROUND(AVG(days_to_decision), 2) FROM fact_application_pipeline').fetchone()[0]
    print(f'   average days to decision (decided applications only): {avg}')
    before = con.execute('SELECT * FROM fact_application_pipeline ORDER BY 1').fetchall()
    build(con, list(reversed(EVENTS)) + EVENTS)                # replay everything, reversed then forward
    after = con.execute('SELECT * FROM fact_application_pipeline ORDER BY 1').fetchall()
    print(f'   replaying all events twice, in reverse order first: rows identical = {before == after}\n')

    print('4. Factless fact: promotion eligibility (coverage)')
    con.execute('CREATE TABLE fact_promo_eligibility (application_id TEXT, promotion TEXT)')
    con.execute("INSERT INTO fact_promo_eligibility SELECT application_id, ? FROM fact_application_pipeline "
                "WHERE submitted_date BETWEEN ? AND ?", (PROMOTION['name'], PROMOTION['from'], PROMOTION['to']))
    rows = con.execute('''SELECT e.application_id, COALESCE(p.status, '-')
                          FROM fact_promo_eligibility e JOIN fact_application_pipeline p USING (application_id)
                          ORDER BY 1''').fetchall()
    print(f"   eligible for '{PROMOTION['name']}': " + ', '.join(f'{a} ({s})' for a, s in rows))
    took = con.execute("""SELECT COUNT(*) FROM fact_promo_eligibility e JOIN fact_application_pipeline p
                          USING (application_id) WHERE p.status = 'paid out'""").fetchone()[0]
    print(f'   eligible and paid out: {took} of {len(rows)}; the eligible rows without a loan can be counted '
          'only because the factless fact records coverage')


if __name__ == '__main__':
    main()
