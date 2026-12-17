"""Lab: trunk-based against long-lived branches, a merge conflict, a hotfix and a revert, with real git."""
import gitflow as G


def main():
    o = G.run()
    print('1. Trunk-based: three small branches, each merged within hours')
    for feat, age in o['trunk']['ages']:
        print(f'   {feat:<12} lived {age:.0f} h')
    print(f'   main has {o["trunk"]["commits"]} commits; branches left: {o["trunk"]["branches"]}')
    print('   final model:')
    for line in o['trunk']['final'].splitlines():
        print(f'      {line}')

    ahead, behind = o['long']['ahead_behind']
    print('\n2. Long-lived feature branch after two weeks')
    print(f'   feature/route-cost is {ahead} commits ahead of main and {behind} behind')
    code, files, markers, line = o['conflict']
    print(f'   merging main into it: exit {code}, conflicts in {files}, {markers} conflict block')
    print(f'   resolved by hand to: {line}')

    picked, exists = o['hotfix']
    print('\n3. Hotfix on main carried to develop with cherry-pick -x')
    print(f'   develop has the fix: {exists}; commit records its origin: {picked}')

    same, added, described = o['revert']
    print('\n4. Bad commit on main undone with revert, then tagged')
    print(f'   model restored: {same}; commits added by revert: {added}; git describe: {described}')
    print('   last commits on main:')
    for s in o['log']:
        print(f'      {s}')


if __name__ == '__main__':
    main()
