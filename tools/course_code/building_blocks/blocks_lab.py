from content import findings
from contract import EVENTS, REQUIREMENTS, assess, conforms
from solutions import SOLUTIONS

print('== 1. One contract, three solutions ==')
results = {name: assess(make) for name, make in SOLUTIONS.items()}
print((f"{'':<42}" + "".join(f"{s:<17}" for s in results)).rstrip())
for r in REQUIREMENTS:
    print((f"{r:<42}" + "".join(f"{'yes' if res[r] else 'NO':<17}" for res in results.values())).rstrip())
print((f"{'conforms':<42}" + "".join(f"{'yes' if conforms(res) else 'NO':<17}" for res in results.values())).rstrip())

print('\n== 2. Same contract, different inside ==')
for name, make in SOLUTIONS.items():
    s = make()
    for e in EVENTS:
        s.put(*e)
    print(f'{name}: {s.rows()} rows for {len(EVENTS)} events received')

print('\n== 3. Content that serves nobody ==')
print('\n'.join(findings()))
