"""A tiny multi-version store with four isolation levels. Each write adds a version; each read picks a version
by the transaction's rules. The serializable check is a simplified, conservative form of what databases do:
abort if anything this transaction read or wrote was changed by a transaction that committed after it began."""

LEVELS = ['read uncommitted', 'read committed', 'snapshot', 'serializable']


class Abort(Exception):
    pass


class Store:
    def __init__(self, data):
        self.ts = 1
        self.versions = {k: [(v, 0, 0)] for k, v in data.items()}     # key -> [(value, txid, commit_ts or None)]
        self.next_tx = 1

    def begin(self, level):
        tx = {'id': self.next_tx, 'level': level, 'start': self.ts, 'writes': {}, 'reads': set(), 'state': 'active'}
        self.next_tx += 1
        return tx

    def read(self, tx, key):
        tx['reads'].add(key)
        if key in tx['writes']:
            return tx['writes'][key]
        versions = self.versions[key]
        if tx['level'] == 'read uncommitted':
            ok = versions                                               # even other transactions' uncommitted writes
        elif tx['level'] == 'read committed':
            ok = [v for v in versions if v[2] is not None]              # latest committed now
        else:
            ok = [v for v in versions if v[2] is not None and v[2] <= tx['start']]   # snapshot at start
        return ok[-1][0]

    def write(self, tx, key, value):
        tx['writes'][key] = value
        self.versions[key].append((value, tx['id'], None))

    def _changed_since_start(self, tx, key):
        return any(txid != tx['id'] and c is not None and c > tx['start'] for _, txid, c in self.versions[key])

    def commit(self, tx):
        lvl = tx['level']
        if lvl in ('snapshot', 'serializable'):
            for k in tx['writes']:
                if self._changed_since_start(tx, k):
                    self.abort(tx)
                    raise Abort(f'write conflict on {k}')
        if lvl == 'serializable':
            for k in tx['reads']:
                if self._changed_since_start(tx, k):
                    self.abort(tx)
                    raise Abort(f'{k} changed after it was read')
        self.ts += 1
        for k in tx['writes']:
            self.versions[k] = [(v, t, self.ts if t == tx['id'] else c) for v, t, c in self.versions[k]]
        tx['state'] = 'committed'

    def abort(self, tx):
        for k in tx['writes']:
            self.versions[k] = [v for v in self.versions[k] if v[1] != tx['id']]
        tx['state'] = 'aborted'

    def value(self, key):
        return [v for v in self.versions[key] if v[2] is not None][-1][0]
