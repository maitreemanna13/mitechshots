"""Ingest landing files into bronze and silver: restarts, bad lines, new fields and late corrections.

    python ingest_lab.py
"""
import shutil
import tempfile

from orders import FILES
from pipeline import Pipeline, land, session


def main():
    root = tempfile.mkdtemp(prefix='ingest_lab_')
    spark = session('ingest_lab')
    try:
        p = Pipeline(spark, root)
        names = sorted(FILES)
        print('== 1. Two files land; ingest, then run again ==')
        for n in names[:2]:
            land(root, n, FILES[n])
        print(f'first run : {p.ingest()} lines added to bronze')
        print(f'second run: {p.ingest()} lines added (the checkpoint remembers both files)')

        print('\n== 2. A third file lands ==')
        land(root, names[2], FILES[names[2]])
        print(f'third run : {p.ingest()} lines added')
        for f, n in p.rows(f"SELECT source_file, count(*) FROM {p.t('bronze')} GROUP BY 1 ORDER BY 1"):
            print(f'  {f}: {n} lines')

        print('\n== 3. Bronze to silver: bad lines go to quarantine, with the reason and the file ==')
        p.build_silver()
        for oid, c, a, d, u in p.rows(f"SELECT order_id, country, amount, order_date, updated_at "
                                      f"FROM {p.t('silver')} ORDER BY order_id"):
            print(f'  order {oid}: {c} {a:.2f} {d} updated_at {u}')
        for raw, f, why in p.rows(f"SELECT raw, source_file, reason FROM {p.t('quarantine')} ORDER BY source_file"):
            print(f'  quarantined from {f}: {why}: {raw[:46]}...')

        print('\n== 4. A producer added a field: report it instead of losing it ==')
        print(f'fields not in the silver schema: {p.unknown_fields()}')

        print('\n== 5. Is every line accounted for? ==')
        p.build_gold()
        for k, v in p.reconcile().items():
            print(f'  {k}: {v}')
    finally:
        spark.stop()
        shutil.rmtree(root, ignore_errors=True)


if __name__ == '__main__':
    main()
