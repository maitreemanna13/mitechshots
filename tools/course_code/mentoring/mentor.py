"""Skills matrix, mentoring pairs and growth simulation for a data engineering team. Standard library only.

Levels: 0 none, 1 aware, 2 can do with help, 3 independent, 4 can teach. A skill is covered when at least
TARGET people are at level 3 or more. Mentors (level 4) take at most MAX_MENTEES. Growth is simulated per quarter.
"""
import random

SKILLS = ['spark tuning', 'data modelling', 'streaming', 'orchestration', 'data quality', 'cloud security', 'cost management']
TEAM = {   # person: levels per skill in SKILLS order, and interests (skills they want to grow)
    'Ama':   ((4, 3, 1, 3, 2, 1, 1), ('streaming',)),
    'Bilal': ((2, 4, 0, 2, 3, 1, 2), ('spark tuning', 'cost management')),
    'Chloe': ((1, 2, 4, 2, 1, 2, 1), ('data modelling',)),
    'Dev':   ((2, 1, 2, 4, 2, 1, 1), ('cloud security',)),
    'Esi':   ((1, 2, 1, 1, 2, 0, 0), ('data quality', 'data modelling')),
    'Femi':  ((0, 1, 2, 2, 1, 1, 0), ('streaming', 'orchestration')),
    'Gita':  ((2, 2, 1, 2, 4, 2, 1), ('cost management',)),
    'Hugo':  ((1, 1, 0, 1, 1, 4, 1), ('spark tuning',)),
}
TARGET, MAX_MENTEES = 2, 2
EXTERNAL = {'cost management': 'FinOps practice (external)'}   # no one in the team can teach it


def level(person, skill):
    return TEAM[person][0][SKILLS.index(skill)]


def coverage(levels=None):
    levels = levels or {p: list(v[0]) for p, v in TEAM.items()}
    return {s: sum(levels[p][i] >= 3 for p in levels) for i, s in enumerate(SKILLS)}


def gaps(levels=None):
    cov = coverage(levels)
    return {s: TARGET - n for s, n in cov.items() if n < TARGET}


def pairs():
    """Greedy: for each gap skill (largest gap first), pair a level-4 mentor with the interested person closest to level 3."""
    load = {p: 0 for p in TEAM}
    plan = []
    for skill, need in sorted(gaps().items(), key=lambda kv: (-kv[1], kv[0])):
        mentors = [p for p in TEAM if level(p, skill) >= 4 and load[p] < MAX_MENTEES]
        mentor = mentors[0] if mentors else EXTERNAL.get(skill)
        if mentor is None:
            plan.append((skill, None, None))
            continue
        load.setdefault(mentor, -MAX_MENTEES * 10)          # external mentors are not capacity-limited here
        candidates = sorted((p for p in TEAM if p != mentor and level(p, skill) < 3),
                            key=lambda p: (skill not in TEAM[p][1], 3 - level(p, skill), p))
        for mentee in candidates[:need]:
            if load[mentor] >= MAX_MENTEES:
                break
            plan.append((skill, mentor, mentee))
            load[mentor] += 1
    return plan


GROWTH = {'course only': 0.2, 'mentoring + stretch task': 0.6}   # chance of +1 level per quarter


def simulate(plan, approach, quarters=2, seed=51):
    rnd = random.Random(seed)
    levels = {p: list(v[0]) for p, v in TEAM.items()}
    for _ in range(quarters):
        for skill, mentor, mentee in plan:
            if mentee is None:
                continue
            i = SKILLS.index(skill)
            if levels[mentee][i] < 4 and rnd.random() < GROWTH[approach]:
                levels[mentee][i] += 1
    return levels


def expected_runs(plan, approach, trials=500):
    """Average number of gap skills closed after two quarters across seeds."""
    closed = 0
    before = len(gaps())
    for t in range(trials):
        closed += before - len(gaps(simulate(plan, approach, seed=1000 + t)))
    return closed / trials
