from anomalies import ANOMALIES
from engine import LEVELS

print('== Which anomalies each isolation level allows ==')
print(f"{'':<22}" + ''.join(f'{lvl:<19}' for lvl in LEVELS))
for name, fn in ANOMALIES:
    cells = []
    for lvl in LEVELS:
        bad, note = fn(lvl)
        cells.append('ANOMALY' if bad else 'aborted T2' if 'aborted' in note else 'dirty read*' if 'dirty' in note else 'prevented')
    print(f'{name:<22}' + ''.join(f'{c:<19}' for c in cells))
print('* not write skew, but only because T2 read uncommitted data: a different anomaly')

print('\n== What happened, by level ==')
for name, fn in ANOMALIES:
    print(name)
    for lvl in LEVELS:
        print(f'  {lvl:<18} {fn(lvl)[1]}')
