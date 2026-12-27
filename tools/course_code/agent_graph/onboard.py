"""A table-onboarding agent as a state graph: profile, propose a schema, validate, ask for approval, create, register.

The proposer is a stand-in for a model: it returns scripted proposals so the lab is deterministic.
External side effects (create table, register in the catalog) are counted so repeats are visible.
"""
from minigraph import END, START, Interrupt, MemorySaver, StateGraph, append

SAMPLE = [{'meter_id': 'M-1001', 'read_ts': '2026-11-01T00:00:00', 'kwh': '12.40'},
          {'meter_id': 'M-1002', 'read_ts': '2026-11-01T00:00:00', 'kwh': '9.05'}]

GOOD = {'meter_id': 'STRING', 'read_ts': 'TIMESTAMP', 'kwh': 'DECIMAL(10,2)'}
BAD = {'meter_id': 'STRING', 'read_ts': 'STRING', 'kwh': 'DOUBLE'}


class World:
    """External systems the agent touches."""

    def __init__(self, fail_register=0):
        self.tables, self.catalog, self.calls = [], [], {'create': 0, 'register': 0}
        self.fail_register = fail_register

    def create(self, name, schema):
        self.calls['create'] += 1
        self.tables.append(name)

    def register(self, name):
        self.calls['register'] += 1
        if self.fail_register:
            self.fail_register -= 1
            raise ConnectionError('catalog API timeout')
        self.catalog.append(name)


def build(world, proposals, approver=None, saver=None, limit=25):
    """proposals: list of schemas the stand-in model returns in order. approver: None means ask a person."""
    script = list(proposals)

    def profile(s):
        cols = sorted(s['sample'][0])
        return {'columns': cols, 'log': [f"profile: {len(s['sample'])} rows, columns {', '.join(cols)}"]}

    def propose(s):
        schema = script.pop(0) if len(script) > 1 else script[0]
        return {'schema': schema, 'attempts': s.get('attempts', 0) + 1,
                'log': [f"propose #{s.get('attempts', 0) + 1}: " + ', '.join(f'{c} {t}' for c, t in schema.items())]}

    def validate(s):
        problems = []
        if s['schema'].get('read_ts') != 'TIMESTAMP':
            problems.append('read_ts must be TIMESTAMP')
        if not s['schema'].get('kwh', '').startswith('DECIMAL'):
            problems.append('kwh must be DECIMAL for billing')
        return {'problems': problems, 'log': [f"validate: {'; '.join(problems) or 'ok'}"]}

    def approve(s, resume=None):
        decision = approver(s) if approver else resume
        if decision is None:
            raise Interrupt({'table': s['table'], 'schema': s['schema']})
        return {'approved': decision == 'approve', 'log': [f'approval: {decision}']}

    def create(s):
        world.create(s['table'], s['schema'])
        return {'log': [f"create table {s['table']}"]}

    def register(s):
        world.register(s['table'])
        return {'log': [f"register {s['table']} in catalog"]}

    g = StateGraph(reducers={'log': append})
    for name, fn in (('profile', profile), ('propose', propose), ('validate', validate), ('approve', approve),
                     ('create', create), ('register', register)):
        g.add_node(name, fn)
    g.add_edge(START, 'profile')
    g.add_edge('profile', 'propose')
    g.add_edge('propose', 'validate')
    g.add_conditional_edges('validate', lambda s: 'ok' if not s['problems'] else 'retry',
                            {'ok': 'approve', 'retry': 'propose'})
    g.add_conditional_edges('approve', lambda s: 'yes' if s['approved'] else 'no', {'yes': 'create', 'no': END})
    g.add_edge('create', 'register')
    g.add_edge('register', END)
    return g.compile(checkpointer=saver, limit=limit)


def start_state(table='silver.meter_reads'):
    return {'table': table, 'sample': SAMPLE}
