"""Content moved from 'Streaming Kafka Kinesis Reference.html' to 'AWS Kinesis Reference.html' on 2026-12-11.

The original sections "Kinesis with boto3" and the Firehose half of "Firehose Transforms & ksqlDB", with their
Phase 1 corrections applied. The boto3 code is kept as plain source so ui.code() can compile it at build time;
the Firehose Lambda now lives in streaming_code/firehose_transform, where it is unit-tested and run.
"""

BOTO3 = '''import boto3, json

kinesis = boto3.client("kinesis", region_name="us-east-1")

# Producer: put a single record
kinesis.put_record(
    StreamName="orders-stream",
    Data=json.dumps({"order_id": 123, "amount": 49.99}).encode("utf-8"),
    PartitionKey="order_123"
)

# Producer: batch put
kinesis.put_records(
    StreamName="orders-stream",
    Records=[
        {"Data": json.dumps({"order_id": i}).encode(), "PartitionKey": str(i)}
        for i in range(10)
    ]
)

# Consumer: read from a shard
shard_id = kinesis.describe_stream(StreamName="orders-stream")[
    "StreamDescription"]["Shards"][0]["ShardId"]

shard_iterator = kinesis.get_shard_iterator(
    StreamName="orders-stream", ShardId=shard_id,
    ShardIteratorType="TRIM_HORIZON"
)["ShardIterator"]

response = kinesis.get_records(ShardIterator=shard_iterator, Limit=100)
for record in response["Records"]:
    print(json.loads(record["Data"]))
'''

BOTO3_NOTE = ('This boto3 code is educational: it reads one shard once, ignores <code>FailedRecordCount</code> on '
              'PutRecords and does not follow <code>NextShardIterator</code> or handle resharding. Production consumers '
              'use the Kinesis Client Library, Lambda event source mappings, Spark or Flink connectors: see the consumer '
              'options under Kinesis Data Streams above.')
