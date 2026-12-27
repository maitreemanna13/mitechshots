"""A teaching model of the Agent2Agent (A2A) protocol v1.0, standard library only.

A data-quality agent owned by one team is called by an incident agent owned by another. Covered: the Agent Card at
/.well-known/agent-card.json, credentials from the card's security schemes, the A2A-Version header, JSON-RPC methods
SendMessage, SendStreamingMessage, GetTask and CancelTask, task states, input-required turns in one contextId,
artifacts, streaming events and push notifications to a webhook. Field layouts are simplified; this is not a
conformant implementation.
"""
import itertools
import json

VERSION = '1.0'

CARD = {
    'name': 'Corvane data-quality agent',
    'description': 'Runs data-quality checks on silver and gold tables and reports issues.',
    'version': '3.2.0',
    'provider': {'organization': 'Corvane data platform team'},
    'supportedInterfaces': [{'url': 'https://dq-agent.corvane.internal/a2a', 'protocolBinding': 'JSONRPC',
                             'protocolVersion': VERSION}],
    'capabilities': {'streaming': True, 'pushNotifications': True},
    'securitySchemes': {'bearer': {'type': 'http', 'scheme': 'bearer'}},
    'securityRequirements': [{'bearer': []}],
    'defaultInputModes': ['text/plain', 'application/json'],
    'defaultOutputModes': ['application/json'],
    'skills': [{'id': 'dq-check', 'name': 'Data-quality check',
                'description': 'Check nulls, duplicates and freshness for one table and one date.',
                'tags': ['data-quality'], 'examples': ['check silver.meter_reads for 2026-11-03']}],
}

TABLE_DATA = {('silver.meter_reads', '2026-11-03'): {'rows': 1_204_331, 'null_kwh': 1_812, 'duplicates': 0,
                                                     'arrived': '05:41'},
              ('silver.meter_reads', '2026-11-04'): {'rows': 1_198_020, 'null_kwh': 12, 'duplicates': 3_904,
                                                     'arrived': '05:38'}}
TOKENS = {'tok-incident-agent': 'incident-agent'}


