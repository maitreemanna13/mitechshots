"""In-browser Python exercises (Practice). Run on Pyodide (CPython compiled to WebAssembly) in the browser.

The learner writes the function named in `fn`. Each test calls it with `args`; the expected value comes from running
`solution` at build time through the same harness (py_harness.py). Every query in `traps` (common wrong answers) must
fail at least one test, or the build stops. Standard library only, so nothing extra is downloaded.
"""

EXERCISES = [
    dict(slug='word-count', title='Count words', level='Beginner', topic='Strings & dicts', group='Python',
         fn='word_count',
         prompt=('Write <code>word_count(text)</code> that returns a dict of how often each word appears. Split on whitespace, '
                 'strip the punctuation <code>. , ! ? ; :</code> from both ends of each word, ignore case, and skip anything '
                 'that is empty after stripping.'),
         starter='def word_count(text):\n    """Return {word: count}, case-insensitive, punctuation stripped."""\n    ',
         solution='''def word_count(text):
    counts = {}
    for raw in text.split():
        word = raw.strip('.,!?;:').lower()
        if word:
            counts[word] = counts.get(word, 0) + 1
    return counts
''',
         tests=[['The cat. the CAT!'], ['Data, data; DATA?'], ['a  b\n a'], [''], ['... !!! ok']],
         traps=['from collections import Counter\ndef word_count(text):\n    return dict(Counter(text.lower().split()))\n',
                "def word_count(text):\n    c = {}\n    for w in text.lower().split(' '):\n        w = w.strip('.,!?;:')\n        c[w] = c.get(w, 0) + 1\n    return c\n"],
         hints=['<code>str.split()</code> with no argument splits on any run of whitespace, including newlines.',
                '<code>word.strip(".,!?;:")</code> removes those characters from both ends only.'],
         explain=('<code>split()</code> without arguments handles repeated spaces and newlines; <code>split(" ")</code> produces empty '
                  'strings. <code>collections.Counter</code> is the idiomatic counter, but only after cleaning the words.')),
    dict(slug='balanced-brackets', title='Balanced brackets', level='Beginner', topic='Stacks', group='Python',
         fn='is_balanced',
         prompt=('Write <code>is_balanced(s)</code> that returns <code>True</code> if every <code>( [ {</code> in the string is closed '
                 'by the matching bracket in the right order, and <code>False</code> otherwise. Ignore all other characters.'),
         starter='def is_balanced(s):\n    """True if (), [] and {} are properly nested."""\n    ',
         solution='''def is_balanced(s):
    pairs = {')': '(', ']': '[', '}': '{'}
    stack = []
    for ch in s:
        if ch in '([{':
            stack.append(ch)
        elif ch in pairs:
            if not stack or stack.pop() != pairs[ch]:
                return False
    return not stack
''',
         tests=[['(a[b]{c})'], ['([)]'], ['(('], [''], ['}{'], ['f(x[0]) + {k: v}']],
         traps=["def is_balanced(s):\n    return all(s.count(a) == s.count(b) for a, b in ['()', '[]', '{}'])\n",
                "def is_balanced(s):\n    depth = 0\n    for ch in s:\n        if ch in '([{': depth += 1\n        elif ch in ')]}': depth -= 1\n        if depth < 0: return False\n    return depth == 0\n"],
         hints=['Counting brackets is not enough: <code>([)]</code> has matching counts but bad nesting.',
                'Push opening brackets on a stack; on a closing bracket, the top of the stack must be its partner.'],
         explain='A stack remembers the order brackets were opened, so each closing bracket can be checked against the most recent unclosed one.'),
    dict(slug='flatten-nested-list', title='Flatten a nested list', level='Intermediate', topic='Recursion', group='Python',
         fn='flatten',
         prompt=('Write <code>flatten(items)</code> that turns a list nested to any depth into a flat list, keeping the order. '
                 'Strings are values, not lists: do not split them into characters.'),
         starter='def flatten(items):\n    """[1, [2, [3]]] -> [1, 2, 3]"""\n    ',
         solution='''def flatten(items):
    out = []
    for x in items:
        if isinstance(x, list):
            out.extend(flatten(x))
        else:
            out.append(x)
    return out
''',
         tests=[[[1, [2, [3, [4]]], 5]], [[]], [[[], [[]]]], [[['a', ['b']], 'c']]],
         traps=['def flatten(items):\n    return [x for sub in items for x in (sub if isinstance(sub, list) else [sub])]\n',
                'def flatten(items):\n    out = []\n    for x in items:\n        if hasattr(x, "__iter__"):\n            out.extend(flatten(list(x)))\n        else:\n            out.append(x)\n    return out\n'],
         hints=['A one-level comprehension handles <code>[[1], [2]]</code> but not deeper nesting.',
                'Call <code>flatten</code> on each element that is itself a list, and check with <code>isinstance(x, list)</code>.'],
         explain=('Recursion matches the shape of the data. Checking for "iterable" instead of <code>list</code> is a classic bug: '
                  'strings are iterable, and a one-character string contains itself, so the recursion never ends.')),
    dict(slug='merge-intervals', title='Merge overlapping intervals', level='Intermediate', topic='Sorting', group='Python',
         fn='merge',
         prompt=('Write <code>merge(intervals)</code>. Each interval is <code>[start, end]</code>; the input is not sorted. Merge '
                 'intervals that overlap or touch (<code>[1, 3]</code> and <code>[3, 5]</code> become <code>[1, 5]</code>) and return '
                 'the result sorted by start.'),
         starter='def merge(intervals):\n    """[[1, 3], [2, 6]] -> [[1, 6]]"""\n    ',
         solution='''def merge(intervals):
    out = []
    for start, end in sorted(intervals):
        if out and start <= out[-1][1]:
            out[-1][1] = max(out[-1][1], end)
        else:
            out.append([start, end])
    return out
''',
         tests=[[[[1, 3], [2, 6], [8, 10], [15, 18]]], [[[5, 7], [1, 3], [3, 4]]], [[]], [[[1, 10], [2, 3]]]],
         traps=['def merge(intervals):\n    out = []\n    for s, e in intervals:\n        if out and s <= out[-1][1]:\n            out[-1][1] = max(out[-1][1], e)\n        else:\n            out.append([s, e])\n    return out\n',
                'def merge(intervals):\n    out = []\n    for s, e in sorted(intervals):\n        if out and s < out[-1][1]:\n            out[-1][1] = max(out[-1][1], e)\n        else:\n            out.append([s, e])\n    return out\n',
                'def merge(intervals):\n    out = []\n    for s, e in sorted(intervals):\n        if out and s <= out[-1][1]:\n            out[-1][1] = e\n        else:\n            out.append([s, e])\n    return out\n'],
         hints=['Sort by start first; then you only ever compare with the last merged interval.',
                'When merging, keep the larger end: <code>[1, 10]</code> already covers <code>[2, 3]</code>.'],
         explain=('After sorting, overlapping intervals are adjacent, so one pass is enough: O(n log n) overall. The two usual slips are '
                  'using <code>&lt;</code> (touching intervals stay separate) and taking the new end instead of the max.')),
    dict(slug='chunk-into-batches', title='Split records into batches', level='Beginner', topic='Batching', group='Data engineering',
         fn='chunk',
         prompt=('APIs and bulk loaders often take at most N records per call. Write <code>chunk(items, size)</code> that returns a list '
                 'of lists of at most <code>size</code> items, in order, keeping the final partial batch. If <code>size</code> is less '
                 'than 1, raise <code>ValueError</code>.'),
         starter='def chunk(items, size):\n    """chunk([1, 2, 3, 4, 5], 2) -> [[1, 2], [3, 4], [5]]"""\n    ',
         solution='''def chunk(items, size):
    if size < 1:
        raise ValueError('size must be at least 1')
    return [items[i:i + size] for i in range(0, len(items), size)]
''',
         tests=[[[1, 2, 3, 4, 5], 2], [[], 3], [[1, 2], 5], [['a', 'b', 'c'], 1], [[1, 2, 3], 0], [[1, 2, 3], -1]],
         traps=['def chunk(items, size):\n    return [items[i * size:(i + 1) * size] for i in range(len(items) // size)]\n',
                'def chunk(items, size):\n    if size == 0:\n        raise ValueError("size")\n    return [items[i:i + size] for i in range(0, len(items), size)]\n'],
         hints=['<code>range(0, len(items), size)</code> gives the start index of every batch.',
                'Check the size before slicing; a negative step would make <code>range</code> silently return nothing.'],
         explain=('Slicing never fails past the end of a list, so the last partial batch comes for free. In Python 3.12+ '
                  '<code>itertools.batched(items, size)</code> does the same lazily, yielding tuples.')),
    dict(slug='dedupe-latest-record', title='Keep the latest record per id', level='Intermediate', topic='Deduplication', group='Data engineering',
         fn='dedupe_latest',
         prompt=('A CDC feed sends several versions of the same customer. Each record is a dict with <code>id</code>, '
                 '<code>email</code> and <code>updated_at</code> (an ISO date string such as <code>"2026-02-10"</code>). Write '
                 '<code>dedupe_latest(records)</code> that keeps only the version with the latest <code>updated_at</code> for each id '
                 'and returns them sorted by id. The input is in no particular order.'),
         starter='def dedupe_latest(records):\n    """Latest version per id, sorted by id."""\n    ',
         solution='''def dedupe_latest(records):
    latest = {}
    for r in records:
        cur = latest.get(r['id'])
        if cur is None or r['updated_at'] > cur['updated_at']:
            latest[r['id']] = r
    return [latest[k] for k in sorted(latest)]
''',
         tests=[[[{'id': 2, 'email': 'ben@new.com', 'updated_at': '2026-03-01'},
                  {'id': 1, 'email': 'asha@a.com', 'updated_at': '2026-01-05'},
                  {'id': 2, 'email': 'ben@old.com', 'updated_at': '2026-01-20'}]],
                [[{'id': 3, 'email': 'c@3.com', 'updated_at': '2026-02-14'},
                  {'id': 3, 'email': 'c@1.com', 'updated_at': '2026-01-02'},
                  {'id': 3, 'email': 'c@2.com', 'updated_at': '2026-03-01'}]],
                [[]]],
         traps=['def dedupe_latest(records):\n    latest = {r["id"]: r for r in records}\n    return [latest[k] for k in sorted(latest)]\n',
                'def dedupe_latest(records):\n    latest = {}\n    for r in records:\n        latest.setdefault(r["id"], r)\n    return [latest[k] for k in sorted(latest)]\n'],
         hints=['Do not rely on input order: compare <code>updated_at</code> values.',
                'ISO dates (YYYY-MM-DD) sort correctly as strings, so <code>&gt;</code> works on them directly.'],
         explain=('A dict keyed by id keeps one record per key; the comparison decides which. "Last one wins" only works when the feed '
                  'is sorted, which CDC feeds often are not after retries and replays.')),
    dict(slug='flatten-json', title='Flatten nested JSON', level='Intermediate', topic='JSON', group='Data engineering',
         fn='flatten_json',
         prompt=('Before loading API responses into a table, nested objects are flattened into columns. Write '
                 '<code>flatten_json(obj)</code> that turns nested dicts into one dict with dotted keys, so '
                 '<code>{"a": {"b": 1}}</code> becomes <code>{"a.b": 1}</code>. Leave lists and other values as they are. An empty '
                 'nested dict produces no keys.'),
         starter='def flatten_json(obj, prefix=""):\n    """{"a": {"b": 1}} -> {"a.b": 1}"""\n    ',
         solution='''def flatten_json(obj, prefix=''):
    out = {}
    for key, value in obj.items():
        name = f'{prefix}.{key}' if prefix else key
        if isinstance(value, dict):
            out.update(flatten_json(value, name))
        else:
            out[name] = value
    return out
''',
         tests=[[{'a': 1, 'b': {'c': 2, 'd': {'e': 3}}}], [{'tags': ['x', 'y'], 'meta': {}}], [{}], [{'user': {'id': 7, 'name': None}}]],
         traps=['def flatten_json(obj, prefix=""):\n    out = {}\n    for k, v in obj.items():\n        if isinstance(v, dict):\n            for k2, v2 in v.items():\n                out[f"{k}.{k2}"] = v2\n        else:\n            out[k] = v\n    return out\n',
                'def flatten_json(obj, prefix=""):\n    out = {}\n    for k, v in obj.items():\n        if isinstance(v, dict):\n            out.update(flatten_json(v, k))\n        else:\n            out[f"{prefix}.{k}" if prefix else k] = v\n    return out\n'],
         hints=['Recurse into values that are dicts, passing the key path built so far.',
                'Build the full path: the prefix for <code>e</code> in <code>{"b": {"d": {"e": 3}}}</code> is <code>b.d</code>.'],
         explain=('Passing the accumulated prefix down the recursion builds the full path at any depth. Losing the parent prefix when '
                  'recursing is the common bug: it works for two levels and breaks at three.')),
    dict(slug='csv-totals', title='Totals from a CSV export', level='Intermediate', topic='CSV parsing', group='Data engineering',
         fn='total_by_customer',
         prompt=('<code>csv_text</code> is a CSV file with the header <code>customer,note,amount</code>. Notes can contain commas inside '
                 'quotes, and some rows have an empty amount. Write <code>total_by_customer(csv_text)</code> that returns '
                 '<code>{customer: total amount}</code>, skipping rows with no amount, with totals rounded to 2 decimal places.'),
         starter='import csv\nimport io\n\ndef total_by_customer(csv_text):\n    """{customer: total} from CSV text."""\n    ',
         solution='''import csv
import io

def total_by_customer(csv_text):
    totals = {}
    for row in csv.DictReader(io.StringIO(csv_text)):
        amount = (row['amount'] or '').strip()
        if not amount:
            continue
        totals[row['customer']] = round(totals.get(row['customer'], 0) + float(amount), 2)
    return totals
''',
         tests=[['customer,note,amount\nAcme,"paid, late",12.50\nBolt,,5\nAcme,ok,7.25\n'],
                ['customer,note,amount\nAcme,"refund pending, check",\nBolt,a,0.1\nBolt,b,0.2\n'],
                ['customer,note,amount\n']],
         traps=["def total_by_customer(csv_text):\n    totals = {}\n    for line in csv_text.strip().split('\\n')[1:]:\n        customer, note, amount = line.split(',', 2)\n        if amount:\n            totals[customer] = totals.get(customer, 0) + float(amount)\n    return totals\n",
                "import csv, io\ndef total_by_customer(csv_text):\n    totals = {}\n    for row in csv.DictReader(io.StringIO(csv_text)):\n        totals[row['customer']] = totals.get(row['customer'], 0) + float(row['amount'] or 0)\n    return totals\n"],
         hints=['Splitting lines on commas breaks on quoted notes such as <code>"paid, late"</code>. The <code>csv</code> module handles quoting.',
                '<code>csv.DictReader(io.StringIO(text))</code> gives one dict per row, keyed by the header.'],
         explain=('Never parse CSV with <code>split(",")</code>: quoting, embedded commas and newlines need a real parser. For money in '
                  'production use <code>decimal.Decimal</code>; rounding floats is acceptable for a report like this one.')),
    dict(slug='daily-totals-utc', title='Daily totals in UTC', level='Advanced', topic='Time zones', group='Data engineering',
         fn='daily_totals_utc',
         prompt=('Events arrive with timestamps in different time zones, such as <code>"2026-03-02T01:00:00+05:30"</code>. Write '
                 '<code>daily_totals_utc(events)</code>, where each event is <code>{"ts": ..., "amount": ...}</code>, that returns '
                 '<code>{"YYYY-MM-DD": total}</code> grouped by the <em>UTC</em> date.'),
         starter='from datetime import datetime, timezone\n\ndef daily_totals_utc(events):\n    """{utc_date: total amount}"""\n    ',
         solution='''from datetime import datetime, timezone

def daily_totals_utc(events):
    totals = {}
    for e in events:
        day = datetime.fromisoformat(e['ts']).astimezone(timezone.utc).date().isoformat()
        totals[day] = totals.get(day, 0) + e['amount']
    return totals
''',
         tests=[[[{'ts': '2026-03-02T01:00:00+05:30', 'amount': 10}, {'ts': '2026-03-01T20:00:00+00:00', 'amount': 5},
                  {'ts': '2026-03-02T12:00:00+05:30', 'amount': 7}]],
                [[{'ts': '2026-03-01T22:30:00-05:00', 'amount': 3}]],
                [[]]],
         traps=['def daily_totals_utc(events):\n    totals = {}\n    for e in events:\n        d = e["ts"][:10]\n        totals[d] = totals.get(d, 0) + e["amount"]\n    return totals\n',
                'from datetime import datetime\ndef daily_totals_utc(events):\n    totals = {}\n    for e in events:\n        d = datetime.fromisoformat(e["ts"]).date().isoformat()\n        totals[d] = totals.get(d, 0) + e["amount"]\n    return totals\n'],
         hints=['The first 10 characters are the <em>local</em> date, not the UTC date.',
                '<code>datetime.fromisoformat(ts)</code> keeps the offset; <code>.astimezone(timezone.utc)</code> converts it.'],
         explain=('01:00 in India (+05:30) is 19:30 the previous day in UTC, so slicing the string files the event under the wrong day. '
                  'Convert to UTC before deriving the date, and store timestamps in UTC throughout a pipeline.')),
    dict(slug='sessionize-events', title='Count user sessions', level='Advanced', topic='Sessionisation', group='Data engineering',
         fn='count_sessions',
         prompt=('Each event is <code>[user, ts]</code>, with <code>ts</code> in seconds; events are not sorted. A new session starts '
                 'when more than 1,800 seconds (30 minutes) have passed since the same user\'s previous event; a gap of exactly 1,800 '
                 'stays in the same session. Write <code>count_sessions(events)</code> returning <code>{user: number of sessions}</code>.'),
         starter='def count_sessions(events, gap=1800):\n    """{user: sessions}; new session after a gap > 30 minutes."""\n    ',
         solution='''def count_sessions(events, gap=1800):
    sessions, last = {}, {}
    for user, ts in sorted(events, key=lambda e: (e[0], e[1])):
        if user not in last or ts - last[user] > gap:
            sessions[user] = sessions.get(user, 0) + 1
        last[user] = ts
    return sessions
''',
         tests=[[[['a', 0], ['a', 1000], ['a', 4000], ['b', 10]]], [[['a', 4000], ['a', 0], ['a', 1000]]],
                [[['a', 0], ['a', 1800], ['a', 3601]]], [[]]],
         traps=['def count_sessions(events, gap=1800):\n    sessions, last = {}, {}\n    for user, ts in events:\n        if user not in last or ts - last[user] > gap:\n            sessions[user] = sessions.get(user, 0) + 1\n        last[user] = ts\n    return sessions\n',
                'def count_sessions(events, gap=1800):\n    sessions, last = {}, {}\n    for user, ts in sorted(events):\n        if user not in last or ts - last[user] >= gap:\n            sessions[user] = sessions.get(user, 0) + 1\n        last[user] = ts\n    return sessions\n'],
         hints=['Sort by user and time first; otherwise gaps are measured between the wrong events.',
                'Compare with <code>&gt;</code>, not <code>&gt;=</code>: exactly 30 minutes is still the same session.'],
         explain=('Sessionisation is a gaps-and-islands problem: sort, compare each event with the previous one for the same user, and '
                  'start a new session when the gap exceeds the threshold. Late or replayed events make sorting essential.')),
]
