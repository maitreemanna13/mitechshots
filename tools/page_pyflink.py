"""Generator for 'PyFlink Reference.html'. Safe to rerun.

Since 2026-12-11 this page is the home of the Apache Flink with Kafka material (brief section 5). The page's
original eleven sections are kept; the generated sections are inserted next to the related originals.
The script removes previously generated sections, inserts the current ones and renumbers every h2.

Then run `python tools/build_site.py .` to re-theme the page and regenerate its static copy.
Code and recorded output: tools/streaming_code/flink_kafka (see record.py there).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'streaming'))
from docmerge import load, save
from page_streaming import render, strip_generated, renumber
import sec_flink_arch, sec_flink_setup, sec_flink_kafka, sec_flink_sinks, sec_flink_usecases, sec_flink_compare
import sec_flink_practice

ROOT = os.path.dirname(HERE)
PAGE = os.path.join(ROOT, 'PyFlink Reference.html')

# (insert before this existing h2 id, [section builders])
PLAN = [
 ('setup', [sec_flink_arch.architecture_section]),                 # after "Architecture"
 ('sql', [sec_flink_setup.setup_section]),                         # after "Setup"
 ('deploy', [sec_flink_kafka.kafka_section, sec_flink_sinks.sinks_section,
             sec_flink_usecases.usecases_section]),                # after "Connectors & Exactly-Once Sinks"
 ('faq', [sec_flink_compare.compare_section, sec_flink_practice.practice_section]),   # after "PyFlink vs Spark"
]


def main():
    s, m, tpl = load(PAGE)
    tpl = strip_generated(tpl)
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
