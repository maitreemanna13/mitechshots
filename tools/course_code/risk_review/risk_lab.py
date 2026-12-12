"""Prepare an architecture review from evidence: changes, risks and debt.

    python risk_lab.py
"""
from risk import CHANGES, assess, compare, debt, impact, route


def main():
    print('== 1. Which proposals need people to review them? ==')
    for name, (table, before, after) in CHANGES.items():
        changes = compare(before, after)
        affected = impact(table, changes)
        print(f'{name}: {route(changes, affected)}')
        for c, what, breaks in changes:
            print(f"    {table}.{c} {what}: {'breaking' if breaks else 'compatible'}")
        if affected:
            print(f"    affects {', '.join(affected)}")

    print('\n== 2. Risks: expected loss a year, thousands of pounds ==')
    for name, before, after, control, cost, saved, worth in assess():
        print(f'{name}: {before} now, {after} after control')
        print(f"    {control}: costs {cost}, saves {saved} -> {'worth it' if worth else 'not on expected loss alone'}")

    print('\n== 3. Technical debt: what it costs and when a fix pays back ==')
    for item, monthly, fix, months in debt():
        print(f"{item:28s} {monthly:4.1f} h lost a month, {fix} h to fix, "
              f"{'no incident yet: judge as a risk' if months is None else f'pays back in {months} months'}")


if __name__ == '__main__':
    main()
