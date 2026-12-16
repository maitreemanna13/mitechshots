"""A shared pool of cores running a streaming job and a batch backfill, one second per tick.

Streaming: every 10 s a micro-batch of 8 tasks, 5 core-seconds each. Its objective: finish within 15 s of arrival.
Batch: at 60 s a backfill submits 400 tasks of 6 to 14 core-seconds each (3,999 in all), or with task_scale=10
about the same work as 40 tasks of 60 to 140 core-seconds (3,990 in all; large files or skewed partitions).
All numbers are assumptions chosen to show the effect; the policies are what matter.
"""
from dataclasses import dataclass

CORES = 16
STREAM_EVERY, STREAM_TASKS, STREAM_TASK_S, STREAM_SLO_S, STREAM_UNTIL = 10, 8, 5, 15, 600
BATCH_AT, BATCH_TASKS = 60, 400


def batch_task_s(i: int) -> int:
    return 6 + (i * 7) % 9          # 6 to 14 seconds, deterministic


@dataclass
class Task:
    kind: str        # 'stream' or 'batch'
    job: int         # micro-batch number, or 0 for the backfill
    arrived: int
    size: int
    left: int = 0

    def __post_init__(self):
        self.left = self.size


def arrivals(t: int, task_scale: int = 1) -> list:
    out = []
    if t % STREAM_EVERY == 0 and t < STREAM_UNTIL:
        out += [Task('stream', t // STREAM_EVERY, t, STREAM_TASK_S) for _ in range(STREAM_TASKS)]
    if t == BATCH_AT:
        out += [Task('batch', 0, t, batch_task_s(i) * task_scale) for i in range(BATCH_TASKS // task_scale)]
    return out


def simulate(policy: str, batch_cap: int = 10, stream_pool: int = 8, task_scale: int = 1) -> dict:
    """policy: fifo, priority, preempt, cap or pools."""
    queue, running, t = [], [], 0
    stream_done, stream_left = {}, {}
    batch_end, wasted, idle_while_waiting = None, 0, 0
    while True:
        for task in arrivals(t, task_scale):
            queue.append(task)
            if task.kind == 'stream':
                stream_left[task.job] = stream_left.get(task.job, 0) + 1
        if policy in ('priority', 'preempt', 'cap', 'pools'):
            queue.sort(key=lambda x: x.kind != 'stream')          # stable: streaming first
        if policy == 'preempt':                                   # kill batch tasks to make room; their work is lost
            need = sum(1 for x in queue if x.kind == 'stream') - (CORES - len(running))
            for victim in [r for r in running if r.kind == 'batch'][:max(need, 0)]:
                running.remove(victim)
                wasted += victim.size - victim.left
                victim.left = victim.size
                queue.append(victim)
        for task in list(queue):
            if len(running) == CORES:
                break
            n_stream = sum(1 for r in running if r.kind == 'stream')
            n_batch = len(running) - n_stream
            if policy == 'cap' and task.kind == 'batch' and n_batch >= batch_cap:
                continue
            if policy == 'pools' and (n_stream if task.kind == 'stream' else n_batch) >= (
                    stream_pool if task.kind == 'stream' else CORES - stream_pool):
                continue
            queue.remove(task)
            running.append(task)
        if queue and len(running) < CORES:
            idle_while_waiting += CORES - len(running)
        t += 1
        for task in list(running):
            task.left -= 1
            if task.left == 0:
                running.remove(task)
                if task.kind == 'stream':
                    stream_left[task.job] -= 1
                    if stream_left[task.job] == 0:
                        stream_done[task.job] = t - task.arrived
                else:
                    batch_end = t
        if t >= STREAM_UNTIL and not queue and not running:
            break
    lat = sorted(stream_done.values())
    return {'stream p50 s': lat[len(lat) // 2], 'stream max s': lat[-1],
            'micro-batches over SLO': sum(1 for x in lat if x > STREAM_SLO_S),
            'backfill finished at s': batch_end, 'wasted core-s': wasted,
            'idle core-s while work waited': idle_while_waiting}
