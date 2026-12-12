"""Generator for the three cross-technology pages of the streaming reference. Safe to rerun. Run it after the Kafka, Kinesis
and PyFlink generators, because the learning map counts the questions on those pages.

  Streaming Architecture Reference.html     comparisons, six projects, capacity planning (brief sections 10, 11, 13)
  Streaming Troubleshooting Reference.html  35 simulated production scenarios (brief section 12)
  Streaming Interview Reference.html        learning map, interview and practice questions, revision (brief sections 14, 15)

The pages are fully generated. A missing page starts as a copy of 'AWS MSK Reference.html', of which only the shell
(head, navigation, fonts) is kept. Then run `python tools/build_site.py .`, which reads the GUIDES list for the title,
the description and the track. Code and recorded output: tools/streaming_code/{capacity,project_*}.
"""
import os
import re
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'streaming'))
from docmerge import load, save
from page_streaming import render, renumber
from ui import *
from ui import INTERVIEW
import bundle
import scenario
import sec_compare_a, sec_compare_b, sec_projects, sec_capacity
import practice, sec_interview, sec_practice_arch, sec_coding, sec_revision
import sec_scen_kafka, sec_scen_spark, sec_scen_flink_aws

ROOT = os.path.dirname(HERE)
SHELL = os.path.join(ROOT, 'AWS MSK Reference.html')
ARCH = 'Streaming%20Architecture%20Reference.html'
TOC_LINK = '      <a href="#{}" style="text-decoration: none;">0. {}</a>\n'


def intro_section():
    rows = [[str(n), f'<a href="#{sid}">{title}</a>', group, sym] for n, sid, title, group, sym in sorted(scenario.ALL)]
    b = [callout('Simulated incidents', 'These 35 incidents are teaching examples. They did not happen at a named company, and the logs and metrics in them are made up to match how the '
                 'systems behave. Error names and settings are real and were checked against the product documentation or the source jars.', 'warn'),
         p('Start from the symptom you see, then open the scenario. Each one has the same structure: context, symptoms, evidence, possible causes, investigation, root cause, mitigation, permanent fix, '
           'settings, prevention, monitoring, and an interview-ready answer.'),
         h3('A method that works for every incident'),
         scenario.ol(['<strong>Protect the data first.</strong> Check how long the source still keeps the unread records. This sets your real deadline.',
                      '<strong>Find the first component that is wrong.</strong> Compare the records in and out of each stage. Lag in stage three is often caused by stage four.',
                      '<strong>Ask what changed.</strong> Look for deployments, traffic, schema changes, quotas, credentials and certificates near the start time.',
                      '<strong>Mitigate, then fix.</strong> Write down every manual step. It becomes the runbook.',
                      '<strong>Reconcile before you close.</strong> Compare counts and totals between source and target. "The job is green" does not prove that the data is right.']),
         '<span id="scenario-index"></span>' + h3('All 35 scenarios'),
         table(['No.', 'Scenario', 'Area', 'First symptom'], rows),
         note(f'Comparison tables, six complete projects and the capacity planner are on the <a href="{ARCH}">Streaming Architecture page</a>. Short troubleshooting questions are in the <a href="{INTERVIEW}#trouble-practice">practice set</a>.')]
    return ('find-scenario', 'Find Your Incident', b)


def download_note():
    n, kb = bundle.build()
    return callout('Download the examples', f'<a href="{bundle.URL}" download>streaming-examples.zip</a> ({n} files, {kb} KB) holds the tested examples, projects and job files of these pages, '
                   'with a README that says what each folder needs. Many run with Python alone. Nothing in it has run against a Kafka broker or an AWS account.', 'key')


def arch_sections():
    secs = [f() for mod in (sec_compare_a, sec_compare_b, sec_projects, sec_capacity) for f in mod.SECTIONS]
    secs[0][2].append(note(f'Test yourself: practice questions on <a href="{INTERVIEW}#compare-practice">comparisons</a>, <a href="{INTERVIEW}#project-practice">projects</a> and '
                           f'<a href="{INTERVIEW}#capacity-practice">capacity</a>, and <a href="{INTERVIEW}">interview questions for six roles</a>.'))
    secs[0][2].append(download_note())
    return secs


