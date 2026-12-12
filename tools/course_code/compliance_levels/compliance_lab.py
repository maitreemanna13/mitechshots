from contracts import CONTRACTS, level, may_go_live, open_points
from evidence import build, measure

con = build()
print('== 1. The level, from measured features ==')
for p, (agreed, _) in CONTRACTS.items():
    print(f'{p:<10} {level(agreed, measure(con, p))}')

print('\n== 2. Open points, and who may go live ==')
for day in (20, 45):
    for p in CONTRACTS:
        built = measure(con, p)
        print(f"day {day} {p}: {'go' if may_go_live(p, built, day) else 'stop'}")
        for feature, problem, status in open_points(p, built, day):
            print(f'    {feature}: {problem}, {status}')

print('\n== 3. What the projects said about themselves ==')
claims = {'liquidity': set(), 'credit': {'lineage'}, 'campaign': {'retention'}}   # points they reported
for p in CONTRACTS:
    found = {f for f, _, _ in open_points(p, measure(con, p), 20)}
    print(f"{p:<10} reported {len(claims[p])}, measured {len(found)}, not reported: {', '.join(sorted(found - claims[p])) or 'none'}")

print('\n== 4. The six levels on a small example ==')
agreed = {'a', 'b'}
for built in ({'x': True}, {'a': True, 'x': True}, {'a': True}, {'a': True, 'b': True, 'x': True}, {'a': True, 'b': True}, {'a': True, 'b': False}):
    print(f"{', '.join(f if ok else f + ' (wrong)' for f, ok in built.items()):<18} {level(agreed, built)}")
