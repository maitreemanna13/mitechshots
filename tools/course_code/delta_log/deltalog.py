"""A small model of the Delta Lake transaction log and its optimistic concurrency control.

Follows the Delta protocol's shape: commit N is the file _delta_log/<N padded to 20 digits>.json holding actions
(add, remove, metaData, commitInfo); a commit succeeds only if that file did not exist (put-if-absent); readers
rebuild the table by replaying actions from the latest checkpoint. Conflict checks mirror the exceptions Delta
documents: ConcurrentAppendException, ConcurrentDeleteReadException, ConcurrentDeleteDeleteException and
MetadataChangedException, checked in that order after metadata, and the two isolation levels: under
WriteSerializable (the default on Databricks) files added by a winning blind append do not conflict; under
Serializable (the only table isolation level open-source Delta Lake 3.2 accepts) they do. Files added with
dataChange=false (OPTIMIZE) never count as appends, and a transaction that changes no data (OPTIMIZE) skips the
append check altogether, as Delta does by running it under snapshot isolation. This is a teaching model: no
Parquet, no statistics, partition values only.
"""
import json

CHECKPOINT_INTERVAL = 10      # Delta's default delta.checkpointInterval


class ConflictError(Exception):
    pass


class ConcurrentAppendException(ConflictError):
    pass


class ConcurrentDeleteReadException(ConflictError):
    pass


class ConcurrentDeleteDeleteException(ConflictError):
    pass


class MetadataChangedException(ConflictError):
    pass


def name(version):
    return f'_delta_log/{version:020d}.json'


class Store:
    """Object storage with the one guarantee Delta needs: put-if-absent."""

    def __init__(self):
        self.files = {}

    def put_if_absent(self, path, text):
        if path in self.files:
            return False
        self.files[path] = text
        return True

    def put(self, path, text):
        self.files[path] = text

    def latest_version(self):
        vs = [int(p[11:31]) for p in self.files if p.startswith('_delta_log/0') and p.endswith('.json')]
        return max(vs) if vs else -1


class Table:
    def __init__(self, store):
        self.store = store

    def create(self, partition_by):
        meta = {'metaData': {'partitionColumns': [partition_by], 'schema': 'id int, date string'}}
        info = {'commitInfo': {'operation': 'CREATE', 'isBlindAppend': False}}
        assert self.store.put_if_absent(name(0), json.dumps([meta, info]))

    def actions(self, version):
        return json.loads(self.store.files[name(version)])

    def snapshot(self, version=None):
        """Replays the log up to version (default latest) from the latest checkpoint at or below it.
        Returns (live files {path: partition}, metadata, number of JSON commits read)."""
        version = self.store.latest_version() if version is None else version
        cps = [int(p[11:31]) for p in self.store.files if p.endswith('.checkpoint')]
        start, files, meta = 0, {}, None
        usable = [c for c in cps if c <= version]
        if usable:
            start = max(usable)
            state = json.loads(self.store.files[f'_delta_log/{start:020d}.checkpoint'])
            files, meta, start = state['files'], state['metaData'], start + 1
        read = 0
        for v in range(start, version + 1):
            read += 1
            for a in self.actions(v):
                if 'add' in a:
                    files[a['add']['path']] = a['add']['partition']
                elif 'remove' in a:
                    files.pop(a['remove']['path'], None)
                elif 'metaData' in a:
                    meta = a['metaData']
        return files, meta, read

    def begin(self, isolation='WriteSerializable'):
        return Txn(self, isolation)


class Txn:
    """An optimistic transaction: reads a snapshot, records what it read, and commits if no conflicting commit won
    in between."""

    def __init__(self, table, isolation='WriteSerializable'):
        self.table, self.isolation = table, isolation
        self.read_version = table.store.latest_version()
        self.files, self.meta, _ = table.snapshot(self.read_version)
        self.read_partitions = set()      # partitions whose contents this transaction depended on
        self.read_files = set()
        self.adds, self.removes, self.new_meta = [], [], None
        self.operation = 'WRITE'

    def scan(self, partition):
        self.read_partitions.add(partition)
        found = sorted(p for p, part in self.files.items() if part == partition)
        self.read_files.update(found)
        return found

    def add(self, path, partition, data_change=True):
        self.adds.append({'path': path, 'partition': partition, 'dataChange': data_change})

    def remove(self, path):
        self.removes.append(path)

    def set_metadata(self, meta):
        self.new_meta = meta

    @property
    def blind_append(self):
        return not self.read_partitions and not self.removes and not self.new_meta

    def _check(self, winner):
        info = winner[-1]['commitInfo']
        if any('metaData' in a for a in winner):
            raise MetadataChangedException('the table metadata changed')
        skip_adds = self.isolation == 'WriteSerializable' and info['isBlindAppend']
        if self.adds and not any(a['dataChange'] for a in self.adds) and not self.new_meta:
            skip_adds = True          # no data change (OPTIMIZE): snapshot isolation, concurrent appends are fine
        for a in winner:
            if 'add' in a and a['add']['dataChange'] and not skip_adds \
                    and a['add']['partition'] in self.read_partitions:
                raise ConcurrentAppendException(f'files were added to partition {a["add"]["partition"]}')
        removed = [a['remove']['path'] for a in winner if 'remove' in a]
        for path in removed:
            if path in self.read_files:
                raise ConcurrentDeleteReadException(f'{path}, which this transaction read, was removed')
        for path in removed:
            if path in self.removes:
                raise ConcurrentDeleteDeleteException(f'{path} was removed by another commit')

    def commit(self):
        """Returns (version committed, number of retries). Raises a ConflictError if a winning commit conflicts."""
        actions = [{'add': a} for a in self.adds] + [{'remove': {'path': p}} for p in self.removes]
        if self.new_meta:
            actions.append({'metaData': self.new_meta})
        actions.append({'commitInfo': {'operation': self.operation, 'readVersion': self.read_version,
                                       'isBlindAppend': self.blind_append, 'isolationLevel': self.isolation}})
        store, attempt, retries = self.table.store, self.read_version + 1, 0
        while not store.put_if_absent(name(attempt), json.dumps(actions)):
            self._check(self.table.actions(attempt))      # someone else won this version: do we conflict?
            attempt, retries = attempt + 1, retries + 1
        if attempt % CHECKPOINT_INTERVAL == 0:
            files, meta, _ = self.table.snapshot(attempt)
            store.put(f'_delta_log/{attempt:020d}.checkpoint', json.dumps({'files': files, 'metaData': meta}))
            store.put('_delta_log/_last_checkpoint', json.dumps({'version': attempt}))
        return attempt, retries
