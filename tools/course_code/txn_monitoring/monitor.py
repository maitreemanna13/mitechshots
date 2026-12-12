"""Real-time transaction monitoring, end to end, in plain Python.

Two inputs: card transactions and a CDC stream of card controls (limit, blocked), which also carries heartbeat
records. The job deduplicates transactions, buffers both inputs until the watermark (the minimum over the two inputs
of the largest event time seen, minus DELAY) passes their time, applies them in event-time order, runs four rules,
and upserts alerts keyed by rule and transaction id. Records already behind the watermark go to a late table.
Checkpoints are deep copies of the job state; the alert and late stores are external and are not rolled back.

Times are seconds after 10:00:00.
"""
import copy
import hashlib
import json

DELAY = 60            # seconds of out-of-orderness allowed
VELOCITY_WINDOW = 60  # three or more transactions on a card within this many seconds
TRAVEL_WINDOW = 600   # a different country within this many seconds of the previous transaction

# (topic, record). Controls: (lsn, card, limit, blocked, t); heartbeats: (None, None, None, None, t).
# Transactions: (txn_id, card, amount, country, t).
ARRIVALS = [
    ('controls', (1, 'A', 500, False, 0)),
    ('controls', (2, 'B', 300, False, 0)),
    ('controls', (3, 'C', 1000, False, 0)),
    ('txns', ('T01', 'A', 120, 'GB', 10)),
    ('txns', ('T02', 'B', 80, 'GB', 30)),
    ('txns', ('T03', 'A', 650, 'GB', 60)),
    ('txns', ('T04', 'C', 40, 'GB', 90)),
    ('txns', ('T06', 'A', 25, 'GB', 115)),      # arrives before T05
    ('txns', ('T05', 'A', 30, 'GB', 100)),
    ('txns', ('T05', 'A', 30, 'GB', 100)),      # duplicate delivery
    ('txns', ('T07', 'B', 50, 'FR', 150)),
    ('controls', (4, 'B', 300, True, 200)),     # card B blocked at 10:03:20
    ('txns', ('T08', 'B', 20, 'FR', 250)),
    ('txns', ('T09', 'A', 700, 'GB', 450)),     # arrives before the limit change it depends on
    ('controls', (5, 'A', 800, False, 400)),    # card A limit raised at 10:06:40
    ('txns', ('T10', 'C', 1200, 'DE', 500)),
    ('txns', ('T11', 'C', 60, 'DE', 560)),
    ('controls', (None, None, None, None, 700)),   # heartbeat
    ('txns', ('T13', 'C', 20, 'DE', 480)),      # later than the watermark allows
    ('txns', ('T12', 'A', 90, 'GB', 610)),
    ('controls', (None, None, None, None, 900)),   # heartbeat
]


def clock(t):
    return f'10:{t // 60:02d}:{t % 60:02d}'


class Rules:
    """Rule state and evaluation, applied to records in the order given."""

    def __init__(self):
        self.controls, self.history = {}, {}

    def apply(self, topic, rec):
        if topic == 'controls':
            lsn, card, limit, blocked, _ = rec
            if lsn is not None and lsn > self.controls.get(card, {}).get('lsn', 0):
                self.controls[card] = {'lsn': lsn, 'limit': limit, 'blocked': blocked}
            return []
        txn_id, card, amount, country, t = rec
        ctl = self.controls.get(card, {})
        hist = self.history.setdefault(card, [])
        fired = []
        if ctl.get('blocked'):
            fired.append('BLOCKED')
        if amount > ctl.get('limit', float('inf')):
            fired.append('OVER_LIMIT')
        if sum(1 for _, ht, _ in hist if t - VELOCITY_WINDOW < ht <= t) + 1 >= 3:
            fired.append('VELOCITY')
        if hist and hist[-1][2] != country and t - hist[-1][1] <= TRAVEL_WINDOW:
            fired.append('TRAVEL')
        hist.append((txn_id, t, country))
        return [{'alert_id': f'{rule}:{txn_id}', 'rule': rule, 'txn_id': txn_id, 'card': card, 'at': clock(t)}
                for rule in fired]


