"""Three solution building blocks for the same history store, all on SQLite so that only the design differs."""
import sqlite3


class Overwrite:
    """One row per key. Small and simple."""
    def __init__(self):
        self.db = sqlite3.connect(':memory:')
        self.db.execute('CREATE TABLE t (key TEXT PRIMARY KEY, valid_from INT, value TEXT)')

    def put(self, event, key, at, value):
        self.db.execute('INSERT OR REPLACE INTO t VALUES (?,?,?)', (key, at, value))

    def current(self, key):
        row = self.db.execute('SELECT value FROM t WHERE key = ?', (key,)).fetchone()
        return row and row[0]

    def as_of(self, key, t):
        return self.current(key)                    # the past is gone

    def erase(self, key):
        self.db.execute('DELETE FROM t WHERE key = ?', (key,))

    def rows(self):
        return self.db.execute('SELECT count(*) FROM t').fetchone()[0]


class EventLog(Overwrite):
    """Every event is kept once. The state is worked out when reading."""
    def __init__(self):
        self.db = sqlite3.connect(':memory:')
        self.db.execute('CREATE TABLE t (event TEXT PRIMARY KEY, key TEXT, valid_from INT, value TEXT)')

    def put(self, event, key, at, value):
        self.db.execute('INSERT OR IGNORE INTO t VALUES (?,?,?,?)', (event, key, at, value))

    def current(self, key):
        return self.as_of(key, 10 ** 9)

    def as_of(self, key, t):
        row = self.db.execute('SELECT value FROM t WHERE key = ? AND valid_from <= ? ORDER BY valid_from DESC LIMIT 1', (key, t)).fetchone()
        return row and row[0]


class Intervals(Overwrite):
    """Rows with a start and an end. A late event splits the interval it falls into."""
    def __init__(self):
        self.db = sqlite3.connect(':memory:')
        self.db.execute('CREATE TABLE t (key TEXT, valid_from INT, valid_to INT, value TEXT, PRIMARY KEY (key, valid_from))')

    def put(self, event, key, at, value):
        if self.db.execute('SELECT 1 FROM t WHERE key = ? AND valid_from = ?', (key, at)).fetchone():
            return
        after = self.db.execute('SELECT min(valid_from) FROM t WHERE key = ? AND valid_from > ?', (key, at)).fetchone()[0]
        self.db.execute('UPDATE t SET valid_to = ? WHERE key = ? AND valid_from < ? AND (valid_to IS NULL OR valid_to > ?)', (at, key, at, at))
        self.db.execute('INSERT INTO t VALUES (?,?,?,?)', (key, at, after, value))

    def current(self, key):
        row = self.db.execute('SELECT value FROM t WHERE key = ? AND valid_to IS NULL', (key,)).fetchone()
        return row and row[0]

    def as_of(self, key, t):
        row = self.db.execute('SELECT value FROM t WHERE key = ? AND valid_from <= ? AND (valid_to IS NULL OR valid_to > ?)', (key, t, t)).fetchone()
        return row and row[0]


SOLUTIONS = {'overwrite table': Overwrite, 'event log': EventLog, 'interval table': Intervals}
