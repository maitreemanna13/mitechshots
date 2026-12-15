"""Four reader plug-ins. Two keep the contract, two break it in ways a quick manual test would not show.
Calder Mutual is fictional."""
SOURCES = {'claims': [{'id': 1, 'amount': 120}, {'id': 2, 'amount': 75}, {'id': 3, 'amount': 410}]}


class FileReader:
    def __init__(self, source):
        self.source = source

    def read(self, state):
        if self.source not in SOURCES:
            raise LookupError(f'no source {self.source!r}')
        start = state or 0
        rows = SOURCES[self.source][start:]
        return [dict(r) for r in rows], start + len(rows)


class TableReader(FileReader):
    def read(self, state):
        if self.source not in SOURCES:
            raise LookupError(f'no table {self.source!r}')
        last = state or 0
        rows = [dict(r) for r in SOURCES[self.source] if r['id'] > last]
        return rows, max([r['id'] for r in rows], default=last)


class TupleApiReader(FileReader):
    def read(self, state):
        rows, new = super().read(state)
        return [tuple(r.values()) for r in rows], new             # breaks: rows must be dicts


class ForgetfulReader(FileReader):
    def read(self, state):
        if self.source not in SOURCES:
            raise KeyError(self.source)                             # breaks: wrong error type
        return [dict(r) for r in SOURCES[self.source]], None        # breaks: ignores state


PLUGINS = {'file': FileReader, 'table': TableReader, 'api_tuple': TupleApiReader, 'forgetful': ForgetfulReader}
