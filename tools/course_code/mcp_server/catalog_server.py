"""A catalogue MCP server over stdio (one JSON-RPC message per line), standard library only.

Teaching implementation of the 2026-07-28 message shapes with production habits: input schemas generated from type
hints and enforced, per-caller authorization (the caller identity comes from the environment, as stdio servers
take credentials from their environment), safe SQL built only from catalogue identifiers, pagination with cursors,
a result size cap, and an append-only audit log. The warehouse is an in-memory SQLite database.
Run:  python catalog_server.py   (then write JSON lines to stdin)
"""
import inspect
import json
import os
import sqlite3
import sys
import typing

PROTOCOL = '2026-07-28'
META = 'io.modelcontextprotocol/'
MAX_ROWS = 5
TYPES = {str: 'string', int: 'integer', float: 'number', bool: 'boolean'}


class ToolError(Exception):
    """A problem the model should see: becomes a result with isError true."""


class Server:
    def __init__(self, name, version):
        self.name, self.version, self.tools = name, version, {}

    def tool(self, read_only=True):
        """Register a function as a tool; its signature becomes the inputSchema, its docstring the description."""
        def wrap(fn):
            sig = inspect.signature(fn)
            hints = typing.get_type_hints(fn)
            props, required = {}, []
            for p in sig.parameters.values():
                props[p.name] = {'type': TYPES[hints[p.name]]}
                if p.default is inspect.Parameter.empty:
                    required.append(p.name)
                else:
                    props[p.name]['default'] = p.default
            self.tools[fn.__name__] = {
                'fn': fn, 'def': {'name': fn.__name__, 'description': inspect.getdoc(fn),
                                  'inputSchema': {'type': 'object', 'properties': props, 'required': required,
                                                  'additionalProperties': False},
                                  'annotations': {'readOnlyHint': read_only}}}
            return fn
        return wrap

    def validate(self, name, args):
        schema = self.tools[name]['def']['inputSchema']
        for r in schema['required']:
            if r not in args:
                raise KeyError(f'missing argument {r}')
        for k, v in args.items():
            if k not in schema['properties']:
                raise KeyError(f'unexpected argument {k}')
            want = schema['properties'][k]['type']
            ok = {'string': str, 'integer': int, 'number': (int, float), 'boolean': bool}[want]
            if not isinstance(v, ok) or (want == 'integer' and isinstance(v, bool)):
                raise KeyError(f'argument {k} must be {want}')

    def handle(self, msg):
        rid, params = msg.get('id'), msg.get('params', {})
        if params.get('_meta', {}).get(META + 'protocolVersion') != PROTOCOL:
            return {'jsonrpc': '2.0', 'id': rid, 'error': {'code': -32022, 'message': 'Unsupported protocol version',
                                                           'data': {'supported': [PROTOCOL]}}}
        try:
            if msg['method'] == 'server/discover':
                result = {'serverInfo': {'name': self.name, 'version': self.version}, 'capabilities': {'tools': {}}}
            elif msg['method'] == 'tools/list':
                result = {'tools': [t['def'] for t in self.tools.values()]}
            elif msg['method'] == 'tools/call':
                name, args = params.get('name'), params.get('arguments', {})
                if name not in self.tools:
                    raise KeyError(f'unknown tool {name}')
                self.validate(name, args)
                try:
                    out = self.tools[name]['fn'](**args)
                    result = {'content': [{'type': 'text', 'text': json.dumps(out)}], 'structuredContent': out}
                    audit(name, args, 'ok')
                except ToolError as e:
                    result = {'content': [{'type': 'text', 'text': str(e)}], 'isError': True}
                    audit(name, args, f'error: {e}')
            else:
                return {'jsonrpc': '2.0', 'id': rid, 'error': {'code': -32601, 'message': 'Method not found'}}
        except KeyError as e:
            return {'jsonrpc': '2.0', 'id': rid, 'error': {'code': -32602, 'message': f'Invalid params: {e.args[0]}'}}
        result['resultType'] = 'complete'
        return {'jsonrpc': '2.0', 'id': rid, 'result': result}


# --- the warehouse and its access rules ----------------------------------------------------------------------

