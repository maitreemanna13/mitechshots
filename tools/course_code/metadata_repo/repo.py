"""Build the repository, fill it, and run checks that constraints alone cannot express."""
import sqlite3
from pathlib import Path


def build():
    con = sqlite3.connect(':memory:')
    con.executescript(Path(__file__).with_name('schema.sql').read_text())
    con.executemany('INSERT INTO source_system VALUES (?, ?, ?, ?, ?)', [
        (1, 'policy_admin', 'database', 'Policy team', 'vault:policy-db'),
        (2, 'claims_portal', 'api', 'Claims team', 'vault:claims-api'),
        (3, 'broker_files', 'file', 'Distribution', None),
        (4, 'payment_events', 'topic', 'Finance IT', 'vault:kafka-finance'),
    ])
    con.executemany('INSERT INTO dataset (dataset_id, system_id, name, target_table, load_type, watermark_column, key_columns, active) VALUES (?, ?, ?, ?, ?, ?, ?, ?)', [
        (10, 1, 'policy', 'bronze_policy', 'incremental', 'updated_at', 'policy_id', 1),
        (11, 1, 'holder', 'bronze_holder', 'incremental', 'updated_at', 'holder_id', 1),
        (12, 2, 'claim', 'bronze_claim', 'full', None, 'claim_id', 1),
        (13, 3, 'broker', 'bronze_broker', 'full', None, 'broker_id', 1),
        (14, 4, 'payment', 'bronze_payment', 'incremental', 'offset', 'payment_id', 1),
        (15, 3, 'commission', 'bronze_commission', 'full', None, 'broker_id,month', 0),
        (16, 1, 'endorsement', 'bronze_endorsement', 'full', None, 'endorsement_id', 1),
    ])
    con.executemany('INSERT INTO column_meta VALUES (?, ?, ?, ?, ?)', [
        (10, 'policy_id', 'text', 0, 0), (10, 'holder_id', 'text', 0, 0), (10, 'premium', 'decimal', 0, 0), (10, 'updated_at', 'timestamp', 0, 0),
        (11, 'holder_id', 'text', 0, 0), (11, 'email', 'text', 1, 0), (11, 'updated_at', 'timestamp', 0, 0),
        (12, 'claim_ref', 'text', 0, 0), (12, 'amount', 'decimal', 0, 0),
        (13, 'broker_id', 'text', 0, 0), (13, 'name', 'text', 0, 0),
        (14, 'payment_id', 'text', 0, 0), (14, 'offset', 'integer', 0, 0),
        (15, 'broker_id', 'text', 0, 0), (15, 'month', 'date', 0, 0),
    ])
    con.executemany('INSERT INTO dependency VALUES (?, ?)', [(10, 11), (12, 10), (11, 12), (13, 15)])
    return con


CHECKS = {
    'datasets without columns':
        'SELECT name FROM dataset d WHERE NOT EXISTS (SELECT 1 FROM column_meta c WHERE c.dataset_id = d.dataset_id) ORDER BY name',
    'key column not described':
        """SELECT d.name || '.' || d.key_columns FROM dataset d
           WHERE instr(d.key_columns, ',') = 0
             AND NOT EXISTS (SELECT 1 FROM column_meta c WHERE c.dataset_id = d.dataset_id AND c.name = d.key_columns) ORDER BY d.name""",
    'watermark column not described':
        """SELECT d.name || '.' || d.watermark_column FROM dataset d
           WHERE d.watermark_column IS NOT NULL
             AND NOT EXISTS (SELECT 1 FROM column_meta c WHERE c.dataset_id = d.dataset_id AND c.name = d.watermark_column) ORDER BY d.name""",
    'watermark of unsuitable type':
        """SELECT d.name || '.' || c.name || ' (' || c.data_type || ')' FROM dataset d
           JOIN column_meta c ON c.dataset_id = d.dataset_id AND c.name = d.watermark_column
           WHERE c.data_type NOT IN ('timestamp', 'integer')""",
    'likely personal data not marked':
        "SELECT d.name || '.' || c.name FROM column_meta c JOIN dataset d USING (dataset_id) WHERE c.name IN ('email', 'phone', 'birth_date') AND c.is_personal = 0",
    'active dataset depends on inactive one':
        """SELECT a.name || ' -> ' || b.name FROM dependency x JOIN dataset a ON a.dataset_id = x.dataset_id JOIN dataset b ON b.dataset_id = x.depends_on
           WHERE a.active = 1 AND b.active = 0""",
    'dependency cycles':
        """WITH RECURSIVE path(start, node, trail) AS (
               SELECT dataset_id, depends_on, dataset_id || '>' || depends_on FROM dependency
               UNION ALL
               SELECT p.start, d.depends_on, p.trail || '>' || d.depends_on FROM path p JOIN dependency d ON d.dataset_id = p.node
               WHERE instr(p.trail, '>' || d.depends_on || '>') = 0 AND p.node <> p.start)
           SELECT DISTINCT trail FROM path WHERE node = start ORDER BY trail LIMIT 1""",
}


def check(con):
    found = {name: [r[0] for r in con.execute(sql)] for name, sql in CHECKS.items()}
    names = dict(con.execute('SELECT dataset_id, name FROM dataset'))
    found['dependency cycles'] = [' > '.join(names[int(i)] for i in t.split('>')) for t in found['dependency cycles']]
    return found
