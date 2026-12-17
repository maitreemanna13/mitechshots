"""Lab: secrets, releases and rollback at Kestrel Freight. Run: python release_lab.py"""
import release as R

print('1. Secret scan of the repository')
for f in R.scan():
    print('   %-18s line %d  %s' % f)
print('   not flagged: the {{secrets/...}} reference and dbutils.secrets.get(...)')

print('\n2. Secret store: config holds references, values come at run time')
store = R.SecretStore()
store.put('kestrel-prod/warehouse', 'pw-v1-7Hq2', 'platform-admin')
text, used = R.resolve(R.SAMPLE_REPO['config/prod.yml'], store, 'job-shipments')
print('   secrets used:', used)
print('   log line:', R.redact('connecting with ' + text.splitlines()[1], ['pw-v1-7Hq2']))

print('\n3. Rotation: does the job still log in after each step?')
for label, order in (('safe order', R.SAFE_ORDER), ('unsafe order', R.UNSAFE_ORDER)):
    s, wh = R.SecretStore(), R.Warehouse()
    s.put('kestrel-prod/warehouse', 'pw-v1-7Hq2', 'platform-admin')
    wh.valid.add('pw-v1-7Hq2')
    print('   ' + label)
    for step, ok in R.rotate(s, wh, 'kestrel-prod/warehouse', 'pw-v2-Lm9x', order):
        print('     %-34s job login ok: %s' % (step, ok))
print('   audit entries kept:', len(s.audit))

print('\n4. Semantic version and changelog from commits since v1.4.1')
commits = ['fix: handle lower-case status', 'feat: add carrier column to fct_shipments', 'docs: update runbook',
           'chore: bump pyyaml']
v = R.next_version('1.4.1', commits)
print('   next version:', v)
print('\n'.join('   ' + line for line in R.changelog(v, commits).splitlines()))
print('   with "feat!: drop legacy weight_lb column" added:',
      R.next_version('1.4.1', commits + ['feat!: drop legacy weight_lb column']))

print('\n5. Blue-green table releases')
db = R.make_db()
print('   live:', R.current(db), 'stats', R.stats(db, R.current(db)[1]))
good = [(i, round(3.5 + (i % 17) * 0.25, 2)) for i in range(2010)]
print('   1.5.0:', R.release(db, '1.5.0', good))
doubled = [(i, w * 2) for i, w in good]
print('   1.5.1 (weights doubled):', R.release(db, '1.5.1', doubled))
dupes = [((i % 1990) if i >= 1990 else i, w) for i, w in good]   # last 20 rows reuse earlier ids


def unique_ids(d):
    n = d.execute('SELECT COUNT(*) - COUNT(DISTINCT shipment_id) FROM fct_shipments').fetchone()[0]
    return ['%d duplicate shipment_id values' % n] if n else []


print('   1.5.2 (duplicate ids):', R.release(db, '1.5.2', dupes, unique_ids))
print('   consumers now read:', R.current(db), 'rows', db.execute('SELECT COUNT(*) FROM fct_shipments').fetchone()[0])

print('\n6. Schema change: can old (1.x) and new (2.x) code both run after each step?')
for label, steps in (('rename in one step', R.ONE_STEP), ('expand / contract', R.EXPAND_CONTRACT)):
    print('   ' + label)
    for step, old_ok, new_ok in R.migrate(steps):
        print('     %-26s old code ok: %-5s new code ok: %s' % (step, old_ok, new_ok))
