"""Module 13 lab: DMBOK maturity gaps and governance operating models."""
import gov as G


def main():
    print(f'1. DMBOK maturity across {len(G.UNITS)} units (1-5; target {G.TARGET})')
    for a, (mean, low) in G.area_scores().items():
        flag = '  <- critical' if a in G.CRITICAL and low < G.TARGET else ''
        print(f'   {a:<24} mean {mean:.2f}  lowest {low}{flag}')

    print('\n2. Gaps to close, critical areas first')
    for a, mean, low, gap in G.gaps():
        units = [u for u, s in G.UNITS.items() if s[G.AREAS.index(a)] < G.TARGET]
        print(f'   {a:<24} gap {gap}  below target: {", ".join(units)}')

    total = sum(G.DOMAINS.values())
    print(f'\n3. Operating models for {total} decisions a month ({G.CROSS_DOMAIN_SHARE:.0%} cross-domain)')
    for name in ('centralised', 'federated', 'hybrid'):
        mean, (where, worst), conflicts = G.model(name)
        print(f'   {name:<12} mean wait {mean:5.2f} days  worst queue {where} {worst:5.2f} days  '
              f'conflicting standards risk: {conflicts}')

    print('\n4. Growth: 30% more decisions next year')
    for d in G.DOMAINS:
        G.DOMAINS[d] = round(G.DOMAINS[d] * 1.3)
    for name in ('centralised', 'federated', 'hybrid'):
        mean, (where, worst), _ = G.model(name)
        w = 'overloaded' if worst == float('inf') else f'{worst:5.2f} days'
        print(f'   {name:<12} worst queue {where}: {w}')


if __name__ == '__main__':
    main()
