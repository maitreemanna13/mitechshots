"""Shared code for the PySpark-with-Kinesis examples.

decode() takes a DataFrame with the columns a Spark Kinesis source returns (data as binary, partitionKey,
sequenceNumber, approximateArrivalTimestamp) and returns parsed, validated transactions. It is the same code
on EMR, Glue, Databricks or open-source Spark: only the reader in front of it changes.

local_source() is the stand-in used to run the examples without AWS: a file source whose rows have the same
columns, with the record data stored base64-encoded and decoded back to binary.
"""
import base64
import json
import os
import sys

from pyspark.sql import functions as F

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'spark_kafka'))
from processing import TXN_SCHEMA, validate_and_clean      # the Kafka chapter's schema and rules, reused as-is

LOCAL_SCHEMA = 'data string, streamName string, partitionKey string, sequenceNumber string, approximateArrivalTimestamp timestamp'


def decode(records):
    """records: a Kinesis source DataFrame. Keeps the Kinesis position columns for lineage and ordering."""
    parsed = (records.select(F.col('partitionKey').alias('partition_key'),
                             F.col('sequenceNumber').alias('sequence_number'),
                             F.col('approximateArrivalTimestamp').alias('arrival_time'),
                             F.col('data').cast('string').alias('value'))
                     .withColumn('t', F.from_json('value', TXN_SCHEMA))
                     .select('partition_key', 'sequence_number', 'arrival_time', 'value', 't.*'))
    return (validate_and_clean(parsed)
            # a malformed record has no transaction id:
            # key it by its (unique) sequence number instead
            .withColumn('dedup_key', F.coalesce('transaction_id', 'sequence_number')))


def local_source(spark, folder):
    return (spark.readStream.schema(LOCAL_SCHEMA).option('maxFilesPerTrigger', 1).json(folder)
            .withColumn('data', F.unbase64('data')))


def kinesis_record(value, seq, arrival, stream='bank-transactions'):
    """One row as the connector would return it. Sequence numbers here are short; real ones have up to 129 digits."""
    try:
        key = json.loads(value)['account_id']
    except (ValueError, KeyError):
        key = 'unknown'
    return json.dumps({'data': base64.b64encode(value.encode()).decode(), 'streamName': stream, 'partitionKey': key,
                       'sequenceNumber': seq, 'approximateArrivalTimestamp': f'2026-12-01T{arrival}Z'})
