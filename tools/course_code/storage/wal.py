"""Write-ahead logging in miniature: the log is written and forced before a commit is acknowledged; data pages
are written later. After a crash, committed changes are redone from the log. Calder Mutual is fictional."""


class Disk:
    def __init__(self):
        self.pages, self.log = {}, []


def run(updates, use_wal, flushed_before_crash, uncommitted=None):
    """updates: list of (key, value), each its own committed transaction. Pages are flushed lazily; the crash
    happens after only `flushed_before_crash` of them reached disk. `uncommitted` is a change in progress at the crash."""
    disk, buffer, acked = Disk(), {}, []
    for i, (k, v) in enumerate(updates):
        if use_wal:
            disk.log.append(('update', i, k, v))
            disk.log.append(('commit', i))                 # forced to disk before the client hears "committed"
        buffer[k] = v
        acked.append((k, v))
    if uncommitted:
        disk.log.append(('update', 'x', *uncommitted))      # logged, but the crash comes before its commit record
    for k, v in acked[:flushed_before_crash]:
        disk.pages[k] = v                                  # background writer got this far
    # ---- crash: the buffer is lost ----
    if use_wal:
        done = {rec[1] for rec in disk.log if rec[0] == 'commit'}
        for rec in disk.log:                               # redo committed changes in log order
            if rec[0] == 'update' and rec[1] in done:
                disk.pages[rec[2]] = rec[3]
    final = dict(acked)
    lost = [k for k, v in final.items() if disk.pages.get(k) != v]
    return disk.pages, lost
