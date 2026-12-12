"""Flink concepts lab: key groups and rescaling, and a keyed process function with event-time timers.

    python flink_lab.py

Pure Python; PyFlink is not needed. The PyFlink versions of this logic are shown in the chapter as untested code.
"""
from keygroups import default_max_parallelism, key_group, key_group_ranges, subtask_for
from process import MIN, run


def key_groups():
    print('== 1. Key groups ==')
    print('default max parallelism for parallelism 4, 100, 200:',
          [default_max_parallelism(p) for p in (4, 100, 200)])
    keys = [f'card-{i}' for i in range(10_000)]
    mp = 128
    print(f'key groups (max parallelism {mp}) owned by each of 4 subtasks: {key_group_ranges(mp, 4)}')
    per = [0] * 4
    for k in keys:
        per[subtask_for(k, mp, 4)] += 1
    print(f'10,000 keys over 4 subtasks: {per}')
    print(f'card-42 -> key group {key_group("card-42", mp)} -> subtask {subtask_for("card-42", mp, 4)}')

    print('\n== 2. Rescaling from 4 to 6 subtasks ==')
    moved_groups = sum(1 for g in range(mp) if g * 4 // mp != g * 6 // mp)
    moved_keys = sum(1 for k in keys if subtask_for(k, mp, 4) != subtask_for(k, mp, 6))
    naive = sum(1 for k in keys if hash_mod(k, 4) != hash_mod(k, 6))
    print(f'key groups that change subtask: {moved_groups} of {mp} (each moves as one unit of state)')
    print(f'keys that change subtask: {moved_keys:,} of 10,000')
    print(f'with plain hash % parallelism, keys that move: {naive:,} - not fewer, but each new subtask would have '
          f'to scan every old subtask\'s state to find its keys')
    print('subtask 0 after rescaling reads key groups', key_group_ranges(mp, 6)[0],
          '- a contiguous slice of what subtask 0 had before', key_group_ranges(mp, 4)[0])


def hash_mod(k, n):
    from keygroups import java_string_hash
    return (java_string_hash(k) & 0x7FFFFFFF) % n


def timers():
    events = [('card-1', 'auth', 0 * MIN), ('card-2', 'auth', 1 * MIN), ('card-1', 'confirm', 2 * MIN),
              ('card-3', 'auth', 3 * MIN), ('card-2', 'other', 7 * MIN), ('card-3', 'confirm', 9 * MIN),
              ('card-4', 'auth', 10 * MIN), ('card-3', 'other', 12 * MIN), ('card-4', 'confirm', 14 * MIN + 30_000),
              ('card-5', 'auth', 20 * MIN)]
    for part, delay in (('a', 0), ('b', 2 * MIN)):
        print(f'\n== 3{part}. Timers, watermark delay {delay // MIN} min ==')
        for line in run(events, delay):
            print('  ' + line)
    print('\n== 4. A confirmation that arrives out of order ==')
    late = [('card-7', 'auth', 0), ('card-8', 'other', 6 * MIN), ('card-7', 'confirm', 4 * MIN)]
    for delay in (0, 2 * MIN):
        alerts = [l for l in run(late, delay) if l.startswith('ALERT')]
        print(f'  delay {delay // MIN} min: {len(alerts)} alert(s) ' + (alerts[0] if alerts else ''))


if __name__ == '__main__':
    key_groups()
    timers()
