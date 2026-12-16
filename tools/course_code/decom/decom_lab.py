"""Module 12 lab: how long will the migration really take, what does delay cost, and is legacy ready to go?"""
import decom as D


def main():
    likely = sum(m for _, _, m, _ in D.TASKS)
    sims = D.simulate()
    print(f'1. Schedule: {len(D.TASKS)} tasks in sequence, {len(sims):,} simulated projects')
    print(f'   sum of most-likely durations: {likely} weeks; plan with contingency: {D.PLANNED_WEEKS} weeks')
    for p in (50, 80, 90):
        print(f'   P{p}: {D.pct(sims, p):.1f} weeks')
    print(f'   chance of finishing within {likely} weeks: {D.prob_within(sims, likely):.0%}; '
          f'within {D.PLANNED_WEEKS} weeks: {D.prob_within(sims, D.PLANNED_WEEKS):.0%}')

    print('\n2. Cost until legacy is switched off (USD k; legacy + new + team)')
    for label, weeks in [('plan', D.PLANNED_WEEKS), ('P50', D.pct(sims, 50)), ('P80', D.pct(sims, 80))]:
        print(f'   {label:<5} {weeks:>5.1f} weeks: {D.project_cost(weeks):>7,.0f}')
    print(f'   each week of delay costs about {D.delay_cost_per_week():.1f}k (legacy and team keep running)')

    print('\n3. Risk register by expected cost (USD k)')
    for ev, name, p, w, c in D.register():
        print(f'   {ev:>6.1f}  {name:<42} p={p:.2f}, delay {w} weeks, direct cost {c}k')
    print(f'   total expected: {sum(r[0] for r in D.register()):,.1f}k')

    print('\n4. Decommission gate')
    ready, missing = D.gate_ready()
    for check, done in D.GATE:
        print(f'   [{"x" if done else " "}] {check}')
    print(f'   {"READY to switch off" if ready else f"NOT READY: {len(missing)} checks open"}')


if __name__ == '__main__':
    main()
