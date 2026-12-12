"""A roadmap calculated from effort, order and people. One team does one item at a time."""

ITEMS = {  # item -> (team, weeks, what must be finished before, the gaps it closes)
    'start keeping history': ('platform', 2, [], ['status history', 'balance history']),
    'repair customer keys': ('accounts', 6, [], ['empty customer keys']),
    'repair account keys': ('accounts', 3, [], ['repeated account keys']),
    'new account model': ('platform', 5, ['start keeping history'], ['balance type']),
    'risk class feed': ('risk', 4, ['new account model'], ['risk class missing']),
    'liquidity report': ('platform', 4, ['new account model', 'repair account keys'], []),
    'credit report': ('platform', 5, ['risk class feed', 'repair customer keys'], []),
}


def schedule(items=ITEMS, one_at_a_time=True, delay=None):
    """{item: (start, end)} in weeks. Among items that can start, the one listed first goes first."""
    delay, plan, team_free = delay or {}, {}, {}
    while len(plan) < len(items):
        ready = [i for i, (_, _, before, _) in items.items() if i not in plan and all(b in plan for b in before)]
        if not ready:
            raise ValueError('the items wait for each other')

        def earliest(item):
            team, _, before, _ = items[item]
            return max([plan[b][1] for b in before] + [team_free.get(team, 0) if one_at_a_time else 0], default=0)
        item = min(ready, key=lambda i: (earliest(i), list(items).index(i)))
        start = earliest(item)
        end = start + items[item][1] + delay.get(item, 0)
        plan[item], team_free[items[item][0]] = (start, end), end
    return plan


def history_available(plan, weeks_needed):
    """History cannot be loaded later. The clock starts when it is first kept."""
    return plan['start keeping history'][1] + weeks_needed


def transitions(plan, milestones):
    """What is finished at each milestone, so that each state can be described and run."""
    return [(week, [i for i, (_, end) in sorted(plan.items(), key=lambda x: x[1][1]) if end <= week]) for week in milestones]
