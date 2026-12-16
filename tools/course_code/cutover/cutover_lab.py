"""Module 12 lab: three cutover runbooks against a four-hour window, with failures and rollback."""
import runbook as R


def main():
    print(f'Maintenance window: {R.clock(0)} to {R.clock(R.WINDOW_MINUTES)} ({R.WINDOW_MINUTES} minutes)\n')
    print('1. Go/no-go per strategy: downtime plus worst-case rollback must fit the window')
    for name, steps in R.STRATEGIES.items():
        down, worst, finish, ok = R.go_no_go(steps)
        print(f'   {name:<25} downtime {down:>3} min, worst rollback {worst:>3} min, '
              f'done by {R.clock(finish)} -> {"GO" if ok else "NO-GO"}')

    steps = R.STRATEGIES['CDC, short freeze']
    print('\n2. Runbook for "CDC, short freeze"')
    for name, (start, end) in R.schedule(steps).items():
        print(f'   {R.clock(start)}-{R.clock(end)[4:]}  {name}')

    print('\n3. Failure injected at each step: time to roll back and when users are back on legacy')
    s = R.schedule(steps)
    for name, *_ in steps:
        rb = R.rollback(steps, name)
        print(f'   fails at {name:<20} rollback {rb:>2} min, users back by {R.clock(s[name][1] + rb)}')

    print('\n4. A defect found after go-live: rolling back once users have written to the new platform')
    for hours in (2, 48):
        for rev in (True, False):
            lost = R.after_go_live(hours, rev)
            print(f'   after {hours:>2} h, reverse CDC {"on " if rev else "off"}: '
                  f'{lost:>6,} writes to re-key or lose')


if __name__ == '__main__':
    main()
