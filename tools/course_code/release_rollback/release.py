"""Secrets, releases and rollback for Kestrel Freight's pipelines (fictional company, generated data).

Standard library only. Covers: scanning code for secrets, a versioned secret store with references and log
redaction, zero-downtime rotation, semantic versioning from commits, blue-green table releases with automatic
rollback, and expand/contract schema migrations.
"""
import re
import sqlite3

# ---------- 1. secret scanning ----------
# Fake values are assembled at run time so that the repository itself never contains a secret-shaped string.
FAKE_KEY_ID = 'AKIA' + 'KESTREL0FAKE0001'
PEM_HEADER = '-----BEGIN ' + 'RSA PRIVATE KEY-----'

SAMPLE_REPO = {
    'config/dev.yml': 'catalog: kestrel_dev\nwarehouse_password: Winter2026!\n',
    'config/prod.yml': 'catalog: kestrel_prod\nwarehouse_password: "{{secrets/kestrel-prod/warehouse}}"\n',
    'notebooks/load.py': 'import boto3\ns3 = boto3.client("s3", aws_access_key_id="%s")\n' % FAKE_KEY_ID,
    'jobs/export.py': 'token = dbutils.secrets.get(scope="kestrel-prod", key="partner-api")\n',
    'deploy/key.pem': PEM_HEADER + '\nMIIEowIBAAKCAQEA\n',
    'README.md': 'Ask the platform team for the vault path.\n',
}

RULES = [
    ('aws-access-key-id', re.compile(r'\b(AKIA|ASIA)[A-Z0-9]{16}\b')),
    ('private-key', re.compile(r'-----BEGIN [A-Z ]*PRIVATE KEY-----')),
    ('password-literal', re.compile(r'(?i)(password|passwd|secret|token)\s*[:=]\s*["\']?(?!\{\{)(?![a-z_.]+\()([^\s"\']{6,})')),
]


def scan(repo=SAMPLE_REPO):
    findings = []
    for path, text in sorted(repo.items()):
        for n, line in enumerate(text.splitlines(), 1):
            for rule, rx in RULES:
                if rx.search(line):
                    findings.append((path, n, rule))
    return findings


# ---------- 2. secret store: versions, references, redaction ----------
class SecretStore:
    """Holds versions of each secret. Code stores only references like {{secrets/scope/key}}."""

    def __init__(self):
        self.data, self.audit = {}, []

    def put(self, ref, value, who):
        versions = self.data.setdefault(ref, [])
        versions.append({'value': value, 'enabled': True})
        self.audit.append((who, 'put', ref, len(versions)))
        return len(versions)

    def get(self, ref, who, version=None):
        versions = self.data[ref]
        live = [i for i, v in enumerate(versions, 1) if v['enabled']]
        n = version or live[-1]
        self.audit.append((who, 'get', ref, n))
        return versions[n - 1]['value'] if versions[n - 1]['enabled'] else None

    def disable(self, ref, version, who):
        self.data[ref][version - 1]['enabled'] = False
        self.audit.append((who, 'disable', ref, version))


REF = re.compile(r'\{\{secrets/([\w-]+/[\w-]+)\}\}')


def resolve(config_text, store, who):
    used = []

    def sub(m):
        used.append(m.group(1))
        return store.get(m.group(1), who)
    return REF.sub(sub, config_text), used


def redact(message, secrets):
    for s in secrets:
        message = message.replace(s, '[REDACTED]')
    return message


# ---------- 3. rotation without downtime ----------
class Warehouse:
    """A database that accepts any password in its set of valid credentials."""

    def __init__(self):
        self.valid = set()

    def login(self, password):
        return password in self.valid


def rotate(store, wh, ref, new_value, order):
    """Run rotation steps in the given order; after each step a job fetches the secret and logs in."""
    old = store.get(ref, 'rotator')
    results = []
    for step in order:
        if step == 'add new credential to warehouse':
            wh.valid.add(new_value)
        elif step == 'store new secret version':
            store.put(ref, new_value, 'rotator')
        elif step == 'revoke old credential':
            wh.valid.discard(old)
        elif step == 'disable old secret version':
            store.disable(ref, len(store.data[ref]) - 1, 'rotator')
        results.append((step, wh.login(store.get(ref, 'job-shipments'))))
    return results


SAFE_ORDER = ['add new credential to warehouse', 'store new secret version', 'revoke old credential',
              'disable old secret version']
UNSAFE_ORDER = ['revoke old credential', 'add new credential to warehouse', 'store new secret version',
                'disable old secret version']


