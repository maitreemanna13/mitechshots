"""A log-structured merge tree in miniature: writes go to a memory table; full tables are flushed as sorted,
immutable runs; reads check newest first; compaction merges runs."""


class LSM:
    def __init__(self, memtable_limit):
        self.limit, self.mem, self.runs, self.written = memtable_limit, {}, [], 0

    def put(self, key, value):
        self.mem[key] = value
        if len(self.mem) >= self.limit:
            self.flush()

    def flush(self):
        if self.mem:
            self.runs.insert(0, dict(sorted(self.mem.items())))     # newest run first
            self.written += len(self.mem)
            self.mem = {}

    def get(self, key):
        if key in self.mem:
            return self.mem[key], 0
        for probes, run in enumerate(self.runs, 1):
            if key in run:
                return run[key], probes
        return None, len(self.runs)

    def compact(self):
        merged = {}
        for run in reversed(self.runs):                              # oldest first, newer values overwrite
            merged.update(run)
        self.runs = [dict(sorted(merged.items()))]
        self.written += len(merged)

    def stored(self):
        return sum(len(r) for r in self.runs)
