"""The short section that replaces the Kinesis material moved to 'AWS Kinesis Reference.html' on 2026-12-11.

It keeps the old #kinesis and #kinesis-code links working: they land here and point to the new home.
"""
from ui import go_further, p, ul

KIN = 'AWS%20Kinesis%20Reference.html'


def kinesis_section():
    blocks = [
     '<span id="kinesis-code"></span>',
     p(f'Amazon Kinesis and Amazon Data Firehose now have their own page, the <a href="{KIN}">Amazon Kinesis reference</a>, '
       'so this page can focus on Kafka. The material that was here moved there:'),
     ul([f'<a href="{KIN}#family">The Kinesis family</a> and <a href="{KIN}#streams">Kinesis Data Streams</a>: shards, limits, capacity modes and consumers.',
         f'<a href="{KIN}#kinesis-boto3">Python producers and consumers with boto3</a>.',
         f'<a href="{KIN}#firehose-lambda">Firehose Lambda transformation</a>.']),
     p('The comparisons on this page (Kinesis vs Kafka, offsets, scaling and monitoring) stay here, next to the Kafka detail they compare.'),
    ]
    return ('kinesis', 'Amazon Kinesis and Firehose: Moved', blocks)


FLINK = 'PyFlink%20Reference.html'


def flink_section():
    blocks = [
     p(f'Apache Flink with Kafka has its own page, the <a href="{FLINK}">Apache Flink and PyFlink reference</a>, '
       'next to the Flink basics:'),
     ul([f'<a href="{FLINK}#flink-architecture">Architecture for Kafka pipelines</a>: JobManager, slots, chaining, '
         'state, checkpoints and savepoints.',
         f'<a href="{FLINK}#flink-setup">Local setup</a>: versions, Docker Compose with Kafka, job submission.',
         f'<a href="{FLINK}#flink-kafka">PyFlink and Flink SQL with Kafka</a>: KafkaSource and KafkaSink, '
         'watermarks, windows, deduplication, late data, exactly-once.',
         f'<a href="{FLINK}#flink-sinks">Destinations</a>: Kafka, S3, Iceberg, PostgreSQL, MongoDB, OpenSearch, '
         'Kinesis and Firehose.',
         f'<a href="{FLINK}#flink-use-cases">Use cases</a>: fraud patterns, alerts, enrichment and sessions.',
         f'<a href="{FLINK}#flink-vs-spark">Spark Structured Streaming versus Flink</a>.']),
     go_further('compare-brokers', 'Kafka, MSK, Kinesis and Firehose', 'kafka-consumers', 'Kafka production scenarios'),
     p('The Lambda and Kappa architecture and watermark comparison sections stay on this page.'),
    ]
    return ('flink', 'Apache Flink with Kafka', blocks)
