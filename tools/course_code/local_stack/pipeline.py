"""A local, pure-Python stand-in for the Kafka -> Flink -> MongoDB lab, with the same semantics as the Flink SQL job:
one-minute tumbling windows on event time, a 30-second bounded-out-of-orderness watermark, totals per account, and
an upsert sink keyed by _id. It runs without Docker, so its results can be tested.

Simplifications, stated so they are not mistaken for Flink behaviour: the watermark advances after every record
(Flink emits it periodically, by default every 200 ms), the topic has one partition (with several, Flink's watermark
is the minimum across partitions), and a checkpoint is a deep copy of the job's state.
"""
import copy
import hashlib
import json
from decimal import Decimal

DELAY = 30            # seconds of bounded out-of-orderness
WINDOW = 60           # tumbling window size in seconds
CENT = Decimal('0.01')
DEDUP_KEEP = 120      # seconds an event id is remembered after the watermark passes its time

EVENTS = [  # (event_id, account, amount, event time), in the order the producer sends them
    ('e01', 'acct-1', '12.50', '10:00:05'),
    ('e02', 'acct-2', '40.00', '10:00:20'),
    ('e03', 'acct-1', '7.25', '10:00:41'),
    ('e04', 'acct-3', '99.00', '10:01:02'),
    ('e03', 'acct-1', '7.25', '10:00:41'),     # the same event sent again upstream
    ('e05', 'acct-1', '3.00', '10:00:10'),     # behind the watermark, but its window has not fired
    ('e06', 'acct-2', '15.00', '10:01:30'),
    ('e07', 'acct-1', '5.00', '10:00:58'),     # its window has already fired: dropped as late
    ('e08', 'acct-3', '1.00', '10:02:10'),
    ('e09', 'acct-2', '20.00', '10:02:45'),
    ('e10', 'acct-1', '8.00', '10:03:31'),
]


def secs(hms):
    h, m, s = map(int, hms.split(':'))
    return h * 3600 + m * 60 + s


def hhmm(seconds):
    return f'{seconds // 3600:02d}:{seconds % 3600 // 60:02d}'


def to_json(event):
    """The record value the producer writes: Flink's default JSON timestamp format ('SQL')."""
    eid, acct, amount, t = event
    return json.dumps({'event_id': eid, 'account': acct, 'amount': float(amount),
                       'event_time': f'2026-01-01 {t}'})


class Collection:
    """The part of a MongoDB collection the sink uses. replace_one(filter, doc, upsert=True) and insert_one(doc)
    mirror pymongo's methods of the same names; a repeated _id on insert raises, as MongoDB does."""

    def __init__(self):
        self.docs, self.writes = {}, 0

    def replace_one(self, flt, doc, upsert=False):
        self.writes += 1
        if flt['_id'] in self.docs or upsert:
            self.docs[flt['_id']] = dict(doc, _id=flt['_id'])

    def insert_one(self, doc):
        self.writes += 1
        if doc['_id'] in self.docs:
            raise KeyError(f'duplicate key {doc["_id"]}')
        self.docs[doc['_id']] = dict(doc)

    def find(self):
        return [self.docs[k] for k in sorted(self.docs)]


class WindowJob:
    def __init__(self, dedup=True):
        self.dedup = dedup
        self.state = {'offset': 0, 'max_ts': None, 'windows': {}, 'seen': {}, 'late': 0, 'dups': 0}

    @property
    def watermark(self):
        m = self.state['max_ts']
        return None if m is None else m - DELAY

    def process(self, record, sink):
        """Handles one record and returns the documents for windows it closes, after writing them to sink."""
        st = self.state
        v = json.loads(record)
        ts = secs(v['event_time'][11:])
        st['offset'] += 1
        if self.dedup:
            if v['event_id'] in st['seen']:
                st['dups'] += 1
                return []
            st['seen'][v['event_id']] = ts
        start = ts - ts % WINDOW
        wm = self.watermark
        if wm is not None and start + WINDOW <= wm:          # window already fired
            st['late'] += 1
            return []
        key = (v['account'], start)
        total, n = st['windows'].get(key, ('0', 0))
        st['windows'][key] = (str((Decimal(total) + Decimal(str(v['amount']))).quantize(CENT)), n + 1)
        st['max_ts'] = ts if st['max_ts'] is None else max(st['max_ts'], ts)
        return self.fire(sink)

    def fire(self, sink, end_of_input=False):
        st, wm = self.state, self.watermark
        out = []
        for (acct, start) in sorted(st['windows'], key=lambda k: (k[1], k[0])):
            if end_of_input or start + WINDOW <= wm:
                total, n = st['windows'].pop((acct, start))
                doc = {'_id': f'{acct}|2026-01-01 {hhmm(start)}', 'account': acct,
                       'window_start': f'2026-01-01 {hhmm(start)}', 'total': total, 'n': n}
                sink(doc)
                out.append(doc)
        st['seen'] = {e: t for e, t in st['seen'].items() if wm is None or t >= wm - DEDUP_KEEP}
        return out

    def checkpoint(self):
        return copy.deepcopy(self.state)

    def restore(self, snapshot):
        self.state = copy.deepcopy(snapshot)


def run(records, sink, dedup=True, checkpoint_every=None, crash_after=None):
    """Runs the job over records. If crash_after is set, the job fails after that many records, restarts from its
    last checkpoint and replays from the checkpoint's offset. Returns (job, emitted docs in order)."""
    job, emitted = WindowJob(dedup), []
    snapshot = job.checkpoint()
    crashed = False
    while job.state['offset'] < len(records):
        emitted += job.process(records[job.state['offset']], sink)
        done = job.state['offset']
        if checkpoint_every and done % checkpoint_every == 0:
            snapshot = job.checkpoint()
        if crash_after and done == crash_after and not crashed:
            crashed = True
            job.restore(snapshot)
    return job, emitted


def checksum(docs):
    return hashlib.sha256(json.dumps(docs, sort_keys=True).encode()).hexdigest()[:16]