def trouble_sections():
    scenario.ALL.clear()
    secs = [f() for mod in (sec_scen_kafka, sec_scen_spark, sec_scen_flink_aws) for f in mod.SECTIONS]
    assert sorted(x[0] for x in scenario.ALL) == list(range(1, 36)), 'scenarios 1-35 expected'
    return [intro_section()] + secs                # the index needs the finished list



def questions_on(name):
    """{section id: number of questions} on a built page, so the learning map shows real counts."""
    _, _, tpl = load(os.path.join(ROOT, name))
    parts = re.split(r'<h2 id="([\w-]+)"', tpl)
    return {sid: len(re.findall(r'>Q\d+</strong>', body)) for sid, body in zip(parts[1::2], parts[2::2])}


def interview_sections():
    practice.COUNTS.clear()
    practice.KINDS.clear()
    secs = [f() for f in sec_interview.SECTIONS + sec_practice_arch.SECTIONS + [sec_coding.coding_section, sec_revision.revision_section]]
    next(x for x in secs if x[0] == 'coding-practice')[2].append(download_note())
    counts = {sid: sum(c.values()) for sid, c in practice.COUNTS.items()}
    for name in ('Streaming Kafka Kinesis Reference.html', 'AWS Kinesis Reference.html', 'PyFlink Reference.html', 'Streaming Architecture Reference.html'):
        counts.update(questions_on(name))
    counts['capacity-exercises'] = counts['capacity-results']
    return [sec_revision.map_section(counts)] + secs


PAGES = [
 ('Streaming Architecture Reference.html', 'Streaming Architecture: Choose, Build and Size',
  'Comparisons of Kafka, Kinesis, Firehose, Spark and Flink, six end-to-end projects with code, and a capacity planner with AWS prices for Mumbai.', arch_sections),
 ('Streaming Troubleshooting Reference.html', 'Streaming Troubleshooting: 35 Production Scenarios',
  'Simulated incidents for Kafka, Spark, Flink, Kinesis and Firehose, from the first symptom to the root cause, the fix and the prevention.', trouble_sections),
 ('Streaming Interview Reference.html', 'Streaming Interview Questions and Practice',
  'Sixty interview questions for six roles, practice sets with explained answers, coding exercises with tested solutions, and quick revision notes.', interview_sections),
]


def whole_words(html):
    """Keep first-column labels whole; the site style may break them in the middle. Cells with code may still break."""
    return re.sub(r'(<sc-raw-tr><sc-raw-td style=")([^"]*">)(?!(?:(?!</sc-raw-td>).)*<code)', r'\1overflow-wrap: normal; word-break: normal; \2', html)


def build(name, title, intro, sections):
    path = os.path.join(ROOT, name)
    if not os.path.exists(path):
        shutil.copyfile(SHELL, path)
    s, m, tpl = load(path)
    tpl = re.sub(r'(<h1 [^>]*>).*?</h1>\n(\s*<p [^>]*>).*?</p>', lambda x: f'{x.group(1)}{title}</h1>\n{x.group(2)}{intro}</p>', tpl, count=1, flags=re.S)
    secs = sections()
    first = tpl.index('      <a href="#')
    toc_end = tpl.index('    </div>', first)
    body = tpl.index('  <h2 id="', toc_end)
    end = tpl.index('</doc-page>', body)
    tpl = (tpl[:first] + ''.join(TOC_LINK.format(sid, t) for sid, t, _ in secs) + tpl[toc_end:body]
           + whole_words(''.join(render(*x) for x in secs)) + tpl[end:])
    tpl, total = renumber(tpl)
    save(path, s, m, tpl)
    print(f'{name}: {total} sections')


def main():
    for page in PAGES:
        build(*page)


if __name__ == '__main__':
    main()
