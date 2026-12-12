"""Compare compute choices for one day of scheduled jobs, under assumptions you can change.

    python compute_lab.py

All rates and start-up times below are assumptions for illustration, not Databricks prices or measurements.
Replace them with figures from your own account and price sheet.
"""
from compute import all_purpose, per_run

RUNS = [(60 * h, 12) for h in range(0, 24, 2)] + [(9 * 60 + 15, 40), (14 * 60 + 20, 30)]   # 14 runs

RATE_ALL_PURPOSE = 1.0     # relative units per cluster-minute (assumed)
RATE_JOBS = 0.5            # jobs compute is usually priced below all-purpose (assumed ratio)
RATE_SERVERLESS = 0.8      # assumed; serverless rates include the cloud instances
START_CLASSIC = 5          # minutes to start a classic cluster (assumed)
START_POOL = 1             # minutes to start from a warm pool (assumed)
START_SERVERLESS = 0.5     # minutes (assumed)
POOL_IDLE = 2 * 24 * 60    # two idle pool instances all day: cloud instance minutes, no DBUs


def main():
    total = sum(d for _, d in RUNS)
    print(f'== {len(RUNS)} job runs, {total} minutes of work in the day ==')
    print('assumed: rates all-purpose 1.0, jobs 0.5, serverless 0.8 units/min; start-up 5 / 1 / 0.5 min\n')
    rows = [
        ('all-purpose, auto-terminate 120 min', all_purpose(RUNS, RATE_ALL_PURPOSE, 120, START_CLASSIC)),
        ('all-purpose, auto-terminate 10 min', all_purpose(RUNS, RATE_ALL_PURPOSE, 10, START_CLASSIC)),
        ('jobs compute, new cluster per run', per_run(RUNS, RATE_JOBS, START_CLASSIC)),
        ('jobs compute from a warm pool', per_run(RUNS, RATE_JOBS, START_POOL, POOL_IDLE)),
        ('serverless jobs', per_run(RUNS, RATE_SERVERLESS, START_SERVERLESS)),
    ]
    print(f'{"compute":38s} {"billed units":>12s} {"runs delayed":>13s} {"delay min":>10s} {"idle VM min":>12s}')
    for label, r in rows:
        delayed = sum(1 for d in r['delays'] if d)
        print(f'{label:38s} {r["billed_units"]:>12.1f} {delayed:>13d} {sum(r["delays"]):>10.1f} '
              f'{r["idle_instance_minutes"]:>12d}')
    ap = rows[0][1]['billed_units'] / RATE_ALL_PURPOSE
    print(f'\nall-purpose with 120 min auto-termination: billed {ap:.0f} minutes for {total} minutes of work '
          '(its last idle period runs past midnight)')


if __name__ == '__main__':
    main()