def order_key(item):
    topic, rec = item
    return rec[4], 0 if topic == 'controls' else 1, str(rec[0])


def reference(arrivals):
    """Batch: every unique record, in event-time order, nothing late."""
    seen, items = set(), []
    for topic, rec in arrivals:
        if topic == 'txns':
            if rec[0] in seen:
                continue
            seen.add(rec[0])
        items.append((topic, rec))
    rules, out = Rules(), []
    for item in sorted(items, key=order_key):
        out += rules.apply(*item)
    return {a['alert_id']: a for a in out}


class Monitor:
    def __init__(self, buffer=True):
        self.buffer = buffer
        self.state = {'offset': 0, 'max': {'txns': None, 'controls': None}, 'pending': [], 'seen': [],
                      'rules': Rules(), 'released_to': None}

    @property
    def watermark(self):
        m = self.state['max']
        if None in m.values():
            return None
        return min(m.values()) - DELAY

    def process(self, item, alerts, late):
        """Handles one arrival. alerts and late are external stores: dicts written by key (upserts)."""
        st = self.state
        st['offset'] += 1
        topic, rec = item
        if topic == 'txns':
            if rec[0] in st['seen']:
                return []
            st['seen'].append(rec[0])
        t = rec[4]
        wm = self.watermark
        if self.buffer and wm is not None and t < wm:
            late[rec[0] if topic == 'txns' else f'lsn-{rec[0]}'] = {'topic': topic, 'record': list(rec)}
            return []
        prev = st['max'][topic]
        st['max'][topic] = t if prev is None else max(prev, t)
        if not self.buffer:
            return self._emit(st['rules'].apply(topic, rec), alerts)
        st['pending'].append(item)
        return self.release(alerts)

    def release(self, alerts, end_of_input=False):
        st, wm = self.state, self.watermark
        ready = sorted((i for i in st['pending'] if end_of_input or (wm is not None and i[1][4] <= wm)),
                       key=order_key)
        st['pending'] = [i for i in st['pending'] if i not in ready]
        out = []
        for item in ready:
            out += st['rules'].apply(*item)
        return self._emit(out, alerts)

    def _emit(self, fired, alerts):
        for a in fired:
            alerts[a['alert_id']] = dict(a, status='open')
        return fired

    def checkpoint(self):
        return copy.deepcopy(self.state)

    def restore(self, snapshot):
        self.state = copy.deepcopy(snapshot)


def run(arrivals, alerts, late, buffer=True, checkpoint_every=None, crash_after=None, log=None):
    """Runs the monitor; optionally crashes once after crash_after arrivals and restarts from the last checkpoint.
    log, if given, receives (arrival number, alert) for every alert emitted. Ends with an end-of-input flush."""
    m = Monitor(buffer)
    snapshot, crashed = m.checkpoint(), False
    while m.state['offset'] < len(arrivals):
        fired = m.process(arrivals[m.state['offset']], alerts, late)
        n = m.state['offset']
        if log is not None:
            log += [(n, a) for a in fired]
        if checkpoint_every and n % checkpoint_every == 0:
            snapshot = m.checkpoint()
        if crash_after and n == crash_after and not crashed:
            crashed = True
            m.restore(snapshot)
    pending = len(m.state['pending'])
    fired = m.release(alerts, end_of_input=True)
    if log is not None:
        log += [('end', a) for a in fired]
    return m, pending


def reconcile(alerts, late, arrivals):
    """Correction job: recompute with late records included, add missing alerts, withdraw extra ones.
    Returns (added, withdrawn)."""
    ref = reference(arrivals)
    added = sorted(k for k in ref if k not in alerts)
    withdrawn = sorted(k for k, a in alerts.items() if k not in ref and a['status'] == 'open')
    for k in added:
        alerts[k] = dict(ref[k], status='open', source='correction')
    for k in withdrawn:
        alerts[k] = dict(alerts[k], status='withdrawn')
    return added, withdrawn


def open_ids(alerts):
    return sorted(k for k, a in alerts.items() if a['status'] == 'open')


def checksum(alerts):
    return hashlib.sha256(json.dumps(alerts, sort_keys=True).encode()).hexdigest()[:16]
