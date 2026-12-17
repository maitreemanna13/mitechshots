"""Module 13 lab: technical, business and operational metadata in one catalogue."""
import catalog as C


def main():
    cols = C.build()
    print(f'1. Technical metadata harvested from the database: {len(cols)} columns')
    for t in sorted({t for t, _ in cols}):
        print(f'   {t:<11} ' + ', '.join(f'{c} {typ}' for (tt, c), typ in cols.items() if tt == t))

    cv = C.coverage(cols)
    print('\n2. Coverage')
    print(f'   tables with an owner      {cv["owned_tables"]}/{cv["tables"]}')
    print(f'   columns with description  {cv["described"]}/{cv["columns"]} ({cv["described"] / cv["columns"]:.0%})')
    print(f'   columns linked to a term  {cv["linked"]}/{cv["columns"]} ({cv["linked"] / cv["columns"]:.0%})')

    print('\n3. Business glossary: where is each term stored?')
    for term in C.GLOSSARY:
        where = C.term_lookup(term)
        print(f'   {term:<16} ' + (', '.join(f'{t}.{c}' for t, c in where) or '-'))

    print('\n4. Glossary problems')
    for a, b in C.conflicts():
        print(f'   conflict: "{a}" ({C.GLOSSARY[a][2]}) vs "{b}" ({C.GLOSSARY[b][2]}): different definitions')
    for t, issue in C.glossary_issues():
        print(f'   {t}: {issue}')

    print('\n5. Operational metadata: freshness against SLA')
    for t, (last, rows, sla) in C.RUNS.items():
        age = (C.NOW - last).total_seconds() / 3600
        print(f'   {t:<11} loaded {age:6.1f} h ago, {rows:>11,} rows, SLA {sla:>2} h  '
              f'{"STALE" if age > sla else "ok"}')
    s = C.stale()
    owners = ', '.join(f'{t} (owner: {C.TABLE_OWNERS.get(t, "none")})' for t, _, _ in s)
    print(f'   stale: {owners}')
    print('\n6. Search "active customer" -> ' + ', '.join(f'{t}.{c}' for t, c in C.term_lookup('Active customer'))
          + ': stale, unowned, and defined differently by corporate')


if __name__ == '__main__':
    main()
