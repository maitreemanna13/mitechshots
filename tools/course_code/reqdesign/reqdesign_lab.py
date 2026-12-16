from requirements import REQUIREMENTS, decisions, problems, trace

print('== 1. Is each requirement designable? ==')
for r in REQUIREMENTS:
    p = problems(r)
    target = f"{r['target']} {r['unit']}" if r['target'] is not None else '-'
    print(f"{r['id']} {r['text']:<42} {target:<14} {'OK' if not p else 'FIX: ' + '; '.join(p)}")

print('\n== 2. Decisions derived by explicit rules ==')
for rid, decision, why in decisions(REQUIREMENTS):
    print(f'{rid}: {decision:<46} because {why}')

print('\n== 3. Traceability: does every requirement land on a component? ==')
components = {
    'event log + stream processor': ['R1', 'R2'],
    'warehouse batch loads': ['R1', 'R3'],
    'archive tier': ['R4'],
    'masking policies': ['R5'],
    'multi-zone API': ['R6'],
    'graph database': [],
}
unmet, orphans = trace(REQUIREMENTS, components)
print(f'requirements with no component: {unmet}')
print(f'components serving no requirement: {orphans}')
print('R7 is unmet because it is not yet a requirement; R8 is unmet because nothing replicates across regions')
