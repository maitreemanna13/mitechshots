"""Larkfield's first release: three sources, raw kept, silver by key, one gold metric, a gate and a run log. SQLite only."""
import json
import sqlite3

SILVER = {  # source -> (key, order column, columns, required)
    'parcels': ('parcel_id', 'updated', ['parcel_id', 'customer_email', 'promised_day', 'updated'], ['parcel_id', 'promised_day']),
    'scans': ('scan_id', 'at_day', ['scan_id', 'parcel_id', 'event', 'at_day'], ['scan_id', 'parcel_id', 'at_day']),
    'claims': ('claim_id', 'updated', ['claim_id', 'parcel_id', 'pence', 'updated'], ['claim_id', 'pence']),
}
OWNERS = {'silver_parcels': 'Sales', 'silver_scans': 'Operations', 'silver_claims': 'Finance', 'gold_on_time': 'Operations'}


class Killed(Exception):
    pass


class GateFailed(Exception):
    pass


class Platform:
    def __init__(self):
        self.con = sqlite3.connect(':memory:')
        self.con.executescript("""CREATE TABLE raw (source TEXT, batch TEXT, line INT, body TEXT, PRIMARY KEY (source, batch, line));
            CREATE TABLE quarantine (source TEXT, batch TEXT, line INT, reason TEXT, PRIMARY KEY (source, batch, line));
            CREATE TABLE gold_on_time (promised_day INT PRIMARY KEY, parcels INT, on_time INT);
            CREATE TABLE run_log (run TEXT, step TEXT, status TEXT);""")
        for s, (key, _, cols, _) in SILVER.items():
            self.con.execute(f"CREATE TABLE silver_{s} ({', '.join(c + (' PRIMARY KEY' if c == key else '') for c in cols)})")

    def all(self, sql, *args):
        return self.con.execute(sql, args).fetchall()

    def land(self, batch, files):
        for source, lines in files.items():
            self.con.executemany('INSERT OR IGNORE INTO raw VALUES (?, ?, ?, ?)',
                                 [(source, batch, i, json.dumps(b) if isinstance(b, dict) else b) for i, b in enumerate(lines)])

    def silver(self, batch):
        for source, (key, order, cols, required) in SILVER.items():
            for i, body in self.all('SELECT line, body FROM raw WHERE source = ? AND batch = ?', source, batch):
                try:
                    row = json.loads(body)
                    reason = ', '.join(f'{c} missing' for c in required if row.get(c) in (None, ''))
                except ValueError:
                    reason = 'not JSON'
                if reason:
                    self.con.execute('INSERT OR IGNORE INTO quarantine VALUES (?, ?, ?, ?)', (source, batch, i, reason))
                    continue
                sets = ', '.join(f'{c} = excluded.{c}' for c in cols if c != key)
                self.con.execute(f"INSERT INTO silver_{source} VALUES ({', '.join('?' * len(cols))}) ON CONFLICT({key}) DO UPDATE SET {sets} "
                                 f"WHERE excluded.{order} > silver_{source}.{order}", [row.get(c) for c in cols])

    def gate(self, batch, max_bad=0.5):
        bad, n = self.all("""SELECT count(q.line), count(*) FROM raw r LEFT JOIN quarantine q USING (source, batch, line)
                             WHERE batch = ?""", batch)[0]
        if n and bad / n > max_bad:
            raise GateFailed(f'{bad} of {n} lines bad')

    def gold(self, today):
        """Every parcel counts, on its latest promised day, once that day is over. Late scans correct earlier days."""
        self.con.execute('DELETE FROM gold_on_time')
        self.con.execute("""INSERT INTO gold_on_time SELECT promised_day, count(*), sum(coalesce(done <= promised_day, 0)) FROM (
            SELECT p.parcel_id, p.promised_day, min(CASE WHEN s.event = 'delivered' THEN s.at_day END) AS done
            FROM silver_parcels p LEFT JOIN silver_scans s USING (parcel_id) GROUP BY p.parcel_id)
            WHERE promised_day < ? GROUP BY promised_day""", (today,))

    def run(self, day, files, die_before=None):
        """One nightly run. Any step may be repeated. Returns True when gold was published."""
        batch = f'day{day}'
        for step, work in (('land', lambda: self.land(batch, files)), ('silver', lambda: self.silver(batch)),
                           ('gate', lambda: self.gate(batch)), ('gold', lambda: self.gold(day + 1))):
            if step == die_before:
                self.con.execute("INSERT INTO run_log VALUES (?, ?, 'killed')", (batch, step))
                raise Killed(step)
            try:
                with self.con:                                # each step commits completely or not at all
                    work()
            except GateFailed as e:
                self.con.execute('INSERT INTO run_log VALUES (?, ?, ?)', (batch, step, f'stopped: {e}'))
                return False
            self.con.execute("INSERT INTO run_log VALUES (?, ?, 'ok')", (batch, step))
        return True


def parcel(i, promised, updated=1):
    return dict(parcel_id=f'P{i}', customer_email=f'c{i}@example.com', promised_day=promised, updated=updated)


def scan(i, p, event, day):
    return dict(scan_id=f'S{i}', parcel_id=f'P{p}', event=event, at_day=day)


DAYS = {
    1: {'parcels': [parcel(1, 1), parcel(2, 1), parcel(3, 2), parcel(4, 2)], 'scans': [scan(1, 1, 'delivered', 1)]},
    2: {'scans': [scan(2, 2, 'delivered', 2), scan(3, 3, 'delivered', 2)]},                  # P4's handheld is offline
    3: {'parcels': [parcel(5, 3), parcel(6, 3), 'P7;3;'], 'scans': [scan(4, 5, 'delivered', 3)],
        'claims': [dict(claim_id='C1', parcel_id='P2', pence=2500, updated=3)]},
    4: {'parcels': [parcel(6, 5, updated=4)], 'scans': [scan(5, 4, 'delivered', 2)],         # P4 was on time after all
        'claims': [dict(claim_id='C1', parcel_id='P2', pence=1800, updated=4)]},
    5: {'scans': [scan(6, 6, 'delivered', 5), scan(5, 4, 'delivered', 2)]},                  # S5 is sent again
}
