"""Module 13 lab: column-level lineage from SQL, OpenLineage-style events and impact analysis."""
import json

import lineage as L


def main():
    events = [L.event(j) for j in L.JOBS]
    print(f'1. Parsed {len(events)} jobs into OpenLineage-style events. Example (mart_exposure, exposure_gbp):')
    ev = next(e for e in events if e['job']['name'] == 'mart_exposure')
    print('   ' + json.dumps(ev['outputs'][0]['facets']['columnLineage']['fields']['exposure_gbp']))
    print('   indirect:', ', '.join(f'{f["name"]}.{f["field"]} ({f["transformations"][0]["subtype"]})'
                                  for f in ev['outputs'][0]['facets']['columnLineage']['dataset']))

    up, down = L.graph(events)
    target = ('reg.large_exposures', 'total_exposure')
    sources = sorted(n for n in L.walk(up, target) if n not in up)
    print(f'\n2. Upstream of {target[0]}.{target[1]}: {len(L.walk(up, target))} columns, sources:')
    for t, c in sources:
        print(f'   {t}.{c}')

    change = ('core.accounts', 'undrawn')
    col_impact = L.walk(down, change)
    tab_impact = L.table_level_impact(events, change[0])
    print(f'\n3. Impact of changing {change[0]}.{change[1]}')
    print(f'   column-level: {len(col_impact)} columns: ' + ', '.join(f'{t}.{c}' for t, c in sorted(col_impact)))
    print(f'   table-level:  {len(tab_impact)} columns flagged (every column of every downstream table)')

    change = ('core.customers', 'country')
    print(f'\n4. Impact of changing {change[0]}.{change[1]}: ' + ', '.join(f'{t}.{c}' for t, c in sorted(L.walk(down, change))))
    reports = sorted({t for t, _ in L.walk(down, change) if t.startswith(('reg.', 'rpt.'))})
    print(f'   reports affected: {", ".join(reports)}')

    dead = L.dead_ends(events)
    print(f'\n5. Tables written but never read (and not reports): {", ".join(dead)}')
    print('   card exposures are loaded but never reach the mart, so large exposures omit card limits')

if __name__ == '__main__':
    main()
