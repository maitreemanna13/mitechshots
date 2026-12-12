"""Run the orders pipeline as a nightly job: run log, retries, a failure at the worst moment, and a quality gate.

    python nightly_lab.py
"""
import shutil
import tempfile

from orders import FILES, order
from pipeline import Pipeline, land, session


class GateFailed(Exception):
    pass


class Job:
    """Runs steps in order, retries each, and records every attempt in a Delta table."""

    def __init__(self, p):
        self.p = p
        p.spark.sql(f"""CREATE TABLE IF NOT EXISTS {p.t('run_log')} (run STRING, step STRING, attempt INT,
                        status STRING, detail STRING) USING delta""")

    def log(self, run, step, attempt, status, detail):
        detail = str(detail).replace("'", '')
        self.p.spark.sql(f"INSERT INTO {self.p.t('run_log')} VALUES "
                         f"('{run}', '{step}', {attempt}, '{status}', '{detail}')")
        print(f'  {step:12s} attempt {attempt}: {status:9s} {detail}')

    def run(self, run, steps, retries=1):
        print(f'-- {run} --')
        for name, fn in steps:
            for attempt in range(1, retries + 2):
                try:
                    self.log(run, name, attempt, 'succeeded', fn())
                    break
                except GateFailed as exc:                    # bad data: a retry cannot help
                    self.log(run, name, attempt, 'failed', exc)
                    return False
                except Exception as exc:                     # noqa: BLE001 - any other error may be transient
                    self.log(run, name, attempt, 'failed', type(exc).__name__)
            else:
                return False
        return True


def steps(p, max_bad_share=0.25):
    def silver():
        p.build_silver()
        return f'{p.count("silver")} orders, {p.count("quarantine")} quarantined in total'

    def gate():
        """Stops publication when too many of the newest file's lines are bad."""
        f, n = p.rows(f"SELECT source_file, count(*) FROM {p.t('bronze')} GROUP BY 1 ORDER BY 1 DESC LIMIT 1")[0]
        bad = p.rows(f"SELECT count(*) FROM {p.t('quarantine')} WHERE source_file = '{f}'")[0][0]
        if bad / n > max_bad_share:
            raise GateFailed(f'{bad} of {n} lines in {f} are bad')
        return f'{bad} of {n} lines in {f} are bad'

    return [('ingest', lambda: f'{p.ingest()} lines'), ('silver', silver), ('quality_gate', gate),
            ('gold', lambda: f'days replaced: {p.build_gold()}')]


def gold(p):
    for d, c, n, r in p.rows(f"SELECT * FROM {p.t('gold')} ORDER BY order_date, country"):
        print(f'    {d} {c}: {n} orders, {r:.2f}')


def main():
    root = tempfile.mkdtemp(prefix='nightly_lab_')
    spark = session('nightly_lab')
    try:
        p = Pipeline(spark, root)
        job = Job(p)
        land(root, 'orders-0301.json', FILES['orders-0301.json'])
        job.run('night 1', steps(p))
        gold(p)

        print('\nNight 2: silver dies after its MERGE has committed, before the stream records the batch')
        land(root, 'orders-0302.json', FILES['orders-0302.json'][:2])
        crashes = iter([True])

        def crash_once():
            if next(crashes, False):
                raise RuntimeError('worker lost')
        p.silver_hook = crash_once
        job.run('night 2', steps(p))
        gold(p)
        ops = [r.operation for r in spark.sql(f"DESCRIBE HISTORY {p.t('silver')}").orderBy('version').collect()]
        print(f'    silver commits: {ops}')

        print('\nNight 3: half of the file is bad, so gold keeps the last good numbers')
        land(root, 'orders-0303.json', [order(6, 'c4', 'GB', 60.0, 3, 301), order(7, 'c5', 'GB', 'n/a', 3, 302)])
        ok = job.run('night 3', steps(p))
        print(f'    published: {ok}; newest day in gold: {p.rows("SELECT max(order_date) FROM " + p.t("gold"))[0][0]}')

        print('\nNight 3, after the producer resends order 7 in a clean file')
        land(root, 'orders-0303b.json', [order(7, 'c5', 'GB', 70.0, 3, 303)])
        job.run('night 3 rerun', steps(p))
        gold(p)

        print('\nWhat the run log answers: which steps needed more than one attempt or failed?')
        for row in p.rows(f"""SELECT run, step, max(attempt), max_by(status, attempt) FROM {p.t('run_log')}
                              GROUP BY run, step HAVING max(attempt) > 1 OR max_by(status, attempt) = 'failed'
                              ORDER BY run, step"""):
            print(f'  {row[0]}, {row[1]}: {row[2]} attempt(s), final status {row[3]}')
        print(f"reconciled: {p.reconcile()['silver matches bronze'] and p.reconcile()['gold matches silver']}")
    finally:
        spark.stop()
        shutil.rmtree(root, ignore_errors=True)


if __name__ == '__main__':
    main()
