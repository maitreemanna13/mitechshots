from aws_local import clients, mock_aws
from ingest import RAW, BRONZE, DB, TABLE, LEDGER, bronze_rows, choose_compute, handler, s3_event, setup

FILES = {
    'claims/2026-12-14/batch-001.csv': 'claim_id,policy_id,amount,claim_date\nC1,P9,120.50,2026-12-14\nC2,P3,80,2026-12-14\n',
    'claims/2026-12-14/batch-002.csv': 'claim_id,policy_id,amount,claim_date\nC3,P1,abc,2026-12-14\n,P2,40,2026-12-14\nC5,P2,-5,2026-12-14\nC6,P4,300,2026-12-14\n',
    'claims/2026-12-15/batch-001.csv': 'claim_id,policy_id,amount,claim_date\nC7,P5,55,2026-12-15\n',
}

with mock_aws():
    s3, ddb, glue = clients('s3', 'dynamodb', 'glue')
    setup(s3, ddb, glue)
    events = []
    for key, body in FILES.items():
        etag = s3.put_object(Bucket=RAW, Key=key, Body=body.encode())['ETag']
        events.append(s3_event(RAW, key, etag))

    print('== 1. Process three S3 events ==')
    for e in events:
        for r in handler(e, s3, ddb, glue):
            print(' ', r)

    print('\n== 2. S3 delivers an event twice (notifications are at-least-once) ==')
    print(' ', handler(events[0], s3, ddb, glue)[0])

    print('\n== 3. Crash after writing output, before the ledger; then the retry ==')
    key = 'claims/2026-12-15/batch-002.csv'
    etag = s3.put_object(Bucket=RAW, Key=key, Body=b'claim_id,policy_id,amount,claim_date\nC8,P6,10,2026-12-15\n')['ETag']
    try:
        handler(s3_event(RAW, key, etag), s3, ddb, glue, crash_before_ledger=True)
    except RuntimeError as e:
        print(f'  first attempt: {e}')
    print('  retry:', handler(s3_event(RAW, key, etag), s3, ddb, glue)[0])
    print(f'  bronze rows for 2026-12-15: {bronze_rows(s3, "2026-12-15")} (C7 and C8, no duplicates)')

    print('\n== 4. What landed ==')
    for o in s3.list_objects_v2(Bucket=BRONZE)['Contents']:
        print(f'  s3://{BRONZE}/{o["Key"]}')
    parts = glue.get_partitions(DatabaseName=DB, TableName=TABLE)['Partitions']
    print('  Glue partitions:', sorted(p['Values'][0] for p in parts))
    print('  ledger entries:', ddb.scan(TableName=LEDGER)['Count'])
    q = s3.get_object(Bucket=BRONZE, Key='quarantine/claims/dt=2026-12-14/batch-002.jsonl')['Body'].read().decode()
    print('  quarantined problems:', [line.split('"_problems": ')[1].rstrip('}') for line in q.splitlines()])

print('\n== 5. Choosing compute (first cut) ==')
jobs = [('validate one file on arrival', 1, 0.5, False, 500), ('nightly 2 GB Python transform', 40, 4, False, 1),
        ('daily 300 GB Spark join', 60, 64, True, 1), ('hourly Spark on a shared cluster', 20, 128, True, 24)]
for name, minutes, mem, spark, runs in jobs:
    print(f'  {name:<34} -> {choose_compute(minutes, mem, spark, runs)}')