# ---------- 4. semantic versioning from conventional commits ----------
def next_version(current, commits):
    major, minor, patch = map(int, current.split('.'))
    kinds = []
    for c in commits:
        head = c.split(':')[0]
        if head.endswith('!') or 'BREAKING CHANGE' in c:
            kinds.append(3)
        elif head.startswith('feat'):
            kinds.append(2)
        elif head.startswith('fix'):
            kinds.append(1)
    bump = max(kinds, default=0)
    if bump == 3:
        return '%d.0.0' % (major + 1)
    if bump == 2:
        return '%d.%d.0' % (major, minor + 1)
    if bump == 1:
        return '%d.%d.%d' % (major, minor, patch + 1)
    return current


def changelog(version, commits):
    groups = {'Breaking': [], 'Features': [], 'Fixes': []}
    for c in commits:
        head, _, text = c.partition(':')
        key = 'Breaking' if head.endswith('!') else 'Features' if head.startswith('feat') else \
            'Fixes' if head.startswith('fix') else None
        if key:
            groups[key].append(text.strip())
    lines = ['## %s' % version]
    for k, items in groups.items():
        lines += ['### %s' % k] + ['- %s' % i for i in items] if items else []
    return '\n'.join(lines)


# ---------- 5. blue-green table release with automatic rollback ----------
def make_db(n=2000, seed_weight=3.5):
    db = sqlite3.connect(':memory:')
    db.execute('CREATE TABLE releases (version TEXT, tbl TEXT, status TEXT)')
    switch(db, '1.4.1', publish(db, '1.4.1', [(i, round(seed_weight + (i % 17) * 0.25, 2)) for i in range(n)]))
    return db


def publish(db, version, rows):
    tbl = 'fct_shipments_' + version.replace('.', '_')
    db.execute('CREATE TABLE %s (shipment_id INTEGER, weight_kg REAL)' % tbl)
    db.executemany('INSERT INTO %s VALUES (?, ?)' % tbl, rows)
    return tbl


def current(db):
    row = db.execute("SELECT version, tbl FROM releases WHERE status = 'live'").fetchone()
    return row


def switch(db, version, tbl):
    db.execute("UPDATE releases SET status = 'retired' WHERE status = 'live'")
    db.execute("INSERT INTO releases VALUES (?, ?, 'live')", (version, tbl))
    db.execute('DROP VIEW IF EXISTS fct_shipments')
    db.execute('CREATE VIEW fct_shipments AS SELECT * FROM %s' % tbl)


def stats(db, tbl):
    return db.execute('SELECT COUNT(*), ROUND(SUM(weight_kg), 1) FROM %s' % tbl).fetchone()


def gate(old, new, max_count_change=0.02, max_weight_change=0.05):
    reasons = []
    if abs(new[0] - old[0]) / old[0] > max_count_change:
        reasons.append('row count %d -> %d' % (old[0], new[0]))
    if abs(new[1] - old[1]) / old[1] > max_weight_change:
        reasons.append('total weight %.1f -> %.1f' % (old[1], new[1]))
    return reasons


def release(db, version, rows, smoke_check_after_switch=None):
    """Green table is built beside blue; gate before switching; smoke check after; roll back on failure."""
    live_version, live_tbl = current(db)
    green = publish(db, version, rows)
    reasons = gate(stats(db, live_tbl), stats(db, green))
    if reasons:
        return 'blocked before switch', reasons, current(db)[0]
    switch(db, version, green)
    problems = smoke_check_after_switch(db) if smoke_check_after_switch else []
    if problems:
        switch(db, live_version, live_tbl)                   # rollback is a pointer move, the old table is intact
        return 'rolled back after switch', problems, current(db)[0]
    return 'released', [], current(db)[0]


# ---------- 6. expand / contract schema migrations ----------
OLD_READS = {'customer_id', 'postcode'}               # the 1.x code reads postcode
NEW_READS = {'customer_id', 'postal_code'}            # the 2.x code reads postal_code


def migrate(steps):
    """Apply steps to the column set; after each, report whether old and new code can both run."""
    cols = {'customer_id', 'postcode'}
    report = []
    for step in steps:
        op, *args = step
        if op == 'rename':
            cols = (cols - {args[0]}) | {args[1]}
        elif op == 'add':
            cols |= {args[0]}
        elif op == 'drop':
            cols -= {args[0]}
        report.append((' '.join(step), OLD_READS <= cols, NEW_READS <= cols))
    return report


ONE_STEP = [('rename', 'postcode', 'postal_code')]
EXPAND_CONTRACT = [('add', 'postal_code'), ('backfill', 'postal_code'), ('deploy', '2.x readers'),
                   ('drop', 'postcode')]
