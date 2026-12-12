"""Publish a governed data product: pseudonymised keys, a scan for leaked identifiers, and an erasure request.

    python governed_lab.py

The salt is a constant so that the output can be checked; in production it comes from a secret store.
"""
import re
import shutil
import tempfile

from pipeline import session

CUSTOMERS = [('c1', 'Asha Rao', 'asha@example.com', 'GB'), ('c2', 'Ben Ode', 'ben@example.com', 'FR'),
             ('c3', 'Cai Lin', 'cai@example.com', 'DE')]
ORDERS = [(1, 'c1', 10.0), (2, 'c2', 20.0), (3, 'c1', 30.0), (4, 'c3', 40.0)]
EMAIL = re.compile(r'[\w.]+@[\w.]+')


def main():
    root = tempfile.mkdtemp(prefix='governed_lab_').replace('\\', '/')
    spark = session('governed_lab')

    def t(name):
        return f'delta.`{root}/{name}`'

    def rows(sql):
        return [tuple(r) for r in spark.sql(sql).collect()]

    def publish(mask_email):
        """Rebuilds the product analysts may read. Silver stays restricted to the pipeline."""
        email = "regexp_replace(c.email, '^[^@]+', '***')" if mask_email else 'c.email'
        spark.sql(f"""SELECT sha2(concat('lab-salt', c.customer), 256) AS customer_key, {email} AS contact,
                             c.country, count(*) AS orders, sum(o.amount) AS revenue
                      FROM {t('silver_orders')} o JOIN {t('silver_customers')} c USING (customer)
                      GROUP BY c.customer, c.email, c.country""").write.format('delta').mode('overwrite').save(
            f'{root}/product')

    def leaks(name):
        """Columns of a published table in which any value looks like a full email address or a customer id."""
        df = spark.read.format('delta').load(f'{root}/{name}')
        ids = {c[0] for c in CUSTOMERS}
        return sorted({k for r in df.collect() for k, v in r.asDict().items()
                       if isinstance(v, str) and (v in ids or EMAIL.fullmatch(v))})

    try:
        spark.sql(f"CREATE TABLE {t('silver_customers')} (customer STRING, name STRING, email STRING, country STRING) "
                  "USING delta")
        spark.sql(f"INSERT INTO {t('silver_customers')} VALUES {', '.join(map(str, CUSTOMERS))}")
        spark.sql(f"CREATE TABLE {t('silver_orders')} (order_id INT, customer STRING, amount DOUBLE) USING delta")
        spark.sql(f"INSERT INTO {t('silver_orders')} VALUES {', '.join(map(str, ORDERS))}")

        print('== 1. The release check finds a leak ==')
        publish(mask_email=False)
        print(f'columns with raw identifiers: {leaks("product")} -> do not grant access')
        publish(mask_email=True)
        print(f'after masking the contact column: {leaks("product")} -> safe to grant')

        print('\n== 2. What analysts see ==')
        for k, contact, c, n, r in rows(f"SELECT * FROM {t('product')} ORDER BY country"):
            print(f'  {k[:10]}... {contact} {c}: {n} orders, {r:.2f}')

        print('\n== 3. Erasure request for c1: every layer, not only the first ==')
        for name in ('silver_customers', 'silver_orders'):
            before = rows(f"SELECT count(*) FROM {t(name)} WHERE customer = 'c1'")[0][0]
            spark.sql(f"DELETE FROM {t(name)} WHERE customer = 'c1'")
            print(f'  {name}: {before} row(s) deleted')
        publish(mask_email=True)
        print(f'  product rebuilt: {rows("SELECT count(*) FROM " + t("product"))[0][0]} customers left')

        print('\n== 4. Deleted is not yet gone: time travel still returns the rows ==')
        old = spark.read.format('delta').option('versionAsOf', 1).load(f'{root}/silver_customers')
        kept = old.where("customer = 'c1'").count()
        print(f'  silver_customers version 1 still has c1: {kept == 1}')
        print('  the files go only when VACUUM runs after the retention period (7 days by default)')
    finally:
        spark.stop()
        shutil.rmtree(root, ignore_errors=True)


if __name__ == '__main__':
    main()
