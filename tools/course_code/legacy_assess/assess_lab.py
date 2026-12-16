"""Module 12 lab: assess a generated legacy warehouse from its metadata. Effort weights are assumptions."""
import assess as A


def main():
    tables, scripts = A.estate()
    s = A.summary(tables, scripts)

    print('1. Inventory')
    print(f'   {s["tables"]} tables, {s["total_gb"]:,.0f} GB; {s["scripts"]} ETL scripts')
    for schema, v in sorted(A.by_schema(tables).items()):
        print(f'   {schema:<10} {v["tables"]:>3} tables {v["gb"]:>8,.0f} GB  read in the last 10 days: {v["hot_gb"]:>7,.0f} GB')

    print('\n2. Usage: what not to migrate')
    print(f'   {s["cold_tables"]} tables ({s["cold_gb"]:,.0f} GB, {s["cold_gb"] / s["total_gb"]:.0%} of volume) '
          f'not read for 180 days or more')
    print(f'   {s["unused_scripts"]} of {s["scripts"]} scripts did not run last month')
    read = {t for sc in scripts if sc['runs_per_month'] for t in sc['reads']}
    written = {sc['writes'] for sc in scripts if sc['runs_per_month']}
    cold_names = {t['name'] for t in tables if A.classify_table(t) != 'migrate'}
    write_only = sorted((written - read) & cold_names)
    print(f'   {len(write_only)} tables are still loaded every month but nobody has read them in 180 days: '
          f'{", ".join(write_only[:4])}{" ..." if len(write_only) > 4 else ""}')

    print('\n3. Dialect features found in the ETL SQL')
    for f, n in sorted(s['features'].items(), key=lambda x: -A.FEATURES[x[0]][1] * x[1]):
        _, hours, advice = A.FEATURES[f]
        print(f'   {f:<15} {n:>3} uses x {hours:>4} h  -> {advice}')

    print('\n4. Conversion effort (2 h base per script plus feature weights)')
    print(f'   all scripts: {s["effort_all"]:,.0f} h; only scripts that ran last month: {s["effort_live"]:,.0f} h '
          f'({1 - s["effort_live"] / s["effort_all"]:.0%} less)')
    top10 = sorted(scripts, key=A.script_effort, reverse=True)[:10]
    print(f'   of the 10 hardest scripts, {sum(sc["runs_per_month"] == 0 for sc in top10)} did not run last month')
    live = sorted((sc for sc in scripts if sc['runs_per_month']), key=A.script_effort, reverse=True)[:3]
    for sc in live:
        print(f'   hardest live: {sc["name"]} {A.script_effort(sc):.1f} h, runs {sc["runs_per_month"]}/month, '
              f'features {A.features(sc["sql"])}')


if __name__ == '__main__':
    main()
