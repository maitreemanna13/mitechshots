from coverage import DMBOK, PERSPECTIVES, QUESTIONS, grid, holes
from model import ELEMENTS, RELATIONS, affected, export, problems

print('== 1. Is the model well formed? ==')
print(problems() or 'no problems')
bad = RELATIONS + [('Serving', 'd1', 'p1', None)]
print('after adding "table serves process":', problems(relations=bad))

print('\n== 2. If it fails, which business processes suffer? ==')
for e in ('t1', 't2', 'a1'):
    hit = affected(e)
    print(f"{ELEMENTS[e][1]}: {', '.join(sorted(ELEMENTS[x][1] for x in hit if ELEMENTS[x][0] == 'BusinessProcess'))}")

print('\n== 3. The exchange format (first lines) ==')
xml = export()
print('\n'.join(xml.splitlines()[:9]))
print(xml.count('<element '), 'elements,', xml.count('<relationship '), 'relationships')

print('\n== 4. Zachman: what has been described? ==')
g = grid()
print(f"{'':<11}" + ' '.join(f'{q:<6}' for q in QUESTIONS).rstrip())
for p in PERSPECTIVES:
    print((f'{p:<11}' + ' '.join(f"{len(g[q, p]) or '-':<6}" for q in QUESTIONS)).rstrip())
print('needed for the platform decision, and empty:', holes([('where', 'architect'), ('who', 'architect'), ('what', 'architect')]))

print('\n== 5. DMBOK: areas with nothing to show ==')
print(', '.join(a for a, has in DMBOK.items() if not has))
