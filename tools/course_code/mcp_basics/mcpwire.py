"""A teaching model of the Model Context Protocol wire format (spec version 2026-07-28), standard library only.

It covers the parts this chapter needs: JSON-RPC 2.0 messages, per-request `_meta` with the protocol version (this
version has no initialize handshake and no sessions), `server/discover`, tools, resources, resource templates and
prompts, and the two kinds of error: protocol errors (JSON-RPC errors) and tool execution errors (a normal result
with isError true). It is not a conformant implementation; use an official SDK for real servers.
"""
import json

PROTOCOL = '2026-07-28'
META = 'io.modelcontextprotocol/'

CATALOG = {
    'silver.meter_reads': {'owner': 'metering', 'rows': 18_400_000,
                           'columns': {'meter_id': 'STRING', 'read_ts': 'TIMESTAMP', 'kwh': 'DECIMAL(10,2)'},
                           'description': 'Validated half-hourly meter reads'},
    'silver.meters': {'owner': 'metering', 'rows': 412_000,
                      'columns': {'meter_id': 'STRING', 'region': 'STRING', 'installed': 'DATE'},
                      'description': 'Meter master data with region'},
    'gold.billing_daily': {'owner': 'billing-data', 'rows': 9_100_000,
                           'columns': {'account_id': 'STRING', 'bill_date': 'DATE', 'amount': 'DECIMAL(12,2)'},
                           'description': 'Daily billed amounts per account'},
}


