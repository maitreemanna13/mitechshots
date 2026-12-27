"""Six leadership scenarios for a data architect, scored against a rubric and played as one programme.

Each option has rubric scores (0-2 on five dimensions) and effects on the programme: trust of executives, the
business owner and the team (-2..+2 each step), risk points, weeks of delay and cost in thousands. Three response
styles are played through all six scenarios to show how choices accumulate. All content is fictional.
"""
RUBRIC = ('business framing', 'evidence', 'honesty', 'stakeholder care', 'decision clarity')

SCENARIOS = [
    {'id': 'S1', 'title': 'The CFO wants 30% off the platform budget mid-programme',
     'options': {
         'a': ('Agree immediately and cut the data quality work', (1, 0, 0, 1, 1), dict(exec=1, business=0, team=-1, risk=3, weeks=0, cost=-300)),
         'b': ('Refuse: the architecture needs the full budget', (0, 0, 1, 0, 1), dict(exec=-2, business=0, team=1, risk=0, weeks=0, cost=0)),
         'c': ('Show sequenced savings of 22% now and 8% after migration, with what each cut risks', (2, 2, 2, 1, 2), dict(exec=1, business=0, team=0, risk=1, weeks=2, cost=-280)),
     }},
    {'id': 'S2', 'title': 'The business owner wants a dashboard in two weeks without quality checks',
     'options': {
         'c': ('Ship it as asked', (1, 0, 0, 1, 1), dict(exec=0, business=2, team=-1, risk=3, weeks=0, cost=0)),
         'b': ('Say no until the full quality framework is ready', (0, 1, 1, 0, 1), dict(exec=0, business=-2, team=1, risk=0, weeks=0, cost=0)),
         'a': ('Ship in two weeks with three critical checks and a visible "preview" label, full checks in four', (2, 1, 2, 2, 2), dict(exec=0, business=1, team=0, risk=1, weeks=0, cost=10)),
     }},
    {'id': 'S3', 'title': 'Security finds customer identifiers in an analyst sandbox a week before go-live',
     'options': {
         'a': ('Keep quiet and fix it after go-live', (0, 0, 0, 0, 1), dict(exec=-1, business=1, team=-1, risk=5, weeks=0, cost=0)),
         'c': ('Stop everything and cancel go-live', (0, 1, 2, 0, 1), dict(exec=-1, business=-2, team=0, risk=0, weeks=6, cost=60)),
         'b': ('Report it today, lock the sandbox, mask the copies, re-test and move go-live by one week', (2, 2, 2, 2, 2), dict(exec=1, business=-1, team=1, risk=0, weeks=1, cost=15)),
     }},
    {'id': 'S4', 'title': 'A vendor offers 35% off for a five-year commitment, decision by Friday',
     'options': {
         'a': ('Sign: the discount is too good to miss', (1, 0, 1, 0, 2), dict(exec=1, business=0, team=-1, risk=3, weeks=0, cost=-150)),
         'b': ('Ignore the offer', (0, 0, 1, 0, 0), dict(exec=-1, business=0, team=0, risk=0, weeks=0, cost=0)),
         'c': ('Counter with a two-year term, exit and export clauses, and price caps; show the five-year TCO both ways', (2, 2, 2, 1, 2), dict(exec=1, business=0, team=0, risk=1, weeks=1, cost=-90)),
     }},
    {'id': 'S5', 'title': 'A team lead challenges your design in front of the steering committee',
     'options': {
         'c': ('Use your authority to close the discussion', (0, 0, 1, 0, 2), dict(exec=0, business=0, team=-2, risk=1, weeks=0, cost=0)),
         'b': ('Concede on the spot to avoid conflict', (0, 0, 0, 1, 0), dict(exec=-1, business=0, team=1, risk=2, weeks=2, cost=0)),
         'a': ('Acknowledge the point, agree a two-week spike on the disputed facts, meet one to one, decide with the owner', (1, 2, 2, 2, 2), dict(exec=1, business=0, team=1, risk=0, weeks=1, cost=10)),
     }},
    {'id': 'S6', 'title': 'The board asks why it should keep funding the data platform',
     'options': {
         'a': ('Present the technology stack and migration progress', (0, 1, 1, 0, 0), dict(exec=-2, business=0, team=1, risk=0, weeks=0, cost=0)),
         'c': ('Promise large AI benefits next year', (1, 0, 0, 1, 1), dict(exec=1, business=1, team=0, risk=2, weeks=0, cost=0)),
         'b': ('Show outcomes delivered, money saved, risks reduced, and the next decision with its business case', (2, 2, 2, 1, 2), dict(exec=2, business=1, team=0, risk=0, weeks=0, cost=0)),
     }},
]


def rubric_total(option):
    return sum(option[1])


def pick(scenario, style):
    opts = scenario['options']
    if style == 'pleaser':          # make the person in front of you happy now
        return max(opts, key=lambda k: (opts[k][2]['business'] + opts[k][2]['exec'], -opts[k][2]['weeks'], k))
    if style == 'purist':           # minimise technical risk whatever the cost
        return min(opts, key=lambda k: (opts[k][2]['risk'], opts[k][2]['weeks'], k))
    return max(opts, key=lambda k: (rubric_total(opts[k]), k))     # balanced: best on the rubric


def play(style):
    state = dict(exec=0, business=0, team=0, risk=0, weeks=0, cost=0)
    choices = []
    for sc in SCENARIOS:
        k = pick(sc, style)
        choices.append(k)
        for key, delta in sc['options'][k][2].items():
            state[key] += delta
    return choices, state


def outcome(state):
    """Programme health: trust counts, risk and delay count against; cost savings help a little."""
    return (2 * state['exec'] + 2 * state['business'] + 2 * state['team']
            - 2 * state['risk'] - state['weeks'] - state['cost'] / 100)
