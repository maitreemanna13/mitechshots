"""A capability heat map built from catalogue evidence, and the plan that follows from it.

    python capability_lab.py
"""
from capability import LEVELS, WORKSHOP, build, dataset_levels, heat_map, plan, unmapped, weighted_gap


def main():
    con = build()
    levels = dataset_levels(con)
    print('== 1. What the catalogue proves about each dataset ==')
    for d, level in sorted(levels.items(), key=lambda x: (-x[1], x[0])):
        print(f'{level} {LEVELS[level]:9s} {d}')

    print('\n== 2. Capability heat map (the weakest dataset sets the level) ==')
    print('capability        importance  workshop  evidence  target  held back by')
    for c, importance, level, target, gap, blockers in heat_map(levels):
        why = ', '.join(blockers) if gap else '-'
        print(f'{c:17s} {importance:10d}  {WORKSHOP[c]:8d}  {level:8d}  {target:6d}  {why}')

    print('\n== 3. Datasets that serve no capability on the map ==')
    print(', '.join(unmapped(con)))

    print(f'\n== 4. Plan: one level at a time, weighted gap {weighted_gap(levels)} to 0 ==')
    for i, (d, level, gain) in enumerate(plan(levels), 1):
        print(f'{i}. {d:20s} -> {level} {LEVELS[level]:9s} closes {gain}')


if __name__ == '__main__':
    main()