DB = sqlite3.connect(':memory:')
DB.executescript('''
CREATE TABLE meter_daily (meter_id TEXT, region TEXT, read_date TEXT, kwh REAL);
CREATE TABLE billing_daily (account_id TEXT, region TEXT, bill_date TEXT, amount REAL);
''')
for i in range(40):
    DB.execute('INSERT INTO meter_daily VALUES (?, ?, ?, ?)',
               (f'M-{1000 + i % 8}', ['north', 'south', 'harbour'][i % 3], f'2026-11-{1 + i % 5:02d}', 10 + (i * 7) % 13))
    DB.execute('INSERT INTO billing_daily VALUES (?, ?, ?, ?)',
               (f'A-{500 + i % 6}', ['north', 'south', 'harbour'][i % 3], f'2026-11-{1 + i % 5:02d}', 20 + (i * 11) % 17))

TABLES = {'meter_daily': {'owner': 'metering', 'measures': ['kwh'], 'dims': ['region', 'read_date', 'meter_id']},
          'billing_daily': {'owner': 'billing', 'measures': ['amount'], 'dims': ['region', 'bill_date']}}
ROLES = {'analyst-metering': {'metering'}, 'analyst-billing': {'billing'}, 'platform-admin': {'metering', 'billing'}}
CALLER = os.environ.get('CATALOG_CALLER', 'analyst-metering')
AUDIT = []


def audit(tool, args, outcome):
    AUDIT.append({'seq': len(AUDIT) + 1, 'caller': CALLER, 'tool': tool, 'args': args, 'outcome': outcome})


def allowed(table):
    if table not in TABLES:
        raise ToolError(f'Unknown table {table}. Call list_tables to see what you can query.')
    if TABLES[table]['owner'] not in ROLES.get(CALLER, set()):
        raise ToolError(f'Permission denied: {CALLER} cannot read {table}.')


server = Server('corvane-catalog', '2.0.0')


@server.tool()
def list_tables(limit: int = 10, cursor: str = '') -> dict:
    """List tables you can query, with their measures and dimensions. Paginated: pass nextCursor to continue."""
    visible = sorted(t for t, d in TABLES.items() if d['owner'] in ROLES.get(CALLER, set()))
    start = int(cursor or 0)
    page = visible[start:start + limit]
    out = {'tables': [{'name': t, 'measures': TABLES[t]['measures'], 'dims': TABLES[t]['dims']} for t in page]}
    if start + limit < len(visible):
        out['nextCursor'] = str(start + limit)
    return out


@server.tool()
def aggregate(table: str, measure: str, group_by: str) -> dict:
    """Sum a measure grouped by one dimension. Only catalogue column names are accepted."""
    allowed(table)
    t = TABLES[table]
    if measure not in t['measures'] or group_by not in t['dims']:
        raise ToolError(f"Use measure in {t['measures']} and group_by in {t['dims']}.")
    sql = f'SELECT {group_by}, ROUND(SUM({measure}), 2) FROM {table} GROUP BY {group_by} ORDER BY {group_by}'
    rows = DB.execute(sql).fetchall()
    return {'rows': [list(r) for r in rows[:MAX_ROWS]], 'truncated': len(rows) > MAX_ROWS, 'total_rows': len(rows)}


@server.tool()
def sample_rows(table: str, n: int = 5) -> dict:
    """Return up to n rows of a table (capped at 5)."""
    allowed(table)
    rows = DB.execute(f'SELECT * FROM {table} LIMIT ?', (min(n, MAX_ROWS),)).fetchall()
    return {'rows': [list(r) for r in rows], 'capped': n > MAX_ROWS}


def main():
    for line in sys.stdin:
        if not line.strip():
            continue
        msg = json.loads(line)
        if msg.get('method') == 'debug/audit':                 # lab-only helper to read the audit log
            reply = {'jsonrpc': '2.0', 'id': msg.get('id'), 'result': {'audit': AUDIT}}
        else:
            reply = server.handle(msg)
        sys.stdout.write(json.dumps(reply) + '\n')
        sys.stdout.flush()


if __name__ == '__main__':
    main()
