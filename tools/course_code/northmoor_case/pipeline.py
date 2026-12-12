"""The new liquidity pipeline: keep events, check them against the source, publish or hold."""
import sqlite3

from sources import PL_START, RATE, control, delivered, uk_accounts


def build():
    con = sqlite3.connect(':memory:')
    con.execute('CREATE TABLE pl_event (number INT PRIMARY KEY, day INT, account TEXT, balance INT, closing INT, loaded_on INT)')
    con.execute('CREATE TABLE report (day INT PRIMARY KEY, pence INT, published_on INT)')
    con.execute('CREATE TABLE problem (day INT PRIMARY KEY, text TEXT)')
    return con


def pl_state(con, day):
    """Polish accounts at the end of a day, worked out from the events."""
    state = dict(PL_START)
    for acc, bal, closing in con.execute('SELECT account, balance, closing FROM pl_event WHERE day <= ? ORDER BY number', (day,)):
        state[acc] = (bal, bool(closing))
    return state


def check(con, day):
    """None when complete, otherwise what is wrong."""
    last, total = control(day)
    have = con.execute('SELECT count(*) FROM pl_event WHERE number <= ?', (last,)).fetchone()[0]
    if have < last:
        missing = [n for n in range(1, last + 1) if not con.execute('SELECT 1 FROM pl_event WHERE number = ?', (n,)).fetchone()]
        return f'event {missing} missing'
    ours = sum(b for b, _ in pl_state(con, day).values())
    return None if ours == total else f'total differs by {ours - total}'


def figure(con, day):
    """An account counts until its balance is zero."""
    return (sum(b for b, _ in uk_accounts(day).values())
            + sum(b * RATE[day] // 1000 for b, _ in pl_state(con, day).values()))


def closing_part(con, day):
    """The agreed difference to the old workbook: accounts with a closing request and money left."""
    return (sum(b for b, c in uk_accounts(day).values() if c) + sum(b * RATE[day] // 1000 for b, c in pl_state(con, day).values() if c))


def run(con, day):
    """One night. It may be repeated. Days that were held are published as soon as they are complete."""
    con.executemany('INSERT OR IGNORE INTO pl_event VALUES (?,?,?,?,?,?)', [(*e, day) for e in delivered(day)])
    held = [d for d in range(1, day + 1) if not con.execute('SELECT 1 FROM report WHERE day = ?', (d,)).fetchone()]
    for d in held:
        wrong = check(con, d)
        if wrong:
            con.execute('INSERT OR IGNORE INTO problem VALUES (?,?)', (d, wrong))
        else:
            con.execute('INSERT INTO report VALUES (?,?,?)', (d, figure(con, d), day))
    con.commit()
