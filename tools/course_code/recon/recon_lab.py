from data import AUDIT, SOURCE, faulty_target
from recon import balanced, drill, fingerprint, totals

target = faulty_target()
print('== 1. Three checks per business day ==')
print(f"{'day':<5}{'audit read/written/rejected':<30}{'balance':<9}{'count':<7}{'sum':<7}{'fingerprint'}")
caught = {'balance': 0, 'count': 0, 'sum': 0, 'fingerprint': 0}
for d in SOURCE:
    r, w, j = AUDIT[d]
    sc, ss = totals(SOURCE[d])
    tc, ts = totals(target[d])
    res = {'balance': balanced(r, w, j), 'count': sc == tc, 'sum': ss == ts,
           'fingerprint': fingerprint(SOURCE[d]) == fingerprint(target[d])}
    for k, ok in res.items():
        caught[k] += not ok
    show = {k: 'ok' if v else 'DIFF' for k, v in res.items()}
    print(f"{d:<5}{f'{r}/{w}/{j}':<30}{show['balance']:<9}{show['count']:<7}{show['sum']:<7}{show['fingerprint']}")
print('days caught:', ', '.join(f'{k} {v}' for k, v in caught.items()), 'of 4 faulty days')

print('\n== 2. Drill-down by key, only where a check differs ==')
for d in SOURCE:
    if fingerprint(SOURCE[d]) != fingerprint(target[d]):
        print(d, '; '.join(drill(SOURCE[d], target[d])))

print('\n== 3. Fingerprints do not depend on row order ==')
print('d1 forwards equals backwards:', fingerprint(SOURCE['d1']) == fingerprint(list(reversed(SOURCE['d1']))))
