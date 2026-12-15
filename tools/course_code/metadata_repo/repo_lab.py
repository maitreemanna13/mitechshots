import sqlite3
from repo import build, check

con = build()
print('== 1. The repository ==')
for t in ('source_system', 'dataset', 'column_meta', 'dependency'):
    print(f'{t:<14} {con.execute(f"SELECT count(*) FROM {t}").fetchone()[0]} rows')

print('\n== 2. Mistakes the constraints refuse ==')
attempts = {
    'incremental without watermark': "INSERT INTO dataset (system_id, name, target_table, load_type, key_columns) VALUES (1, 'quote', 'bronze_quote', 'incremental', 'quote_id')",
    'unknown source kind': "INSERT INTO source_system VALUES (9, 'ftp_box', 'ftp', 'Ops', NULL)",
    'password in the reference': "INSERT INTO source_system VALUES (9, 'crm', 'database', 'Sales', 'vault:crm;password=secret')",
    'dataset for a missing system': "INSERT INTO dataset (system_id, name, target_table, load_type, key_columns) VALUES (99, 'x', 'bronze_x', 'full', 'id')",
    'two datasets, one target': "INSERT INTO dataset (system_id, name, target_table, load_type, key_columns) VALUES (2, 'claim_copy', 'bronze_claim', 'full', 'id')",
}
for what, sql in attempts.items():
    try:
        con.execute(sql)
        print(f'{what:<30} accepted')
    except sqlite3.IntegrityError as e:
        print(f'{what:<30} refused: {e}')

print('\n== 3. Mistakes only a check can find ==')
for name, found in check(con).items():
    print(f'{name:<38} {found or "none"}')

print('\n== 4. Which configuration did each run use? ==')
con.execute("INSERT INTO run_log VALUES (1, 12, 1, 'succeeded', 5400)")
con.execute("UPDATE dataset SET load_type = 'incremental', watermark_column = 'amount', version = version + 1 WHERE dataset_id = 12")
con.execute("INSERT INTO run_log VALUES (2, 12, 2, 'succeeded', 37)")
for run_id, version in con.execute('SELECT run_id, config_version FROM run_log ORDER BY run_id').fetchall():
    row = con.execute("""SELECT load_type, watermark_column FROM dataset WHERE dataset_id = 12 AND version = ?
                         UNION ALL SELECT load_type, watermark_column FROM dataset_history WHERE dataset_id = 12 AND version = ?""", (version, version)).fetchone()
    print(f'run {run_id}: version {version}, {row[0]}, watermark {row[1]}')
print('new problem after the change:', check(con)['watermark of unsuitable type'])
