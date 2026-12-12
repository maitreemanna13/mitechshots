"""Check a schema against standards, apply the ratchet, and read maturity from evidence.

    python standards_lab.py
"""
from standards import JANUARY, JUNE, PRACTICES, RULES, TEAMS, compliance, practice_level, ratchet, violations


def show(items):
    return ', '.join(f"{r} {t}{'.' + c if c else ''}" for r, t, c in items) or 'none'


def main():
    print('== 1. The standard ==')
    for k, v in RULES.items():
        print(f'{k} {v}')
    print('\n== 2. January: the baseline ==')
    base = violations(JANUARY)
    print(f'{len(base)} problems: {show(sorted(base))}')
    print('\n== 3. June: what may be merged? ==')
    for k, v in ratchet(base, violations(JUNE)).items():
        print(f'{k:10s} {show(v)}')
    print('\n== 4. Tables that meet every rule ==')
    for name, ddl in (('January', JANUARY), ('June', JUNE)):
        good, n = compliance(ddl)
        print(f'{name:8s} {good} of {n}')
    print(f'\n== 5. Maturity: how many of {TEAMS} teams can prove the practice? ==')
    for p, n in PRACTICES.items():
        print(f'{p:32s} {n}  {practice_level(n)}')


if __name__ == '__main__':
    main()
