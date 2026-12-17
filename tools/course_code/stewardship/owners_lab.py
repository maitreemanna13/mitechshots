"""Module 13 lab: check an ownership register and rebalance stewards."""
import owners as O


def main():
    print(f'1. Register: {len(O.REGISTER)} datasets, {sum(1 for _, (_, l) in O.PEOPLE.items() if l)} people employed')
    f = O.findings()
    print(f'\n2. Findings ({len(f)}; severity 1 is most serious)')
    for sev, name, issue in f:
        print(f'   [{sev}] {name:<16} {issue}')
    by_sev = {s: sum(1 for x in f if x[0] == s) for s in (1, 2, 3)}
    print(f'   severity 1: {by_sev[1]}, severity 2: {by_sev[2]}, severity 3: {by_sev[3]}')

    print(f'\n3. Weighted steward load (critical 3, high 2, standard 1; limit {O.MAX_LOAD})')
    for p, l in sorted(O.loads().items(), key=lambda kv: -kv[1]):
        if l:
            print(f'   {p:<6} {l:>3}{"  over limit" if l > O.MAX_LOAD else ""}')

    new, moves = O.rebalance()
    print('\n4. Rebalance within domains (owners cannot steward their own data)')
    for name, old, to in moves:
        print(f'   {name:<16} {old} -> {to or "NO CANDIDATE: escalate to domain owner"}')
    print('   loads after:', ', '.join(f'{p} {l}' for p, l in sorted(O.loads(new).items(), key=lambda kv: -kv[1]) if l))
    left = [x for x in O.findings(new) if x[0] == 1]
    print(f'\n5. Severity-1 findings left after rebalancing: {len(left)} (owners must be appointed, not rebalanced)')
    for sev, name, issue in left:
        print(f'   {name:<16} {issue}')

    O.PEOPLE['kai'] = ('retail', True)
    new, moves = O.rebalance()
    unplaced = [m for m in moves if m[2] is None]
    print(f'\n6. Hire one retail steward (kai) and rebalance again: {len(moves)} moves, {len(unplaced)} unplaced')
    for name, old, to in moves:
        print(f'   {name:<16} {old} -> {to}')
    print('   loads after:', ', '.join(f'{p} {l}' for p, l in sorted(O.loads(new).items(), key=lambda kv: -kv[1]) if l))


if __name__ == '__main__':
    main()
