"""A stream job with checkpoints. After a crash it restarts from the last checkpoint and replays events, so
events after that checkpoint reach the sink twice. An idempotent sink makes the replay harmless."""


class AppendSink:
    def __init__(self):
        self.rows = []

    def write(self, event):
        self.rows.append(event)

    def count(self):
        return len(self.rows)


class UpsertSink:
    def __init__(self):
        self.rows = {}

    def write(self, event):
        self.rows[event['event_id']] = event           # same id, same row: replays overwrite

    def count(self):
        return len(self.rows)


def run_job(events, sink, checkpoint_every, crash_after=None):
    """Process events in order. Offsets are checkpointed every `checkpoint_every` events. If crash_after is set,
    the job dies after writing that many events and restarts from the last checkpoint."""
    checkpoint, i = 0, 0
    crashed = False
    replayed = restart_from = 0
    while i < len(events):
        sink.write(events[i])
        i += 1
        if i % checkpoint_every == 0:
            checkpoint = i
        if crash_after is not None and not crashed and i == crash_after:
            crashed = True
            replayed, restart_from = i - checkpoint, checkpoint
            i = checkpoint                             # restart: resume from the saved offset
    return restart_from, replayed
