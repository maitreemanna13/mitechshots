"""A provider-neutral LLM gateway, simulated with the standard library.

Application code speaks one neutral request and response format. Adapters translate to each provider's wire format.
The gateway routes by capability and data policy, fails over on errors, meters usage and keeps prompts per provider.
The three providers are fakes with deliberately different wire formats; they are not real services.
Fenwick Advisory is fictional.
"""
import json
from collections import defaultdict
from dataclasses import dataclass, field


# ---------------------------------------------------------------- the neutral contract

@dataclass
class ToolSpec:
    name: str
    description: str
    params: dict


@dataclass
class ChatRequest:
    messages: list                       # [{'role': 'user'|'assistant', 'content': str}]
    system: str = ''
    tools: list = field(default_factory=list)
    max_tokens: int = 500
    data_class: str = 'internal'         # public | internal | confidential
    team: str = 'unknown'
    prompt_id: str = ''


@dataclass
class ToolCall:
    id: str
    name: str
    args: dict


@dataclass
class ChatResponse:
    text: str
    tool_calls: list
    stop: str                            # 'end' | 'tool' | 'length'
    input_tokens: int
    output_tokens: int
    provider: str
    model: str


class ProviderError(Exception):
    pass


# ---------------------------------------------------------------- fake providers with different wire formats