class DQAgent:
    """The remote agent (A2A server)."""

    def __init__(self):
        self.tasks, self.ids, self.webhooks, self.pushed = {}, itertools.count(1), {}, []

    def well_known(self, path):
        return CARD if path == '/.well-known/agent-card.json' else None

    def handle(self, headers, body):
        if headers.get('A2A-Version') != VERSION:
            return 400, {'type': 'https://a2a-protocol.org/errors/version-not-supported',
                         'title': 'Version not supported', 'supported': [VERSION]}
        auth = headers.get('Authorization', '')
        if auth.removeprefix('Bearer ') not in TOKENS:
            return 401, {'title': 'Missing or invalid credentials'}
        req = json.loads(body)
        fn = {'SendMessage': self.send, 'GetTask': self.get, 'CancelTask': self.cancel,
              'SendStreamingMessage': self.stream}.get(req['method'])
        if fn is None:
            return 200, {'jsonrpc': '2.0', 'id': req['id'], 'error': {'code': -32601, 'message': 'Method not found'}}
        return 200, {'jsonrpc': '2.0', 'id': req['id'], 'result': fn(req['params'])}

    # --- methods -----------------------------------------------------------------------------------------------

    def _task(self, msg):
        tid = msg.get('taskId')
        if tid in self.tasks:
            return self.tasks[tid]
        n = next(self.ids)
        t = {'id': f'task-{n}', 'contextId': msg.get('contextId') or f'ctx-{n}',
             'status': {'state': 'TASK_STATE_SUBMITTED'}, 'artifacts': [], 'history': [], 'events': []}
        self.tasks[t['id']] = t
        return t

    def _set(self, t, state, text=None):
        t['status'] = {'state': state}
        if text:
            t['status']['message'] = {'role': 'ROLE_AGENT', 'parts': [{'text': text}]}
        t['events'].append({'statusUpdate': {'taskId': t['id'], 'state': state}})
        if t['id'] in self.webhooks:
            self.pushed.append((self.webhooks[t['id']], state))

    def send(self, p):
        msg = p['message']
        t = self._task(msg)
        hook = p.get('configuration', {}).get('taskPushNotificationConfig', {}).get('url')
        if hook:
            self.webhooks[t['id']] = hook
        t['history'].append(msg)
        if t['status']['state'] == 'TASK_STATE_CANCELED':
            return self._view(t)
        words = [w.strip(',.;:?!') for part in msg['parts'] for w in part.get('text', '').split()]
        data = next((part['data'] for part in msg['parts'] if 'data' in part), {})
        table = data.get('table') or next((w for w in words if w.startswith(('silver.', 'gold.'))), None)
        date = data.get('date') or next((w for w in words if w[:4].isdigit() and w.count('-') == 2), None)
        if t.get('pending'):
            table, date = table or t['pending'].get('table'), date or t['pending'].get('date')
        if not table or not date:
            t['pending'] = {'table': table, 'date': date}
            self._set(t, 'TASK_STATE_INPUT_REQUIRED', 'Which table and date should I check?' if not table
                      else f'Which date should I check for {table}?')
            return self._view(t)
        self._set(t, 'TASK_STATE_WORKING')
        facts = TABLE_DATA.get((table, date))
        if facts is None:
            self._set(t, 'TASK_STATE_FAILED', f'No data for {table} on {date}.')
            return self._view(t)
        issues = []
        if facts['null_kwh'] / facts['rows'] > 0.001:
            issues.append(f"null kwh rate {facts['null_kwh'] / facts['rows']:.2%} above 0.10%")
        if facts['duplicates']:
            issues.append(f"{facts['duplicates']:,} duplicate (meter_id, read_ts) rows")
        report = {'table': table, 'date': date, 'rows': facts['rows'], 'issues': issues, 'passed': not issues}
        art = {'artifactId': f"{t['id']}-report", 'name': 'dq-report', 'parts': [{'data': report}]}
        t['artifacts'].append(art)
        t['events'].append({'artifactUpdate': {'taskId': t['id'], 'artifact': art['artifactId']}})
        self._set(t, 'TASK_STATE_COMPLETED')
        return self._view(t)

    def stream(self, p):
        """Streaming over SSE in the real protocol; here the list of events the stream would carry."""
        t = self.tasks.get(self.send(p)['id'])
        return {'events': t['events']}

    def get(self, p):
        return self._view(self.tasks[p['id']])

    def cancel(self, p):
        t = self.tasks[p['id']]
        if t['status']['state'] in ('TASK_STATE_COMPLETED', 'TASK_STATE_FAILED', 'TASK_STATE_CANCELED'):
            return {'error': f"task is {t['status']['state']}, cannot cancel"}
        self._set(t, 'TASK_STATE_CANCELED')
        return self._view(t)

    @staticmethod
    def _view(t):
        return {k: v for k, v in t.items() if k in ('id', 'contextId', 'status', 'artifacts')}


class Client:
    """The calling agent (A2A client): discovers the card, picks an interface, sends credentials on every call."""

    def __init__(self, remote, token='tok-incident-agent', version=VERSION):
        self.remote, self.token, self.version, self.n = remote, token, version, 0
        self.card = remote.well_known('/.well-known/agent-card.json')
        self.interface = next(i for i in self.card['supportedInterfaces'] if i['protocolBinding'] == 'JSONRPC')

    def call(self, method, params):
        self.n += 1
        headers = {'A2A-Version': self.version, 'Content-Type': 'application/a2a+json'}
        if self.token:
            headers['Authorization'] = f'Bearer {self.token}'
        body = json.dumps({'jsonrpc': '2.0', 'id': self.n, 'method': method, 'params': params})
        return self.remote.handle(headers, body)

    def send(self, parts, task=None, push_url=None, method='SendMessage'):
        msg = {'messageId': f'm-{self.n + 1}', 'role': 'ROLE_USER', 'parts': parts}
        if task:
            msg['taskId'], msg['contextId'] = task['id'], task['contextId']
        params = {'message': msg}
        if push_url:
            params['configuration'] = {'taskPushNotificationConfig': {'url': push_url}}
        return self.call(method, params)
