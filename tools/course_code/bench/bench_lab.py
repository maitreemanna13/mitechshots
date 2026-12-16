"""Module 12 lab: benchmark the new platform against legacy the fair way, and see how unfair methods mislead."""
import bench as B


def main():
    t = B.runs()
    s = B.summary(t)
    print(f'1. Per query: 1 cold run + {B.WARM_RUNS} warm runs per platform (seconds; speed-up = legacy p50 / new p50)')
    print('   query                  runs/day   legacy p50    new cold    new p50    new p95   speed-up')
    for name, freq, *_ in B.QUERIES:
        lc, lp50, _ = s[(name, 'legacy')]
        nc, np50, np95 = s[(name, 'new')]
        print(f'   {name:<22} {freq:>8,} {lp50:>12.2f} {nc:>11.2f} {np50:>10.2f} {np95:>10.2f} {lp50 / np50:>9.2f}x')

    print('\n2. Single cold run instead of warm runs (the "quick test")')
    for name, *_ in B.QUERIES:
        cold = t[(name, 'legacy')][0] / t[(name, 'new')][0]
        warm = s[(name, 'legacy')][1] / s[(name, 'new')][1]
        if (cold < 1) != (warm < 1) or abs(cold - warm) / warm > 0.4:
            print(f'   {name:<22} cold says {cold:.2f}x, warm says {warm:.2f}x')

    lh, nh = B.weighted_hours(t, 'legacy'), B.weighted_hours(t, 'new')
    lo, hi = B.bootstrap(t)
    print('\n3. Averages that mislead, and the workload view')
    print(f'   mean of per-query speed-ups (unweighted): {B.mean_of_speedups(t):.2f}x')
    print(f'   daily workload: legacy {lh:.2f} h, new {nh:.2f} h -> weighted speed-up {lh / nh:.2f}x')
    slower = [q for q in B.QUERIES if q[3] < 1]
    sec = {p: sum(q[1] * B.pct(t[(q[0], p)][1:], 50) for q in slower) for p in ('legacy', 'new')}
    print(f'   the {len(slower)} slower queries ({", ".join(q[0] for q in slower)}): legacy {sec["legacy"]:,.0f} s/day, '
          f'new {sec["new"]:,.0f} s/day = {sec["new"] / 3600 / nh:.0%} of the new workload')
    print(f'   95% bootstrap interval for the weighted speed-up: {lo:.2f}x to {hi:.2f}x')

    print('\n4. Interactive SLAs on the new platform (warm p95)')
    fails = B.sla_failures(t)
    for name, p95, sla in fails:
        print(f'   FAIL {name:<20} p95 {p95:.2f} s > SLA {sla:.1f} s')
    print(f'   {len(fails)} of {sum(1 for q in B.QUERIES if q[4] is not None)} interactive queries miss their SLA')


if __name__ == '__main__':
    main()