class CatalogServer:
    """An MCP server for a data catalogue: three tools, table schemas as resources, one prompt."""

    name, version = 'corvane-catalog', '1.4.0'
    supported = [PROTOCOL]

    TOOLS = [
        {'name': 'search_datasets', 'title': 'Search datasets',
         'description': 'Find tables whose name or description contains the term.',
         'inputSchema': {'type': 'object', 'properties': {'term': {'type': 'string'}}, 'required': ['term']},
         'outputSchema': {'type': 'object', 'properties': {'tables': {'type': 'array', 'items': {'type': 'string'}}}},
         'annotations': {'readOnlyHint': True}},
        {'name': 'row_count', 'title': 'Row count',
         'description': 'Return the row count of one table.',
         'inputSchema': {'type': 'object', 'properties': {'table': {'type': 'string'}}, 'required': ['table']},
         'annotations': {'readOnlyHint': True}},
        {'name': 'drop_partition', 'title': 'Drop partition',
         'description': 'Delete one date partition of a table.',
         'inputSchema': {'type': 'object', 'properties': {'table': {'type': 'string'}, 'date': {'type': 'string'}},
                         'required': ['table', 'date']},
         'annotations': {'readOnlyHint': False, 'destructiveHint': True}},
    ]
    PROMPTS = [{'name': 'investigate_failure', 'title': 'Investigate a failed load',
                'description': 'Start an investigation of a failed load into a table.',
                'arguments': [{'name': 'table', 'required': True}, {'name': 'error', 'required': False}]}]

    def __init__(self):
        self.dropped = []

    # --- JSON-RPC plumbing -------------------------------------------------------------------------------------

    def handle(self, raw):
        msg = json.loads(raw)
        rid = msg.get('id')
        version = msg.get('params', {}).get('_meta', {}).get(META + 'protocolVersion')
        if version not in self.supported:
            return self._error(rid, -32022, 'Unsupported protocol version', {'supported': self.supported})
        method = msg['method'].replace('/', '_')
        fn = getattr(self, 'm_' + method, None)
        if fn is None:
            return self._error(rid, -32601, f"Method not found: {msg['method']}")
        try:
            result = fn(msg.get('params', {}))
        except KeyError as e:
            return self._error(rid, -32602, f'Invalid params: {e.args[0]}')
        result.setdefault('resultType', 'complete')
        result['_meta'] = {META + 'serverInfo': {'name': self.name, 'version': self.version}}
        return json.dumps({'jsonrpc': '2.0', 'id': rid, 'result': result})

    @staticmethod
    def _error(rid, code, message, data=None):
        err = {'code': code, 'message': message}
        if data is not None:
            err['data'] = data
        return json.dumps({'jsonrpc': '2.0', 'id': rid, 'error': err})

    # --- methods -----------------------------------------------------------------------------------------------

    def m_server_discover(self, p):
        return {'serverInfo': {'name': self.name, 'version': self.version}, 'supportedVersions': self.supported,
                'capabilities': {'tools': {'listChanged': False}, 'resources': {'listChanged': False},
                                 'prompts': {'listChanged': False}}}

    def m_tools_list(self, p):
        return {'tools': self.TOOLS}

    def m_tools_call(self, p):
        name, args = p['name'], p.get('arguments', {})
        if name not in {t['name'] for t in self.TOOLS}:
            raise KeyError(f'unknown tool {name}')
        if name == 'search_datasets':
            term = args['term'].lower()
            hits = sorted(t for t, d in CATALOG.items() if term in t or term in d['description'].lower())
            return {'content': [{'type': 'text', 'text': ', '.join(hits) or 'no match'}],
                    'structuredContent': {'tables': hits}}
        table = args.get('table')
        if table not in CATALOG:                                   # execution error: the model can correct itself
            return {'content': [{'type': 'text', 'text': f'Table {table} not found. Use search_datasets first.'}],
                    'isError': True}
        if name == 'row_count':
            return {'content': [{'type': 'text', 'text': str(CATALOG[table]['rows'])}]}
        self.dropped.append((table, args['date']))
        return {'content': [{'type': 'text', 'text': f"dropped {table} partition {args['date']}"}]}

    def m_resources_list(self, p):
        return {'resources': [{'uri': f'catalog://tables/{t}', 'name': t, 'mimeType': 'application/json',
                               'description': d['description']} for t, d in sorted(CATALOG.items())]}

    def m_resources_templates_list(self, p):
        return {'resourceTemplates': [{'uriTemplate': 'catalog://tables/{table}', 'name': 'table schema',
                                       'mimeType': 'application/json'}]}

    def m_resources_read(self, p):
        uri = p['uri']
        table = uri.removeprefix('catalog://tables/')
        if table not in CATALOG:
            raise KeyError(f'resource not found {uri}')
        d = CATALOG[table]
        body = {'table': table, 'owner': d['owner'], 'columns': d['columns']}
        return {'contents': [{'uri': uri, 'mimeType': 'application/json', 'text': json.dumps(body)}]}

    def m_prompts_list(self, p):
        return {'prompts': self.PROMPTS}

    def m_prompts_get(self, p):
        if p['name'] != 'investigate_failure':
            raise KeyError(f"unknown prompt {p['name']}")
        a = p.get('arguments', {})
        text = (f"The load into {a['table']} failed" + (f" with: {a['error']}" if a.get('error') else '') +
                '. Read the table schema resource, check recent row counts, and propose the most likely cause.')
        return {'messages': [{'role': 'user', 'content': {'type': 'text', 'text': text}}]}


class Client:
    """The client side inside a host. Every request carries the protocol version in _meta."""

    def __init__(self, server, version=PROTOCOL):
        self.server, self.version, self.next_id, self.log = server, version, 1, []

    def request(self, method, params=None):
        params = dict(params or {})
        params['_meta'] = {META + 'protocolVersion': self.version,
                           META + 'clientInfo': {'name': 'corvane-assistant', 'version': '0.9'}}
        raw = json.dumps({'jsonrpc': '2.0', 'id': self.next_id, 'method': method, 'params': params})
        self.next_id += 1
        reply = self.server.handle(raw)
        self.log.append((len(raw), len(reply)))
        return json.loads(reply)


class Host:
    """The AI application. It decides which tool calls need the user's consent before the client sends them.
    Annotations come from the server, so the host trusts them only for servers it trusts."""

    def __init__(self, client, trusted_server, approve):
        self.client, self.trusted, self.approve = client, trusted_server, approve
        self.tools = {t['name']: t for t in client.request('tools/list')['result']['tools']}
        self.asked = 0

    def call(self, name, arguments):
        tool = self.tools[name]
        read_only = self.trusted and tool.get('annotations', {}).get('readOnlyHint') is True
        if not read_only:
            self.asked += 1
            if not self.approve(name, arguments):
                return {'declined': True}
        return self.client.request('tools/call', {'name': name, 'arguments': arguments})
