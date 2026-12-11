"""Generator for 'AWS Kinesis Reference.html'. Safe to rerun.

Since 2026-12-11 this page is the home of the Kinesis and Firehose material that used to sit on the Kafka page
('Streaming Kafka Kinesis Reference.html'). The script:
1. applies exact-text corrections to the page's existing tables (facts verified in streaming/SOURCES.md)
2. removes previously generated sections and inserts the current ones before their anchors
3. renumbers every h2 and rebuilds the contents box

Then run `python tools/build_site.py .` to re-theme the page and regenerate its static copy.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'streaming'))
from docmerge import load, save
from page_streaming import render, strip_generated, renumber
from ui import p, note, code, out, refs, run_tested
import kinesis_moved
from sec_kinesis_streams import fundamentals_section, producers_section, consumers_section
from sec_kinesis_spark import spark_section
from sec_kinesis_flink import flink_section, managed_flink_section, practice_section

ROOT = os.path.dirname(HERE)
PAGE = os.path.join(ROOT, 'AWS Kinesis Reference.html')
KAFKA = 'Streaming%20Kafka%20Kinesis%20Reference.html'
TD = '<sc-raw-td style="padding: 9px 14px; border-bottom: 1px solid #e3d3bd;">'

CORRECTIONS = [
 # shard limits: read calls and record size
 ('Unit of capacity: up to 1 MB/s or 1,000 records/s in, 2 MB/s out (shared by standard consumers)</sc-raw-td>',
  'Unit of capacity: up to 1 MB/s or 1,000 records/s in, 2 MB/s and 5 GetRecords calls/s out (shared by standard '
  'consumers). Records are up to 1 MB by default; a stream\'s maximum record size can be raised to 10 MiB</sc-raw-td>'),
 # capacity modes: On-demand Advantage
 (TD + 'On-demand (scales automatically) or provisioned (you choose shards and reshard)</sc-raw-td>',
  TD + 'On-demand Standard (the default; scales automatically), On-demand Advantage (an account-level mode with a '
  'minimum throughput commitment) or Provisioned (you choose shards and reshard)</sc-raw-td>'),
 # Managed Flink: former name and the end of the SQL applications
 ('Stateful stream processing (SQL, Java, Python) on Kinesis or MSK</sc-raw-td>',
  'Stateful stream processing (SQL, Java, Python) on Kinesis or MSK. Formerly Kinesis Data Analytics; the older '
  'Kinesis Data Analytics for SQL applications were discontinued (no new applications from 15 October 2025; '
  'deletion began 27 January 2026)</sc-raw-td>'),
]


BOTO3_DOCS = 'https://docs.aws.amazon.com/boto3/latest/reference/services/kinesis'
FH_DOCS = 'https://docs.aws.amazon.com/firehose/latest/dev'
VERIFIED_SPLIT = '11 December 2026'


def boto3_section():
    blocks = [
     p('The low-level boto3 calls: one record in, a batch of records in, and a single read from one shard. Use them to '
       'understand the API. <code>put_records</code> takes up to 500 records per request and reports failures per '
       'record in <code>FailedRecordCount</code>; <code>TRIM_HORIZON</code> starts at the oldest record still retained '
       '(the other iterator types are <code>LATEST</code>, <code>AT_SEQUENCE_NUMBER</code>, '
       '<code>AFTER_SEQUENCE_NUMBER</code> and <code>AT_TIMESTAMP</code>).'),
     code(kinesis_moved.BOTO3, 'static', 'python', 'kinesis_basics.py'),
     note(kinesis_moved.BOTO3_NOTE),
     refs([('boto3 Kinesis client', BOTO3_DOCS + '.html'),
           ('boto3 put_records', BOTO3_DOCS + '/client/put_records.html'),
           ('boto3 get_shard_iterator', BOTO3_DOCS + '/client/get_shard_iterator.html'),
           ('Kinesis Data Streams quotas and limits',
            'https://docs.aws.amazon.com/streams/latest/dev/service-sizes-and-limits.html')], VERIFIED_SPLIT),
    ]
    return ('kinesis-boto3', 'Python Producers and Consumers with boto3', blocks)


def lambda_section():
    src, out_text = run_tested('firehose_transform', 'transform.py')
    blocks = [
     p('Amazon Data Firehose (formerly Kinesis Data Firehose) can invoke a Lambda function to transform records before '
       'delivery (flattening JSON, filtering bad records, adding fields) without standing up a separate consumer. '
       'The handler below keeps good records, drops zero amounts and marks unparseable records as failed:'),
     code(src, 'tested', 'python', 'transform.py'),
     out(out_text),
     p('Each returned record must carry the same <code>recordId</code> it arrived with, a <code>result</code> and the '
       'transformed <code>data</code>, base64-encoded. <code>result</code> is one of <code>Ok</code>, '
       '<code>Dropped</code> (removed on purpose) or <code>ProcessingFailed</code>; Firehose treats <code>Ok</code> and '
       '<code>Dropped</code> as successfully processed and delivers failed records to the '
       '<code>processing-failed</code> folder in your S3 bucket. Request and response are each limited to 6 MB, '
       'and an invocation can run for up to 5 minutes.'),
     refs([('Transform source data in Amazon Data Firehose', FH_DOCS + '/data-transformation.html'),
           ('Required parameters for data transformation', FH_DOCS + '/data-transformation-status-model.html'),
           ('Handle failure in data transformation', FH_DOCS + '/data-transformation-failure-handling.html')],
          VERIFIED_SPLIT),
     p(f'Comparing Kinesis with Kafka? See <a href="{KAFKA}#compare">Kinesis vs Kafka</a> on the Apache Kafka reference.'),
    ]
    return ('firehose-lambda', 'Firehose Lambda Transformation', blocks)


# (insert before this existing h2 id, [section builders])
PLAN = [
 ('firehose', [fundamentals_section, boto3_section, producers_section, consumers_section,
               spark_section, flink_section, managed_flink_section]),
 ('ops', [lambda_section]),
 ('faq', [practice_section]),
]


def apply_corrections(tpl):
    for old, new in CORRECTIONS:
        if new in tpl:
            continue
        if tpl.count(old) != 1:
            raise RuntimeError(f'correction anchor found {tpl.count(old)} times: {old[:80]!r}')
        tpl = tpl.replace(old, new)
    return tpl


def main():
    s, m, tpl = load(PAGE)
    tpl = apply_corrections(strip_generated(tpl))
    added = 0
    for anchor, builders in PLAN:
        html = ''.join(render(*b()) for b in builders)
        i = tpl.index(f'  <h2 id="{anchor}"')
        tpl = tpl[:i] + html + tpl[i:]
        added += len(builders)
    tpl, total = renumber(tpl)
    save(PAGE, s, m, tpl)
    print(f'{added} generated sections, {total} sections in total')


if __name__ == '__main__':
    main()
