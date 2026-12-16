"""A DynamoDB table designed from access patterns, compared with scanning.

Access patterns the claims app needs:
  A1 claims for one customer in a date range   -> Query on PK = CUST#<id>, SK between CLAIM#<from> and CLAIM#<to>~
  A2 open claims, oldest first, for a queue    -> Query on GSI1: GSI1PK = STATUS#open, ordered by GSI1SK (date)
  A3 one claim by claim id                     -> GetItem on a lookup item PK = CLAIM#<id>, SK = META
"""
from boto3.dynamodb.conditions import Key

TABLE = 'claims'


def create(ddb_resource):
    return ddb_resource.create_table(
        TableName=TABLE, BillingMode='PAY_PER_REQUEST',
        KeySchema=[{'AttributeName': 'PK', 'KeyType': 'HASH'}, {'AttributeName': 'SK', 'KeyType': 'RANGE'}],
        AttributeDefinitions=[{'AttributeName': a, 'AttributeType': 'S'} for a in ('PK', 'SK', 'GSI1PK', 'GSI1SK')],
        GlobalSecondaryIndexes=[{'IndexName': 'GSI1', 'Projection': {'ProjectionType': 'ALL'},
                                 'KeySchema': [{'AttributeName': 'GSI1PK', 'KeyType': 'HASH'},
                                               {'AttributeName': 'GSI1SK', 'KeyType': 'RANGE'}]}])


def load(table, rows):
    with table.batch_writer() as w:
        for r in rows:
            claim = {'PK': f'CUST#{r["customer_id"]}', 'SK': f'CLAIM#{r["claim_date"]}#{r["claim_id"]}',
                     'GSI1PK': f'STATUS#{r["status"]}', 'GSI1SK': f'{r["claim_date"]}#{r["claim_id"]}',
                     'claim_id': r['claim_id'], 'amount': r['amount'], 'status': r['status']}
            w.put_item(Item=claim)
            w.put_item(Item={'PK': f'CLAIM#{r["claim_id"]}', 'SK': 'META', 'customer_id': r['customer_id'],
                             'claim_date': r['claim_date']})


def customer_claims(table, customer, start, end):
    r = table.query(KeyConditionExpression=Key('PK').eq(f'CUST#{customer}') &
                    Key('SK').between(f'CLAIM#{start}', f'CLAIM#{end}~'))
    return r['Items'], r['ScannedCount']


def open_queue(table, limit=5):
    r = table.query(IndexName='GSI1', KeyConditionExpression=Key('GSI1PK').eq('STATUS#open'), Limit=limit)
    return r['Items'], r['ScannedCount']


def claim_by_id(table, claim_id):
    return table.get_item(Key={'PK': f'CLAIM#{claim_id}', 'SK': 'META'}).get('Item')


def customer_claims_by_scan(table, customer, start, end):
    """What happens without the design: read every item, filter afterwards (paginated)."""
    items, scanned, kwargs = [], 0, {}
    while True:
        r = table.scan(**kwargs)
        scanned += r['ScannedCount']
        items += [i for i in r['Items'] if i['PK'] == f'CUST#{customer}' and
                  f'CLAIM#{start}' <= i['SK'] <= f'CLAIM#{end}~']
        if 'LastEvaluatedKey' not in r:
            return items, scanned
        kwargs['ExclusiveStartKey'] = r['LastEvaluatedKey']
