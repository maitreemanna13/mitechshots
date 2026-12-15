"""Readers for four kinds of source, each behind the same small interface: read(state) -> (rows, new_state).
The API and the topic are simulated in memory, so the lab runs without a network. Calder Mutual is fictional."""
import sqlite3


class FileReader:
    def __init__(self, text, sep=','):
        self.text, self.sep = text, sep

    def read(self, state):
        lines = self.text.strip().split('\n')
        head = lines[0].split(self.sep)
        return [dict(zip(head, l.split(self.sep))) for l in lines[1:]], state


class TableReader:
    def __init__(self, con, table):
        self.con, self.table = con, table

    def read(self, state):
        cur = self.con.execute(f'SELECT * FROM {self.table}')
        cols = [c[0] for c in cur.description]
        return [dict(zip(cols, r)) for r in cur.fetchall()], state


class FakeApi:
    """Pages of 4 rows, a next-page token, and one 'too many requests' answer on the first try of page 2."""

    def __init__(self, rows):
        self.rows, self.calls, self.refused_once = rows, 0, False

    def get(self, token):
        self.calls += 1
        start = int(token or 0)
        if start == 4 and not self.refused_once:
            self.refused_once = True
            return 429, None, None
        page = self.rows[start:start + 4]
        nxt = str(start + 4) if start + 4 < len(self.rows) else None
        return 200, page, nxt


class ApiReader:
    def __init__(self, api, max_retries=3):
        self.api, self.max_retries = api, max_retries

    def read(self, state):
        rows, token, retries = [], None, 0
        while True:
            status, page, nxt = self.api.get(token)
            if status == 429:
                retries += 1
                if retries > self.max_retries:
                    raise RuntimeError('rate limited too often')
                continue                                  # a real reader waits before retrying
            rows += page
            if nxt is None:
                return rows, dict(state, retries=retries)
            token = nxt


class FakeTopic:
    def __init__(self):
        self.partitions = {0: [], 1: []}

    def send(self, partition, message):
        self.partitions[partition].append(message)


class TopicReader:
    """Reads each partition from the committed offset; the new offsets are returned as state, to be saved after loading."""

    def __init__(self, topic):
        self.topic = topic

    def read(self, state):
        offsets = dict(state.get('offsets', {p: 0 for p in self.topic.partitions}))
        rows = []
        for p, messages in self.topic.partitions.items():
            rows += messages[offsets[p]:]
            offsets[p] = len(messages)
        return rows, dict(state, offsets=offsets)


REGISTRY = {'file': FileReader, 'database': TableReader, 'api': ApiReader, 'topic': TopicReader}
