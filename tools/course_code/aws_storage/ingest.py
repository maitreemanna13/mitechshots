"""S3-triggered ingestion of claims files into a partitioned bronze layer, written as a Lambda-style handler.

Raw CSV lands in s3://calder-raw/claims/<date>/<file>.csv. The handler receives S3 event records (the shape S3
sends to Lambda), validates rows, writes good rows as JSON Lines to
s3://calder-bronze/claims/dt=<date>/<file>.jsonl and bad rows to s3://calder-bronze/quarantine/claims/dt=<date>/,
registers the partition in the Glue Data Catalog, and records the object in a DynamoDB ledger.

Idempotency: output keys are derived from the input key, so a rerun overwrites rather than duplicates; the ledger
(keyed by object key and ETag) lets duplicate event deliveries skip work. The ledger is written last, after the
output, so a crash in between causes a harmless rerun, never a lost file.
"""
import csv
import io
import json
from urllib.parse import unquote_plus

RAW, BRONZE, LEDGER, DB, TABLE = 'calder-raw', 'calder-bronze', 'ingest-ledger', 'bronze', 'claims'
COLUMNS = ['claim_id', 'policy_id', 'amount', 'claim_date']


def setup(s3, ddb, glue):
    for b in (RAW, BRONZE):
        s3.create_bucket(Bucket=b, CreateBucketConfiguration={'LocationConstraint': s3.meta.region_name})
    ddb.create_table(TableName=LEDGER, BillingMode='PAY_PER_REQUEST',
                     KeySchema=[{'AttributeName': 'object', 'KeyType': 'HASH'}],
                     AttributeDefinitions=[{'AttributeName': 'object', 'AttributeType': 'S'}])
    glue.create_database(DatabaseInput={'Name': DB})
    glue.create_table(DatabaseName=DB, TableInput={
        'Name': TABLE, 'PartitionKeys': [{'Name': 'dt', 'Type': 'string'}],
        'StorageDescriptor': {'Columns': [{'Name': c, 'Type': 'string'} for c in COLUMNS],
                              'Location': f's3://{BRONZE}/claims/'}})


def s3_event(bucket, key, etag):
    """One record in the shape S3 sends to Lambda (keys arrive URL-encoded)."""
    return {'Records': [{'eventSource': 'aws:s3', 'eventName': 'ObjectCreated:Put',
                         's3': {'bucket': {'name': bucket}, 'object': {'key': key, 'eTag': etag.strip('"')}}}]}


def validate(row):
    problems = []
    if not row.get('claim_id'):
        problems.append('missing claim_id')
    try:
        if float(row.get('amount', '')) < 0:
            problems.append('negative amount')
    except ValueError:
        problems.append('amount not numeric')
    return problems


def handler(event, s3, ddb, glue, crash_before_ledger=False):
    results = []
    for rec in event['Records']:
        bucket, key = rec['s3']['bucket']['name'], unquote_plus(rec['s3']['object']['key'])
        etag = rec['s3']['object']['eTag']
        ledger_id = f'{bucket}/{key}#{etag}'
        if 'Item' in ddb.get_item(TableName=LEDGER, Key={'object': {'S': ledger_id}}):
            results.append({'key': key, 'status': 'skipped duplicate'})
            continue
        day, name = key.split('/')[1], key.split('/')[-1].rsplit('.', 1)[0]
        body = s3.get_object(Bucket=bucket, Key=key)['Body'].read().decode()
        good, bad = [], []
        for row in csv.DictReader(io.StringIO(body)):
            problems = validate(row)
            (bad if problems else good).append({**row, '_problems': problems} if problems else row)
        out = f'claims/dt={day}/{name}.jsonl'
        s3.put_object(Bucket=BRONZE, Key=out, Body='\n'.join(json.dumps(r) for r in good).encode())
        if bad:
            s3.put_object(Bucket=BRONZE, Key=f'quarantine/claims/dt={day}/{name}.jsonl',
                          Body='\n'.join(json.dumps(r) for r in bad).encode())
        try:
            glue.create_partition(DatabaseName=DB, TableName=TABLE, PartitionInput={
                'Values': [day], 'StorageDescriptor': {'Location': f's3://{BRONZE}/claims/dt={day}/'}})
        except glue.exceptions.AlreadyExistsException:
            pass
        if crash_before_ledger:
            raise RuntimeError('simulated crash after writing output, before the ledger')
        ddb.put_item(TableName=LEDGER, Item={'object': {'S': ledger_id}, 'good': {'N': str(len(good))},
                                              'bad': {'N': str(len(bad))}})
        results.append({'key': key, 'status': 'processed', 'good': len(good), 'bad': len(bad)})
    return results


def bronze_rows(s3, day):
    keys = [o['Key'] for o in s3.list_objects_v2(Bucket=BRONZE, Prefix=f'claims/dt={day}/').get('Contents', [])]
    return sum(len(s3.get_object(Bucket=BRONZE, Key=k)['Body'].read().decode().splitlines()) for k in keys)


# Service limits used by choose_compute (AWS documentation, checked 2026-12-16; confirm before relying on them)
LAMBDA_MAX_MIN, LAMBDA_MAX_MEM_GB, LAMBDA_MAX_TMP_GB = 15, 10.24, 10.24


def choose_compute(minutes, memory_gb, needs_spark, runs_per_day, team_runs_spark_clusters=False):
    """A first-cut choice; the decision matrices chapter refines it with cost."""
    if not needs_spark and minutes <= LAMBDA_MAX_MIN and memory_gb <= LAMBDA_MAX_MEM_GB:
        return 'Lambda'
    if not needs_spark:
        return 'containers (ECS on Fargate or AWS Batch)'
    if team_runs_spark_clusters or runs_per_day >= 24:
        return 'EMR (cluster or Serverless)'
    return 'Glue Spark job'
