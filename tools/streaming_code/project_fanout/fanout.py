"""Project 5: one topic, four destinations, each with its own consumer position, retries and dead-letter queue.

A small in-memory model (no Kafka, no Spark) that makes the failure behaviour visible and testable. The
production version is four independent streaming queries; see fanout_job.py.

Run:  python fanout.py
"""


class Retryable(Exception):
    """Timeout, throttling or a node down: the same request may succeed later."""


class Rejected(Exception):
    """The destination will never accept this document, for example a mapping conflict."""


class Log:
    """One topic partition: an append-only list where the index is the offset."""

    def __init__(self):
        self.records = []

    def append(self, record):
        self.records.append(record)

    def read(self, offset, limit):
        return list(enumerate(self.records[offset:offset + limit], start=offset))


class TableSink:
    """Delta-style append table. A batch is identified by its first offset, so a repeated batch is skipped."""

    def __init__(self):
        self.rows, self.committed = [], set()

    def write(self, batch):
        version = batch[0][0]
        if version not in self.committed:
            self.rows += [r for _, r in batch]
            self.committed.add(version)

    def ids(self):
        return {r['id'] for r in self.rows}


class DocumentSink:
    """MongoDB- or OpenSearch-style store: upsert by id, and only if the version is newer."""

    def __init__(self):
        self.docs, self.down, self.rejects = {}, False, set()

    def write(self, batch):
        if self.down:
            raise Retryable('connection refused')
        for _, r in batch:
            if r['id'] in self.rejects:
                raise Rejected(f"mapping conflict on {r['id']}")
            if r['version'] >= self.docs.get(r['id'], {'version': -1})['version']:
                self.docs[r['id']] = r

    def ids(self):
        return set(self.docs)


class TopicSink:
    """Kafka output topic with at-least-once writes: a replayed batch appears twice; readers deduplicate by id."""

    def __init__(self):
        self.records = []

    def write(self, batch):
        self.records += [r for _, r in batch]

    def ids(self):
        return {r['id'] for r in self.records}


class Worker:
    """One destination's consumer. Nothing here is shared with the other destinations."""

    def __init__(self, name, log, sink, batch_size=2, max_attempts=3):
        self.name, self.log, self.sink = name, log, sink
        self.batch_size, self.max_attempts = batch_size, max_attempts
        self.offset, self.dlq, self.retries = 0, [], 0
        self.crash_before_commit = False

    @property
    def lag(self):
        return len(self.log.records) - self.offset

    def step(self):
        """Read a batch, write it, then move the offset. Returns False if the batch must be tried again later."""
        batch = self.log.read(self.offset, self.batch_size)
        if not batch:
            return True
        try:
            self._write(batch)
        except Retryable:
            return False                                     # the offset stays put: lag grows here and nowhere else
        if self.crash_before_commit:
            self.crash_before_commit = False
            return False                                     # the write happened but the position was lost
        self.offset = batch[-1][0] + 1
        return True

    def _write(self, batch):
        for attempt in range(1, self.max_attempts + 1):      # production adds exponential backoff with jitter
            try:
                return self.sink.write(batch)
            except Retryable:
                self.retries += 1
                if attempt == self.max_attempts:
                    raise
            except Rejected:
                if len(batch) == 1:
                    offset, record = batch[0]
                    self.dlq.append({'sink': self.name, 'offset': offset, 'record': record})
                    return None
                for one in batch:                            # find the bad record; let its neighbours through
                    self._write([one])
                return None


def consistent_up_to(workers):
    """Every destination has everything below this offset. Cross-destination reports must stop here."""
    return min(w.offset for w in workers)


def build():
    log = Log()
    return log, {n: Worker(n, log, s) for n, s in
                 [('delta', TableSink()), ('mongodb', DocumentSink()), ('opensearch', DocumentSink()), ('topic', TopicSink())]}


def run(workers, rounds=10):
    for _ in range(rounds):
        for w in workers.values():
            w.step()


def status(title, workers):
    print(title)
    print(f'  {"sink":<11}{"offset":>7}{"lag":>5}{"retries":>9}{"ids":>5}{"DLQ":>5}')
    for w in workers.values():
        print(f'  {w.name:<11}{w.offset:>7}{w.lag:>5}{w.retries:>9}{len(w.sink.ids()):>5}{len(w.dlq):>5}')
    print(f'  consistent up to offset {consistent_up_to(workers.values())}')


def main():
    log, w = build()
    event = lambda i, version=1: {'id': f'T{i}', 'version': version, 'amount': 100 * i}
    for i in range(1, 5):
        log.append(event(i))
    run(w)
    status('1. Normal running', w)

    w['opensearch'].sink.down = True
    for i in range(5, 9):
        log.append(event(i))
    run(w, rounds=2)
    status('\n2. OpenSearch is down: only its lag and retries grow', w)

    w['opensearch'].sink.down = False
    w['opensearch'].sink.rejects = {'T6'}
    run(w)
    status('\n3. OpenSearch is back, and refuses T6 for good: T6 is in its DLQ, T5 is not', w)

    for i in (9, 10):
        log.append(event(i))
    for name in w:
        w[name].crash_before_commit = True
    run(w)
    status('\n4. Every worker crashed after writing T9 and T10, before saving its position', w)
    print(f"  rows: delta {len(w['delta'].sink.rows)}, topic records {len(w['topic'].sink.records)} (T9 and T10 twice)")

    w['mongodb'].offset = 0
    run(w)
    before = len(w['mongodb'].sink.ids())
    print(f'\n5. MongoDB replayed from offset 0: still {before} documents')
    w['opensearch'].sink.rejects = set()                     # the mapping was fixed
    for dead in w['opensearch'].dlq:
        w['opensearch'].sink.write([(dead['offset'], dead['record'])])
    w['opensearch'].dlq.clear()
    expected = {r['id'] for r in log.records}
    print('6. After the OpenSearch DLQ was replayed, ids missing per sink:',
          {n: len(expected - x.sink.ids()) for n, x in w.items()})


if __name__ == '__main__':
    main()
