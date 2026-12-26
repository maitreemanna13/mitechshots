"""Function and tool calling: the loop, tool schemas, guards, approvals and limits (standard library + SQLite).

The message shapes follow the common pattern of LLM APIs (assistant 'tool_use' blocks, user 'tool_result' blocks).
The model is scripted: each reply is written in advance to show one behaviour. What is tested is the harness:
registry, validation, execution, guards, approvals, iteration limits and the audit log.
Fenwick Advisory (fictional) gives an assistant read access to a client's warehouse.
"""
import random
import re
import sqlite3
from datetime import date, timedelta


def make_warehouse(seed=4):
    rng = random.Random(seed)
    db = sqlite3.connect(':memory:')
    db.execute('CREATE TABLE shipments (id INTEGER, region TEXT, shipped TEXT, delivered TEXT, sla_days INTEGER)')
    db.execute('CREATE TABLE load_log (table_name TEXT, loaded_at TEXT)')
    today = date(2026, 12, 16)
    rows = []
    for i in range(600):
        shipped = today - timedelta(days=rng.randrange(1, 6))
        r = rng.choice(['north', 'south', 'east', 'west'])
        late = rng.random() < {'north': 0.10, 'south': 0.25, 'east': 0.15, 'west': 0.12}[r]
        delivered = shipped + timedelta(days=rng.randrange(4, 7) if late else rng.randrange(1, 4))
        rows.append((i, r, shipped.isoformat(), delivered.isoformat(), 3))
    db.executemany('INSERT INTO shipments VALUES (?,?,?,?,?)', rows)
    db.execute("INSERT INTO load_log VALUES ('shipments', '2026-12-16T05:40:00')")
    return db


# ---------- tool definitions (JSON Schema, as most APIs expect) ----------
TOOLS = {
    'list_tables': {'description': 'List tables in the warehouse.', 'input_schema': {
        'type': 'object', 'properties': {}, 'required': []}},
    'describe_table': {'description': 'Columns and types of one table.', 'input_schema': {
        'type': 'object', 'properties': {'table': {'type': 'string'}}, 'required': ['table']}},
    'run_sql': {'description': 'Run ONE read-only SELECT. At most 50 rows are returned.', 'input_schema': {
        'type': 'object', 'properties': {'sql': {'type': 'string'}}, 'required': ['sql']}},
    'get_freshness': {'description': 'When a table was last loaded.', 'input_schema': {
        'type': 'object', 'properties': {'table': {'type': 'string'}}, 'required': ['table']}},
    'trigger_backfill': {'description': 'Re-run loads for a date range. Needs human approval.', 'needs_approval': True,
                         'input_schema': {'type': 'object', 'properties': {'table': {'type': 'string'},
                                                                           'days': {'type': 'integer'}},
                                          'required': ['table', 'days']}},
}


def check_input(name, args):
    if name not in TOOLS:
        return 'unknown tool %s' % name
    schema = TOOLS[name]['input_schema']
    missing = [k for k in schema['required'] if k not in args]
    if missing:
        return 'missing %s' % ', '.join(missing)
    extra = [k for k in args if k not in schema['properties']]
    if extra:
        return 'unexpected %s' % ', '.join(extra)
    for k, v in args.items():
        want = schema['properties'][k]['type']
        if (want == 'string' and not isinstance(v, str)) or (want == 'integer' and (
                not isinstance(v, int) or isinstance(v, bool))):
            return '%s must be %s' % (k, want)
    return None


READ_ONLY = re.compile(r'^\s*(select|with)\b', re.I)
FORBIDDEN = re.compile(r'\b(insert|update|delete|drop|alter|create|attach|pragma|replace)\b', re.I)


def guard_sql(sql):
    if ';' in sql.strip().rstrip(';'):
        return 'only one statement allowed'
    if not READ_ONLY.match(sql) or FORBIDDEN.search(sql):
        return 'only read-only SELECT statements are allowed'
    return None


class Harness:
    def __init__(self, db, approver=lambda name, args: False, max_rows=50):
        self.db, self.approver, self.max_rows, self.audit = db, approver, max_rows, []

    def execute(self, name, args):
        problem = check_input(name, args)
        if problem:
            return problem, True
        if TOOLS[name].get('needs_approval') and not self.approver(name, args):
            return 'not approved by a human; do not retry, tell the user', True
        if name == 'list_tables':
            return ', '.join(r[0] for r in self.db.execute("SELECT name FROM sqlite_master WHERE type='table' "
                                                            'ORDER BY name')), False
        if name == 'describe_table':
            cols = self.db.execute('PRAGMA table_info(%s)' % re.sub(r'\W', '', args['table'])).fetchall()
            return (', '.join('%s %s' % (c[1], c[2]) for c in cols) or 'no such table'), not cols
        if name == 'get_freshness':
            row = self.db.execute('SELECT MAX(loaded_at) FROM load_log WHERE table_name = ?', (args['table'],)).fetchone()
            return 'last loaded %s' % row[0], False
        if name == 'run_sql':
            problem = guard_sql(args['sql'])
            if problem:
                return problem, True
            try:
                cur = self.db.execute(args['sql'])
                rows = cur.fetchmany(self.max_rows + 1)
            except sqlite3.Error as e:
                return 'SQL error: %s' % e, True
            note = ' (truncated to %d rows)' % self.max_rows if len(rows) > self.max_rows else ''
            return '%s%s' % (rows[:self.max_rows], note), False
        return 'backfill of %s for %d days queued' % (args['table'], args['days']), False

    def run(self, model, question, max_turns=6):
        """The tool loop: call the model; while it asks for tools, run them all and return all results together."""
        messages = [{'role': 'user', 'content': question}]
        for turn in range(1, max_turns + 1):
            reply = model.complete(TOOLS, messages)
            messages.append({'role': 'assistant', 'content': reply['content']})
            if reply['stop_reason'] != 'tool_use':
                text = ' '.join(b['text'] for b in reply['content'] if b['type'] == 'text')
                return {'status': 'answered', 'turns': turn, 'answer': text, 'messages': messages}
            results = []
            for block in (b for b in reply['content'] if b['type'] == 'tool_use'):
                output, is_error = self.execute(block['name'], block['input'])
                self.audit.append((turn, block['name'], block['input'], 'error' if is_error else 'ok'))
                results.append({'type': 'tool_result', 'tool_use_id': block['id'], 'content': output,
                                'is_error': is_error})
            messages.append({'role': 'user', 'content': results})       # one message with every result
        return {'status': 'stopped: turn limit', 'turns': max_turns, 'answer': None, 'messages': messages}


class ScriptedModel:
    def __init__(self, replies):
        self.replies, self.seen = list(replies), []

    def complete(self, tools, messages):
        self.seen.append([dict(m) for m in messages])
        return self.replies.pop(0) if self.replies else self.replies_exhausted()

    def replies_exhausted(self):
        raise RuntimeError('script ran out of replies')


def use(id_, name, **args):
    return {'type': 'tool_use', 'id': id_, 'name': name, 'input': args}


def say(text):
    return {'type': 'text', 'text': text}
