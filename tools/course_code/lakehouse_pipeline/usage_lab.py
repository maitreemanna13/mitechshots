"""A small cost pipeline: daily usage exports -> silver usage -> cost per team, with corrections and a budget check.

    python usage_lab.py

Records are shaped like Databricks' system.billing.usage. Quantities, SKU names and prices are invented.
"""
import json
import os
import shutil
import tempfile

from pipeline import session

PRICES = [('EXAMPLE_JOBS_COMPUTE', 0.15), ('EXAMPLE_ALL_PURPOSE_COMPUTE', 0.55)]
BUDGET = [('payments', 60.0), ('risk', 120.0)]                # per day


def rec(record_id, day, sku, qty, team=None, job=None, rtype='ORIGINAL'):
    return {'record_id': record_id, 'usage_date': f'2026-03-0{day}', 'sku_name': sku, 'usage_quantity': qty,
            'team': team, 'job_id': job, 'record_type': rtype}


EXPORTS = {
    'usage-1.json': [rec('r1', 1, 'EXAMPLE_JOBS_COMPUTE', 400, 'payments', 'j-101'),
                     rec('r2', 1, 'EXAMPLE_ALL_PURPOSE_COMPUTE', 200, 'risk', 'j-207'),
                     rec('r3', 1, 'EXAMPLE_ALL_PURPOSE_COMPUTE', 40)],
    'usage-2.json': [rec('r3', 1, 'EXAMPLE_ALL_PURPOSE_COMPUTE', 40),                       # exported again
                     rec('r4', 2, 'EXAMPLE_JOBS_COMPUTE', 420, 'payments', 'j-101'),
                     rec('r5', 2, 'EXAMPLE_ALL_PURPOSE_COMPUTE', 320, 'risk', 'j-207'),
                     rec('r6', 1, 'EXAMPLE_JOBS_COMPUTE', -400, 'payments', 'j-101', 'RETRACTION'),
                     rec('r7', 1, 'EXAMPLE_JOBS_COMPUTE', 360, 'payments', 'j-101', 'RESTATEMENT')],
}


def main():
    root = tempfile.mkdtemp(prefix='usage_lab_').replace('\\', '/')
    spark = session('usage_lab')
    usage, landing = f'delta.`{root}/usage`', f'{root}/landing'

    def rows(sql):
        return [tuple(r) for r in spark.sql(sql).collect()]

    def load(name):
        os.makedirs(landing, exist_ok=True)
        with open(f'{landing}/{name}', 'w', encoding='utf-8') as f:
            f.writelines(json.dumps(r) + '\n' for r in EXPORTS[name])
        schema = ('record_id STRING, usage_date DATE, sku_name STRING, usage_quantity DOUBLE, team STRING, '
                  'job_id STRING, record_type STRING')
        spark.read.schema(schema).json(f'{landing}/{name}').createOrReplaceTempView('export')
        m = spark.sql(f"""MERGE INTO {usage} t USING export s ON t.record_id = s.record_id
                          WHEN NOT MATCHED THEN INSERT *""").first()
        print(f'{name}: {len(EXPORTS[name])} records read, {m.num_inserted_rows} new')

    def report():
        for d, team, c in rows("""SELECT usage_date, team, cost FROM daily_cost ORDER BY usage_date, team"""):
            print(f'  {d} {team:10s} {c:7.2f}')

    try:
        spark.sql(f"""CREATE TABLE {usage} (record_id STRING, usage_date DATE, sku_name STRING, usage_quantity DOUBLE,
                      team STRING, job_id STRING, record_type STRING) USING delta""")
        spark.sql(f"CREATE TEMP VIEW prices AS SELECT * FROM VALUES {', '.join(map(str, PRICES))} AS p(sku_name, price)")
        spark.sql(f"CREATE TEMP VIEW budget AS SELECT * FROM VALUES {', '.join(map(str, BUDGET))} AS b(team, limit_day)")
        spark.sql(f"""CREATE TEMP VIEW daily_cost AS
                      SELECT usage_date, coalesce(team, '(no team)') AS team, sum(usage_quantity * price) AS cost
                      FROM {usage} JOIN prices USING (sku_name) GROUP BY 1, 2""")
        print('== 1. First export ==')
        load('usage-1.json')
        report()
        print('\n== 2. Second export: one record repeated, day 1 corrected ==')
        load('usage-2.json')
        load('usage-2.json')
        report()
        print('\n== 3. Days over budget, and the jobs behind them ==')
        for d, team, cost, limit in rows("""SELECT c.usage_date, c.team, c.cost, b.limit_day FROM daily_cost c
                JOIN budget b USING (team) WHERE c.cost > b.limit_day ORDER BY c.usage_date"""):
            print(f'  {d} {team}: {cost:.2f} against a budget of {limit:.2f}')
            for job, sku, jc in rows(f"""SELECT job_id, sku_name, sum(usage_quantity * price) FROM {usage}
                    JOIN prices USING (sku_name) WHERE usage_date = DATE'{d}' AND team = '{team}' GROUP BY 1, 2"""):
                print(f'    {job} on {sku}: {jc:.2f}')
    finally:
        spark.stop()
        shutil.rmtree(root, ignore_errors=True)


if __name__ == '__main__':
    main()
