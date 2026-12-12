"""Coding exercises with tested solutions (brief section 14)."""
from practice import *

EX = [
 ('Beginner', 'Find the hot key', 'skew_report.py', 'A topic is keyed by seller. Write a function that tells you how uneven the partitions are and which key causes it.',
  'def skew_report(keys, partitions):\n    """Return (largest partition\'s load divided by the average,\n    most common key, its share of all records)."""',
  'Count records per partition and per key with <code>collections.Counter</code>. Any stable hash is good enough for the exercise.',
  'Kafka\'s default partitioner uses murmur2, so real partition numbers differ. The share of the largest key does not depend on the hash. It is the number to check in a design review: one key with 50% of the traffic can never be spread over partitions.',
  ('Scenario 2', s(TRO, 'kafka-skew'))),
 ('Intermediate', 'Apply change events in any order', 'apply_cdc.py', 'Debezium events arrive repeated and out of order. Build the current table. Old events must not overwrite new ones, and a late update must not bring back a deleted row.',
  'def apply_changes(table, changes):\n    """table: {id: {"lsn": int, "deleted": bool, "row": dict or None}}.\n    Each change has id, op, lsn and row."""',
  'Keep the log sequence number for each id, also for deleted rows.',
  'The test applies the same events in all 24 orders, each order twice, and gets the same table. This is what "idempotent and independent of order" means. In Delta, the same rule is the condition <code>WHEN MATCHED AND s.lsn &gt; t.lsn</code>.',
  ('Project 4', s(ARC, 'cdc-implementation'))),
 ('Intermediate', 'Build sessions', 'sessions.py', 'Group the clicks of each user into sessions. A session ends after 30 minutes without a click. The same click can be delivered twice.',
  'def sessions(clicks, gap=1800):\n    """clicks: (user, time in seconds) in any order. Returns sorted (user, start, end, clicks)."""',
  'Sort by user and time first. Then one pass over the list is enough.',
  'Sorting is possible because the input ends. A stream never ends, so an engine keeps the open session as state and closes it when the watermark passes the last click plus the gap. A late click can then join two sessions into one.',
  ('Flink use cases', s(PYF, 'flink-use-cases'))),
 ('Advanced', 'Windows with a watermark', 'tumbling.py', 'Count events per key in tumbling event-time windows. Emit each window once, when the watermark reaches its end. Return events that came too late.',
  'def tumbling_counts(events, size, delay):\n    """events: (event_time, key) in order of arrival. Returns (results, late).\n    The watermark is the highest event time seen minus delay."""',
  'Before you count an event, check whether its window is already closed. After you count it, move the watermark and close windows.',
  'The last windows are missing from the output, since no later event moves the watermark. This is not an error: real engines behave the same on a silent stream. Memory is bounded, because closed windows are removed.',
  ('Scenario 19', s(TRO, 'late-transactions'))),
 ('Advanced', 'Find lost offsets', 'offset_gaps.py', 'A table stores the Kafka partition and offset of each row. Given the range that should have been read, list the ranges that are missing.',
  'def offset_gaps(stored, ranges):\n    """stored: iterable of (partition, offset). ranges: {partition: (first, end)},\n    end not included.\n    Returns {partition: [(from, to), ...]}, both ends included."""',
  'Walk through the sorted offsets and remember the next one you expect. Add the end of the range as the last value.',
  'Check the start, the end and partitions without any row: these are the cases that simple solutions miss. On a topic with transactions or compaction some gaps are normal, so compare with a consumer that reads the range again.',
  ('Reconciliation in project 1', s(ARC, 'bank-monitoring'))),
 ('Advanced', 'Pack events for Firehose', 'pack_records.py', 'Firehose bills Direct PUT records in steps of 5 KB. Join small JSON events into records of at most 5 KB, one event per line, in the original order.',
  'def pack(events, limit=5 * 1024):\n    """Return a list of bytes. Each record has at most limit bytes and ends with a newline."""',
  'Measure the length of the encoded bytes and not of the text. Decide what happens with one event that is larger than the limit.',
  'In the sample, packing cuts the billed volume to a tenth. The newline at the end matters, since Firehose joins records without a separator. A complete producer also splits the records into calls of at most 500 and retries only the failed ones.',
  ('Tested Firehose producer', s(KIN, 'firehose-producers'))),
]


def coding_section():
    b = [p('Six small problems from daily streaming work. They need only Python, so you can solve them on any computer. Write your own version first, then open the solution. '
           'All solutions ran with their ten unit tests while this page was built.')]
    for n, (lvl, title, script, task, start, hint, why, (label, url)) in enumerate(EX, 1):
        src, output = run_tested('exercises', script)
        COUNTS['coding-practice'][lvl] += 1
        KINDS['coding'] += 1
        b.append(f'<h3 id="exercise-{n}" style="font-size: 20px; color: {RUST_DARK}; margin: 36px 0 8px; scroll-margin-top: 80px;">{n}. {title}</h3><div>{level(lvl)}</div>' + p(task)
                 + code(start, 'starter', 'python', 'start here')
                 + f'<details style="margin: 12px 0;"><summary style="cursor: pointer; font-weight: 700; color: {RUST};">Hint</summary>{p(hint)}</details>'
                 + f'<details style="margin: 12px 0;"><summary style="cursor: pointer; font-weight: 700; color: {RUST};">Solution and output</summary>'
                 + code(src, 'tested', 'python', script) + out(output) + p(why) + p(f'<strong>Read more:</strong> <a href="{url}">{label}</a>') + '</details>')
    return ('coding-practice', 'Practice: Coding Exercises', b)
