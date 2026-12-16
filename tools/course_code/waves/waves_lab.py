"""Module 12 lab: discover lineage from scripts and query logs, find groups that must move together, plan waves."""
import deps as D


def show(plan, load):
    for w, (gs, gb) in enumerate(zip(plan, load), 1):
        names = '; '.join(' + '.join(g) for g in gs)
        print(f'   wave {w}: {gb:>6,} GB  {names}')


def main():
    edges = D.lineage()
    print(f'1. Lineage from {len(D.SCRIPTS)} scripts: {len(edges)} edges between {len(D.nodes(edges))} tables')
    for a, b in sorted(edges):
        print(f'   {a:<20} -> {b}')

    print('\n2. Groups that must migrate together (strongly connected components larger than one)')
    for g in D.scc(edges):
        if len(g) > 1:
            print(f'   {" + ".join(g)}: each reads the other')

    limit = 40000
    print(f'\n3. Waves in dependency order, at most {limit:,} GB each')
    plan, load = D.waves(edges, limit)
    show(plan, load)

    print('\n4. Readers from the query logs, and the wave after which each can be repointed')
    for reader, (w, tables) in D.repoint(plan).items():
        print(f'   {reader:<20} after wave {w + 1}  reads {", ".join(tables)}')

    print('\n5. Hidden contracts: outside readers of intermediate tables (scripts alone would miss them)')
    for r, t in D.hidden_contracts(edges):
        print(f'   {r:<20} reads {t}')

    print('\n6. What if the limit were 30,000 GB?')
    try:
        D.waves(edges, 30000)
    except ValueError as e:
        print(f'   {e}')


if __name__ == '__main__':
    main()
