"""Exact-text corrections to the existing sections of the Kafka page. Each is applied once; reruns are no-ops.

Why each correction is needed is recorded in CONTENT_ASSESSMENT.md ("Inaccurate or outdated items").
The Kinesis and Firehose sections moved to 'AWS Kinesis Reference.html' on 2026-12-11, with their corrections
already applied; see kinesis_moved.py.

A correction is (old, new) or (old, new, marker). It is skipped when `new` (or `marker`, for inserted notes
whose styling the site build rewrites) is already on the page.
"""
import re

from ui import note

KAFKA_PY_NOTE = 'This kafka-python sketch shows the shape of the API only'

CORRECTIONS = [
 # page title and subtitle: the page is about Kafka since the split
 ('>Kafka &amp; Kinesis Reference</h1>', '>Apache Kafka &amp; Stream Processing Reference</h1>'),
 ('Kafka from first principles to architect level: internals, producers and consumers with verified defaults, '
  'delivery guarantees, sizing, plus Kinesis, Firehose, NiFi and stream-processing patterns.</p>',
  'Kafka from first principles to architect level: internals, producers and consumers with verified defaults, '
  'delivery guarantees, sizing, security, Connect and CDC, Spark Structured Streaming, NiFi and stream-processing '
  'patterns. Kinesis and Firehose are in the <a href="AWS%20Kinesis%20Reference.html">Amazon Kinesis reference</a>.</p>'),

 # the kafka-python section: point to the production-shaped clients
 ('\n  <h2 id="compare" ',
  '\n  ' + note(KAFKA_PY_NOTE + ': it has no delivery callbacks, error handling or clean shutdown. See "Producer Internals and Configuration" and "Consumer Internals and Configuration" below for production-shaped confluent-kafka clients with verified settings.')
  + '\n  <h2 id="compare" ', KAFKA_PY_NOTE),

 # delivery guarantees: separate Kafka exactly-once from sink idempotency
 ('<li><strong>Exactly-once</strong> — requires pairing at-least-once delivery with an idempotent write at the sink (a keyed upsert), the same principle covered in the Incremental Load reference doc.</li>',
  '<li><strong>Exactly-once</strong> — inside Kafka, an idempotent producer plus transactions (output records and input offsets committed atomically) and <code>read_committed</code> consumers. Into an external system, pair at-least-once delivery with an idempotent write at the sink (a keyed upsert), the same principle covered in the Incremental Load reference doc. Kafka transactions do not extend to databases. See "Delivery Semantics and Failure Timelines".</li>'),

 # ksqlDB: licence
 ('Kafka\'s equivalent for lightweight stream SQL is <strong>ksqlDB</strong> — declares continuous queries over topics without writing a full consumer application:</p>',
  'Kafka\'s equivalent for lightweight stream SQL is <strong>ksqlDB</strong> — declares continuous queries over topics without writing a full consumer application. It is source-available under the Confluent Community License rather than Apache 2.0; Flink SQL is the Apache-licensed alternative:</p>'),
]


def dedupe_notes(tpl, markers=(KAFKA_PY_NOTE, 'This boto3 code is educational')):
    """Keep one copy of each inserted note (earlier builds re-inserted them after the site re-styled them)."""
    for marker in markers:
        copies = re.findall(r'\n  <p [^>]*>' + re.escape(marker) + r'.*?</p>', tpl, flags=re.S)
        for extra in copies[1:]:
            tpl = tpl.replace(extra, '', 1)
    return tpl


def apply(tpl):
    tpl = dedupe_notes(tpl)
    for old, new, *marker in CORRECTIONS:
        if (marker[0] if marker else new) in tpl:
            continue
        n = tpl.count(old)
        if n != 1:
            raise RuntimeError(f'correction anchor found {n} times: {old[:80]!r}')
        tpl = tpl.replace(old, new)
    return tpl
