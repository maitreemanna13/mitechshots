"""Lab: find skill gaps in a team, plan mentoring pairs, and compare growth approaches."""
import mentor as M

print(f'1. Skills matrix (0 none, 1 aware, 2 with help, 3 independent, 4 can teach); target {M.TARGET} people at 3+')
SHORT = ['spark', 'modelling', 'streaming', 'orchestr.', 'quality', 'security', 'cost']
print('   ' + f"{'':<7}" + ''.join(f'{s:>11}' for s in SHORT))
for p, (levels, interests) in M.TEAM.items():
    print(f'   {p:<7}' + ''.join(f'{x:>11}' for x in levels))
cov = M.coverage()
print('   ' + f"{'3+':<7}" + ''.join(f'{cov[s]:>11}' for s in M.SKILLS))

print('\n2. Gaps (people still needed at level 3+)')
for s, need in M.gaps().items():
    print(f'   {s:<18}{need}')

plan = M.pairs()
print(f'\n3. Mentoring plan (internal mentors at level 4, at most {M.MAX_MENTEES} mentees each)')
for skill, mentor, mentee in plan:
    why = 'interested' if skill in M.TEAM[mentee][1] else 'closest to level 3'
    print(f'   {skill:<18}{mentor} -> {mentee} (now {M.level(mentee, skill)}, {why})')

print('\n4. Two quarters later (one seeded run, then the average of 500 runs)')
before = len(M.gaps())
for approach in M.GROWTH:
    after = M.gaps(M.simulate(plan, approach))
    print(f'   {approach:<26}gaps left {len(after)} of {before}: {", ".join(after) or "none"}; '
          f'average gaps closed {M.expected_runs(plan, approach):.1f}')
