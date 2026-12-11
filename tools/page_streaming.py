"""Generator for 'Streaming Kafka Kinesis Reference.html'. Safe to rerun.

1. applies the exact-text corrections in streaming/corrections.py
2. removes previously generated sections and inserts the current ones at their anchors
3. renumbers every h2 and rebuilds the contents box

Then run `python tools/build_site.py .` to re-theme the page and regenerate its static copy.
Plan, tracker and sources: tools/streaming/*.md
"""
import os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'streaming'))
from docmerge import load, save
import corrections
import sec_kafka_fundamentals, sec_kafka_internals, sec_kafka_clients, sec_kafka_semantics, sec_kafka_ops, sec_kafka_connect
import sec_spark_kafka, sec_spark_sinks, sec_moved

ROOT = os.path.dirname(HERE)
PAGE = os.path.join(ROOT, 'Streaming Kafka Kinesis Reference.html')
CODE = '<code style="background: #f7e1e8; padding: 2px 7px; border-radius: 6px; overflow-wrap: anywhere;">'

# (insert before this existing h2 id, [section builders])
PLAN = [
 ('compare', [sec_kafka_fundamentals.section, sec_kafka_internals.section, sec_kafka_clients.producer_section,
              sec_kafka_clients.consumer_section, sec_kafka_semantics.semantics_section,
              sec_kafka_semantics.partitioning_section, sec_kafka_semantics.practice_section,
              sec_kafka_ops.security_section, sec_kafka_ops.monitoring_section, sec_kafka_ops.practice_section,
              sec_kafka_connect.connect_section, sec_kafka_connect.schema_section, sec_kafka_connect.cdc_section,
              sec_kafka_connect.practice_section,
              sec_spark_kafka.setup_section, sec_spark_kafka.read_section, sec_spark_kafka.processing_section,
              sec_spark_sinks.sinks_section, sec_spark_sinks.cdc_delta_section, sec_spark_sinks.multisink_section,
              sec_spark_kafka.tuning_section, sec_spark_kafka.practice_section,
              sec_moved.flink_section,
              sec_moved.kinesis_section]),
]


def render(sid, title, blocks):
    body = ''.join(f'  {b}\n' for b in blocks).replace('<code>', CODE)
    return (f'  <h2 id="{sid}" style="font-size: 28px; color: #8a3716; margin: 40px 0 16px;">0. {title}</h2>\n'
            f'  <!--gen:{sid}-->\n{body}  <!--/gen:{sid}-->\n\n')


def strip_generated(tpl):
    """Remove sections this script inserted earlier (h2 plus its marked body)."""
    return re.sub(r'  <h2 id="([\w-]+)"[^>]*>[^<]*</h2>\n  <!--gen:\1-->.*?<!--/gen:\1-->\n\n', '', tpl, flags=re.S)


def renumber(tpl):
    heads = re.findall(r'<h2 id="([\w-]+)"([^>]*)>\d+\. ([^<]*)</h2>', tpl)
    for i, (sid, attrs, title) in enumerate(heads, 1):
        tpl = re.sub(rf'<h2 id="{sid}"[^>]*>\d+\. [^<]*</h2>',
                     lambda _: f'<h2 id="{sid}"{attrs}>{i}. {title}</h2>', tpl, count=1)
    links = ''.join(f'      <a href="#{sid}" style="text-decoration: none;">{i}. {title}</a>\n'
                    for i, (sid, _, title) in enumerate(heads, 1))
    first = tpl.index('      <a href="#')
    last = tpl.index('    </div>', first)
    return tpl[:first] + links + tpl[last:], len(heads)


KIN = 'AWS%20Kinesis%20Reference.html'
KSQL_INTRO = '<p style="font-size: 16px; line-height: 1.75;">Kafka\'s equivalent'


def move_out(tpl):
    """Remove the Kinesis material that moved to the Amazon Kinesis page on 2026-12-11. A no-op once done."""
    m = re.search(r'  <h2 id="kinesis"[^>]*>[^<]*</h2>\n(?!  <!--gen:kinesis-->)', tpl)
    if m:                                     # original sections 2 and 3, up to the Kafka section
        tpl = tpl[:m.start()] + tpl[tpl.index('  <h2 id="kafka"'):]
    m = re.search(r'(  <h2 id="firehose-ksqldb"[^>]*>)\d+\. Firehose Transforms &amp; ksqlDB(</h2>\n)(.*?)'
                  + re.escape(KSQL_INTRO), tpl, re.S)
    if m:                                     # keep the ksqlDB half under the same id
        moved = (f'  <p style="font-size: 16px; line-height: 1.75;">Firehose Lambda transformation, which used to open this section, '
                 f'is now on the <a href="{KIN}#firehose-lambda">Amazon Kinesis page</a>.</p>\n  ')
        tpl = (tpl[:m.start()] + m.group(1) + '0. ksqlDB: Stream SQL on Kafka' + m.group(2) + moved
               + tpl[m.end() - len(KSQL_INTRO):])
    return tpl


def main():
    s, m, tpl = load(PAGE)
    tpl = strip_generated(tpl)          # first, so correction anchors are adjacent again
    tpl = move_out(tpl)
    tpl = corrections.apply(tpl)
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
