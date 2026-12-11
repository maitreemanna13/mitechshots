"""The short section that replaces the Kinesis material moved to 'AWS Kinesis Reference.html' on 2026-12-11.

It keeps the old #kinesis and #kinesis-code links working: they land here and point to the new home.
"""
from ui import p, ul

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