def _tokens(text):
    return max(1, len(text) // 4)


def _decide(messages, tool_names):
    """Shared fake 'model' logic so differences come only from the wire formats."""
    last = messages[-1]['content']
    if tool_names and 'rows' in last.lower():
        return None, {'name': tool_names[0], 'args': {'table': 'orders'}}
    return f'Answer to: {last[:40]}', None


class ProviderA:
    """Blocks-style format: content is a list of typed blocks; tool input is an object."""
    name, model = 'provider-a', 'a-large-2026'
    supports_tools, region, hosting = True, 'eu', 'api'
    down = False

    def call(self, payload):
        if self.down:
            raise ProviderError('503 overloaded')
        text, tool = _decide(payload['messages'], [t['name'] for t in payload['tools']])
        blocks = [{'type': 'tool_use', 'id': 'tu_1', 'name': tool['name'], 'input': tool['args']}] if tool else \
                 [{'type': 'text', 'text': text}]
        return {'content': blocks, 'stop_reason': 'tool_use' if tool else 'end_turn',
                'usage': {'input_tokens': _tokens(json.dumps(payload)), 'output_tokens': _tokens(json.dumps(blocks))}}


class ProviderB:
    """Choices-style format: one message per choice; tool arguments arrive as a JSON string."""
    name, model = 'provider-b', 'b-pro-7'
    supports_tools, region, hosting = True, 'us', 'api'
    down = False

    def call(self, payload):
        if self.down:
            raise ProviderError('500 internal error')
        text, tool = _decide(payload['messages'], [t['function']['name'] for t in payload['tools']])
        msg = {'role': 'assistant', 'content': None if tool else text}
        if tool:
            msg['tool_calls'] = [{'id': 'call_9', 'function': {'name': tool['name'], 'arguments': json.dumps(tool['args'])}}]
        return {'choices': [{'message': msg, 'finish_reason': 'tool_calls' if tool else 'stop'}],
                'usage': {'prompt_tokens': _tokens(json.dumps(payload)), 'completion_tokens': _tokens(json.dumps(msg))}}


class ProviderC:
    """A self-hosted open-weight model behind a plain completion endpoint: no tool calling."""
    name, model = 'self-hosted', 'open-14b-instruct'
    supports_tools, region, hosting = False, 'fenwick-dc', 'self'
    down = False

    def call(self, payload):
        if self.down:
            raise ProviderError('connection refused')
        text, _ = _decide([{'role': 'user', 'content': payload['prompt'].rsplit('User:', 1)[-1]}], [])
        return {'output': text, 'tokens_in': _tokens(payload['prompt']), 'tokens_out': _tokens(text), 'truncated': False}


# ---------------------------------------------------------------- adapters: neutral <-> wire

class AdapterA:
    def to_wire(self, req, system):
        return {'system': system, 'max_tokens': req.max_tokens, 'messages': req.messages,
                'tools': [{'name': t.name, 'description': t.description, 'input_schema': t.params} for t in req.tools]}

    def from_wire(self, raw, p):
        text = ''.join(b['text'] for b in raw['content'] if b['type'] == 'text')
        calls = [ToolCall(b['id'], b['name'], b['input']) for b in raw['content'] if b['type'] == 'tool_use']
        stop = {'end_turn': 'end', 'tool_use': 'tool', 'max_tokens': 'length'}[raw['stop_reason']]
        return ChatResponse(text, calls, stop, raw['usage']['input_tokens'], raw['usage']['output_tokens'], p.name, p.model)


class AdapterB:
    def to_wire(self, req, system):
        msgs = ([{'role': 'system', 'content': system}] if system else []) + req.messages
        return {'messages': msgs, 'max_tokens': req.max_tokens,
                'tools': [{'type': 'function', 'function': {'name': t.name, 'description': t.description, 'parameters': t.params}}
                          for t in req.tools]}

    def from_wire(self, raw, p):
        choice = raw['choices'][0]
        msg = choice['message']
        calls = [ToolCall(c['id'], c['function']['name'], json.loads(c['function']['arguments'])) for c in msg.get('tool_calls', [])]
        stop = {'stop': 'end', 'tool_calls': 'tool', 'length': 'length'}[choice['finish_reason']]
        return ChatResponse(msg['content'] or '', calls, stop, raw['usage']['prompt_tokens'], raw['usage']['completion_tokens'], p.name, p.model)


class AdapterC:
    def to_wire(self, req, system):
        if req.tools:
            raise ValueError('self-hosted model has no tool calling')
        convo = '\n'.join(f"{'User' if m['role'] == 'user' else 'Assistant'}: {m['content']}" for m in req.messages)
        return {'prompt': f'{system}\n{convo}', 'max_new_tokens': req.max_tokens}

    def from_wire(self, raw, p):
        return ChatResponse(raw['output'], [], 'length' if raw['truncated'] else 'end', raw['tokens_in'], raw['tokens_out'], p.name, p.model)


# ---------------------------------------------------------------- prompt registry

PROMPTS = {   # one logical prompt, tuned per provider family, versioned
    ('pipeline-help', 'v3'): {'default': 'You help Fenwick engineers with pipelines. Answer briefly.',
                              'self-hosted': 'You are a helpful assistant for data pipelines. Keep answers under 100 words.'},
}


def render_system(prompt_id, provider_name):
    if not prompt_id:
        return ''
    variants = PROMPTS[tuple(prompt_id.split('@'))]
    return variants.get(provider_name, variants['default'])


# ---------------------------------------------------------------- the gateway

POLICY = {   # which providers each data class may use
    'public': {'provider-a', 'provider-b', 'self-hosted'},
    'internal': {'provider-a', 'provider-b', 'self-hosted'},
    'confidential': {'provider-a', 'self-hosted'},          # EU-region API under contract, or on-premises
}


class Gateway:
    def __init__(self, order=('provider-a', 'provider-b', 'self-hosted')):
        self.providers = {p.name: (p, a) for p, a in ((ProviderA(), AdapterA()), (ProviderB(), AdapterB()), (ProviderC(), AdapterC()))}
        self.order = list(order)
        self.usage = defaultdict(lambda: defaultdict(int))
        self.log = []

    def candidates(self, req):
        allowed = POLICY[req.data_class]
        out = []
        for name in self.order:
            p, _ = self.providers[name]
            if name not in allowed:
                continue
            if req.tools and not p.supports_tools:
                continue
            out.append(name)
        return out

    def chat(self, req):
        cands = self.candidates(req)
        if not cands:
            self.log.append((req.team, req.data_class, 'refused', 'no provider meets policy and capability'))
            raise ProviderError('no eligible provider')
        errors = []
        for name in cands:
            p, adapter = self.providers[name]
            try:
                raw = p.call(adapter.to_wire(req, render_system(req.prompt_id, name)))
            except ProviderError as e:
                errors.append(f'{name}: {e}')
                continue
            resp = adapter.from_wire(raw, p)
            self.usage[req.team][name] += resp.input_tokens + resp.output_tokens
            self.log.append((req.team, req.data_class, name, 'failover after ' + '; '.join(errors) if errors else 'primary'))
            return resp
        self.log.append((req.team, req.data_class, 'failed', '; '.join(errors)))
        raise ProviderError('all eligible providers failed: ' + '; '.join(errors))


# ---------------------------------------------------------------- conformance tests run against every adapter

ROW_TOOL = ToolSpec('count_rows', 'Count rows in a table', {'type': 'object', 'properties': {'table': {'type': 'string'}}, 'required': ['table']})


def conformance(name, gateway):
    """The same contract checks for each provider. Returns {check: passed or 'n/a'}."""
    p, adapter = gateway.providers[name]
    results = {}
    plain = ChatRequest([{'role': 'user', 'content': 'What is a gold table?'}], prompt_id='pipeline-help@v3')
    r = adapter.from_wire(p.call(adapter.to_wire(plain, render_system(plain.prompt_id, name))), p)
    results['text answer'] = bool(r.text) and r.stop == 'end' and not r.tool_calls
    results['usage reported'] = r.input_tokens > 0 and r.output_tokens > 0
    if not p.supports_tools:
        try:
            adapter.to_wire(ChatRequest([{'role': 'user', 'content': 'rows?'}], tools=[ROW_TOOL]), '')
            results['tool call'] = False
        except ValueError:
            results['tool call'] = 'n/a'
        return results
    tooled = ChatRequest([{'role': 'user', 'content': 'How many rows are in orders?'}], tools=[ROW_TOOL])
    r = adapter.from_wire(p.call(adapter.to_wire(tooled, '')), p)
    results['tool call'] = r.stop == 'tool' and r.tool_calls and r.tool_calls[0].name == 'count_rows' \
        and r.tool_calls[0].args == {'table': 'orders'}
    return results


LOCK_IN = [   # feature, used by the app, available across providers?
    ('chat messages', True, True),
    ('tool calling', True, True),
    ('structured outputs', True, True),
    ('prompt caching', True, False),
    ('provider-hosted file store', False, False),
    ('provider-specific agent runtime', False, False),
]
