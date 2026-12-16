import boto3

from aws_local import REGION, mock_aws
from claims_table import claim_by_id, create, customer_claims, customer_claims_by_scan, load, open_queue
from scan_model import MIN_BILLED, billed, claims, columnar_bytes, csv_bytes, scanned

SCALE = 10_000          # production has 10,000 times the lab's claims (assumption)
rows = claims()
print(f'== 1. Athena bytes scanned: {len(rows):,} claims over 30 days, scaled x{SCALE:,} to production ==')
print(f'measured: gzip CSV {sum(csv_bytes(rows).values()):,} bytes; columnar {sum(columnar_bytes(rows).values()):,} bytes')
day, cols = {'2026-11-05'}, {'region', 'amount'}
queries = [('SELECT * over all days, CSV', 'csv', None, None),
           ('SELECT * over all days, columnar', 'col', None, None),
           ('one day (partition filter), CSV', 'csv', day, None),
           ('one day, columnar, all columns', 'col', day, None),
           ('one day, columnar, region + amount', 'col', day, cols)]
base = scanned(rows, 'csv') * SCALE
for name, fmt, d, c in queries:
    gb = scanned(rows, fmt, d, c) * SCALE / 1e9
    ratio = base / 1e9 / gb
    note = 'baseline' if ratio < 1.01 else f'{ratio:,.1f} times less'
    print(f'  {name:<38} {gb:>8.2f} GB scanned  ({note})')
print(f'  a tiny query is still billed the minimum: {billed(1_000):,} bytes = {MIN_BILLED // 2**20} MB')

print('\n== 2. DynamoDB: design from access patterns (boto3 against moto) ==')
ddb_rows = [dict(r, customer_id=f'U{i % 200:03d}') for i, r in enumerate(claims(days=30, per_day=50))]
with mock_aws():
    table = create(boto3.resource('dynamodb', region_name=REGION))
    load(table, ddb_rows)
    print(f'loaded {len(ddb_rows):,} claims as {2 * len(ddb_rows):,} items (claim item + lookup item)')
    items, n = customer_claims(table, 'U007', '2026-11-01', '2026-11-15')
    print(f'  A1 Query customer U007, 1-15 Nov: {len(items)} claims, {n} items read')
    items, n = customer_claims_by_scan(table, 'U007', '2026-11-01', '2026-11-15')
    print(f'     same answer by Scan:          {len(items)} claims, {n:,} items read')
    items, n = open_queue(table)
    print(f'  A2 Query GSI1 open claims, oldest 5: {[i["claim_id"] for i in items]} ({n} read)')
    print(f'  A3 GetItem claim C0500007: customer {claim_by_id(table, "C0500007")["customer_id"]}')

print('\n== 3. Which store for which job ==')
for need, store in [('ad hoc SQL over the S3 lake, pay per query', 'Athena'),
                    ('BI dashboards, many users, joins over curated data', 'Redshift'),
                    ('transactional app with relational integrity', 'RDS or Aurora (PostgreSQL/MySQL)'),
                    ('key lookups at any scale, known access patterns', 'DynamoDB'),
                    ('full-text search and log analytics', 'OpenSearch')]:
    print(f'  {need:<52} -> {store}')
