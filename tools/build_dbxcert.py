"""Databricks Data Engineer courses: Databricks Certified Data Engineer Associate and Professional.

Content: tools/dbxcert/ (formats in tools/awslib.py; plan and checklist in tools/dbxcert/TRACKER.md). The shared engine
(tools/certkit.py) builds the course pages; this module holds the Databricks settings and the pages only Databricks has:
  certifications/databricks-data-engineer/            hub: both courses and the shared material
  certifications/databricks-data-engineer/code/ ...   SQL & PySpark reference (dbxcert/code.txt), side-by-side SQL and PySpark
  certifications/databricks-data-engineer/tools/      eight interactive tools (dbxcert/assets/dbx.js)
Course homes stay at certifications/<slug>/ (build_certs.py with certkit.cert_pages), so saved plans, checklists, notes,
quiz history and the practice sets' question ids keep working.
"""
import os
import awslib
import certkit
from certkit import course_url, esc, inline, plain, stats, bank_records  # noqa: F401 (bank_records: used by build_site)

HERE = os.path.dirname(os.path.abspath(__file__))
SRC = awslib.Src(here=os.path.join(HERE, 'dbxcert'), exams=('dea', 'dep'), lab_costs=('free', 'paid', 'admin', 'sim'))

COURSES = [
    dict(key='dea', slug='databricks-data-engineer-associate', code='Data Engineer Associate', short='Associate', name='Databricks Data Engineer Associate',
         full='Databricks Certified Data Engineer Associate', nq=45, scored=45, minutes=90, track='devops', level='A', store='mt_dbxdea_v1',
         cert_name='Databricks Data Engineer Associate', official='https://www.databricks.com/learn/certification/data-engineer-associate',
         facts=[('Scored questions', '45, plus up to 10 unscored'), ('Time', '90 minutes'), ('Question type', 'Multiple choice, one answer'),
                ('Passing score', 'Not published'), ('Fee', 'USD 200 plus tax')]),
    dict(key='dep', slug='databricks-data-engineer-professional', code='Data Engineer Professional', short='Professional', name='Databricks Data Engineer Professional',
         full='Databricks Certified Data Engineer Professional', nq=60, scored=60, minutes=120, track='devops', level='P', store='mt_dbxdep_v1',
         cert_name='Databricks Data Engineer Professional', official='https://www.databricks.com/learn/certification/data-engineer-professional',
         facts=[('Scored questions', '60, plus possible unscored'), ('Time', '120 minutes'), ('Question type', 'Multiple choice, one answer'),
                ('Passing score', 'Not published'), ('Fee', 'USD 200 plus tax')], prof=True, accel=True),
]
for _c in COURSES:
    _c.update(
        mock_lead=(f'Full-length mock exams sized like the scored part of the exam: {_c["nq"]} questions in {_c["minutes"]} minutes, spread across the domains '
                   'by the official weights ({w}). The real exam may add unscored questions and its exact split varies. '
                   'No question appears in two mocks or in the practice questions.'),
        score_note=('the result is your raw percentage correct. Databricks does not publish a passing score and the real exam includes unscored questions, '
                    'so this percentage is a learning signal only: it is not an official score and does not predict a pass.'))

SHARED = 'certifications/databricks-data-engineer/'
# (label, where, path): where 'c' = the course's own page, 's' = shared page
TABS = [('Overview', 'c', ''), ('Study Plan', 'c', 'study-plan/'), ('Learn by Domain', 'c', 'learn/'), ('Quick Reference', 's', 'features/'),
        ('SQL & PySpark', 's', 'code/'), ('Compare Concepts', 's', 'compare/'), ('Hands-on Labs', 'c', 'labs/'),
        ('Scenario Practice', 'c', 'scenarios/'), ('Quizzes', 'c', 'quizzes/'), ('Mock Exams', 'c', 'mock-exams/'),
        ('Cheat Sheets', 's', 'cheat-sheets/'), ('My Progress', 'c', 'progress/')]
COST = {'free': ('Free Edition', 'Runs on Databricks Free Edition: serverless compute, no cloud account of your own and no charge.'),
        'paid': ('Paid workspace', 'Needs a trial or paid workspace for a feature Free Edition does not include. Costs depend on your plan: stop compute when done.'),
        'admin': ('Admin rights', 'Needs account, metastore or cloud admin rights. Do it only in a sandbox you control, never in a shared production account.'),
        'sim': ('No workspace needed', 'A design and reasoning exercise: nothing is created.')}
CATS = ['Platform and compute', 'Tables and storage', 'Ingestion', 'Transformation', 'Pipelines', 'Orchestration', 'Governance',
        'Security and privacy', 'Performance', 'Monitoring', 'DevOps', 'Sharing and federation', 'AI and BI']
CMP_ATTRS = [('purpose', 'Purpose'), ('use', 'Use it when'), ('how', 'How it works'), ('performance', 'Performance'), ('pricing', 'Cost'),
             ('limits', 'Limitations'), ('avoid', 'Avoid it when'), ('tip', 'Exam decision criteria')]
LAB_SAFETY = ('<div class="aw-safety rm-box" role="note"><h2>Before you start</h2><ul>'
              '<li><strong>Use your own workspace.</strong> Most labs run on <a href="https://www.databricks.com/learn/free-edition" rel="noopener" target="_blank">Databricks Free Edition</a>, '
              'which needs no cloud account and costs nothing. This site never asks for credentials or tokens and never creates anything for you.</li>'
              '<li><strong>Check the badge.</strong> “Free Edition” labs run there; “Paid workspace” labs need a feature Free Edition does not include; '
              '“Admin rights” labs need account or cloud admin access; “No workspace needed” labs are design exercises.</li>'
              '<li><strong>Keep data synthetic.</strong> Every lab generates its own sample data. Never load real personal data into a practice workspace.</li>'
              '<li><strong>Clean up.</strong> Each lab ends with DROP statements for what it created; stop clusters or warehouses you started on a paid workspace.</li></ul></div>')

GROUPS = [('read-write', 'Reading and writing data'), ('clean', 'Cleaning, columns and types'), ('joins', 'Joins and set operations'),
          ('aggregate', 'Aggregation and deduplication'), ('windows', 'Window functions'), ('semi', 'Semi-structured data'),
          ('delta-dml', 'Delta DML, MERGE and maintenance'), ('streaming', 'Streaming and Auto Loader'), ('pipelines', 'Spark Declarative Pipelines'),
          ('governance', 'Governance SQL'), ('testing', 'Testing and quality')]
GROUP = dict(GROUPS)
TOOLS = [('delta-log', 'Delta transaction log visualizer'), ('scd2', 'SCD Type 2 visualizer'), ('uc-perms', 'Unity Catalog permission explorer'),
         ('ingest', 'Ingestion method selector'), ('watermark', 'Watermark and late data visualizer'), ('optimize', 'Delta optimization advisor'),
         ('job-dag', 'Job dependency simulator'), ('dbx-cost', 'Compute cost estimator')]


# ---------------------------------------------------------------- SQL & PySpark reference (code.txt)
def code_items():
    """@@ id | Title | group | feature ids | objectives (A3.1, P1.12)  then lesson tags."""
    out = []
    for (cid, title, group, feats, objs), body in awslib.items(awslib.read('code.txt', SRC), 5, 'code.txt'):
        assert group in GROUP, (cid, 'unknown group', group)
        parts = awslib.parts_of(body, awslib.TOPIC_TAGS, cid)
        assert any(t == 'what' for t, _, _ in parts), (cid, 'needs %what')
        out.append({'id': cid, 'title': title, 'group': group, 'svcs': awslib.split_list(feats), 'tasks': awslib.split_list(objs),
                    'parts': parts, 'x': awslib.as_dict(parts)})
    ids = [x['id'] for x in out]
    assert len(ids) == len(set(ids)), sorted({i for i in ids if ids.count(i) > 1})
    return out


def code_url(site, cid):
    x = next((c for c in site.code if c['id'] == cid), None)
    return f'{SHARED}code/{x["group"]}/#{cid}' if x else None


def code_title(site, cid):
    x = next(c for c in site.code if c['id'] == cid)
    return 'SQL & PySpark: ' + plain(x['title'])


def tool_url(site, i):
    return f'{SHARED}tools/#{i}' if i in dict(TOOLS) else None


def tool_title(site, i):
    return dict(TOOLS)[i]


def build_code(site):
    F = site.F
    base = SHARED + 'code/'
    by = {g: [x for x in site.code if x['group'] == g] for g, _ in GROUPS}
    rows = [('All topics', base, None)] + [(n, f'{base}{g}/', [(plain(x['title']), f'{base}{g}/#{x["id"]}') for x in by[g]]) for g, n in GROUPS if by[g]]
    side = lambda u: site.side(None, F.tab['SQL & PySpark'], rows, u)
    nchk = sum(1 for x in site.code if x['x'].get('check') or x['x'].get('exercise'))
    lst = ''.join(f'<section class="aw-cmpgrp" id="{g}"><h2><a href="{base}{g}/">{esc(n)}</a></h2><ul class="aw-cmplist">'
                  + ''.join(f'<li><a href="{base}{g}/#{x["id"]}">{inline(x["title"])}</a></li>' for x in by[g]) + '</ul></section>'
                  for g, n in GROUPS if by[g])
    body = (f'<h1 class="display">SQL &amp; PySpark for Databricks data engineers</h1><p class="lead">{len(site.code)} topics with the SQL and the PySpark side by side, '
            'most with a small sample input and the expected result, and the mistakes that cost marks. '
            f'{nchk} end with an exercise or a knowledge check: predict the output, find the bug, fill the blank or translate between SQL and PySpark.</p>'
            '<div class="aw-note rm-box"><p><strong>About the examples.</strong> They use Databricks SQL and the PySpark DataFrame API with Unity Catalog '
            'three-level names. They share one banking dataset in <code>main.bank</code>: replace it with a catalog and schema you can write to (in Free Edition, usually <code>workspace</code>). '
            'Topics whose description says “tested” were run on Apache Spark 3.5 before publishing; the rest were checked against the official documentation, not executed.</p></div>' + lst + site.reviewed())
    desc = f'{len(site.code)} SQL and PySpark topics for the Databricks Data Engineer exams, side by side, with sample data, expected output and exercises.'
    site.frame(None, base, f'SQL & PySpark reference for Databricks data engineers · {site.ns["SITE"]}', desc, F.tab['SQL & PySpark'], body,
               [(F.name, F.shared), ('SQL & PySpark', base)], side=side(base), toc=[(n, g) for g, n in GROUPS if by[g]],
               ld_obj=site.resource('SQL & PySpark reference', desc, base, 'ItemList', numberOfItems=len(site.code)))
    site.add(base, 'tools/dbxcert/code.txt', 'SQL & PySpark reference', desc, ['Databricks', 'SQL', 'PySpark'])
    for g, n in GROUPS:
        if not by[g]:
            continue
        u = f'{base}{g}/'
        secs = ''.join(site.topic_html(x, u + '#' + x['id'], f't:code/{x["id"]}', next(iter(F.by_key)), 'h2') for x in by[g])
        body = (f'<span class="kicker">SQL &amp; PySpark</span><h1 class="display">{esc(n)}</h1>'
                f'<p class="lead">{len(by[g])} topics. Each shows the SQL and the PySpark side by side; exercises check your answer straight away.</p>{secs}' + site.reviewed())
        desc = f'{n} in Databricks SQL and PySpark: ' + ', '.join(plain(x['title']) for x in by[g])
        site.frame(None, u, f'{n}: SQL and PySpark on Databricks · {site.ns["SITE"]}', desc[:300], F.tab['SQL & PySpark'], body,
                   [(F.name, F.shared), ('SQL & PySpark', base), (n, u)], side=side(u), toc=[(plain(x['title']), x['id']) for x in by[g]],
                   ld_obj=site.resource(n, desc[:300], u, 'TechArticle', headline=f'{n} in SQL and PySpark'))
        site.add(u, 'tools/dbxcert/code.txt', f'SQL & PySpark: {n}', desc, ['Databricks', 'SQL', 'PySpark', n])


# ---------------------------------------------------------------- tools and hub
def build_tools(site):
    F = site.F
    u = SHARED + 'tools/'
    rows = [('Compare any features', SHARED + 'compare/', None), ('Exam requirement decoder', SHARED + F.decoder_path, None),
            ('Interactive tools', u, [(n, f'{u}#{i}') for i, n in TOOLS])]
    secs = ''.join(f'<section class="aw-tool rm-box" id="{i}" data-tool="{i}"><h2>{n}</h2><div class="aw-toolbody"><noscript>This tool needs JavaScript.</noscript></div></section>'
                   for i, n in TOOLS)
    body = ('<h1 class="display">Interactive Databricks tools</h1><p class="lead">Eight tools that run in your browser: nothing is sent anywhere and nothing '
            'connects to a workspace. They model the rules the exams test (how the Delta log builds a snapshot, how SCD Type 2 rows change, how privileges inherit, '
            'how a watermark drops late data) so you can try cases quickly. They are study aids: confirm behaviour in the official documentation.</p>'
            + secs + '<p class="py-doc">Official documentation: <a href="https://docs.databricks.com/aws/en/delta/" rel="noopener" target="_blank">Delta Lake</a> · '
            '<a href="https://docs.databricks.com/aws/en/data-governance/unity-catalog/manage-privileges/" rel="noopener" target="_blank">Unity Catalog privileges</a> · '
            '<a href="https://docs.databricks.com/aws/en/structured-streaming/watermarks" rel="noopener" target="_blank">Watermarks</a> · '
            '<a href="https://www.databricks.com/product/pricing" rel="noopener" target="_blank">Databricks pricing</a></p>' + site.reviewed())
    desc = ('Free interactive Databricks tools: Delta log and SCD Type 2 visualizers, Unity Catalog permission explorer, ingestion selector, '
            'watermark visualizer, Delta optimization advisor, job dependency simulator and a compute cost estimator.')
    site.frame(None, u, f'Interactive Databricks tools: Delta log, SCD2, permissions, watermarks · {site.ns["SITE"]}', desc, F.tab['Compare Concepts'], body,
               [(F.name, F.shared), ('Interactive tools', u)], side=site.side(None, F.tab['Compare Concepts'], rows, u), toc=[(n, i) for i, n in TOOLS],
               ld_obj=site.resource('Interactive Databricks tools', desc, u, 'WebApplication', applicationCategory='EducationalApplication', operatingSystem='Any'))
    site.add(u, 'tools/dbxcert/assets/dbx.js', 'Interactive Databricks tools', desc, ['Databricks', 'Delta', 'SCD', 'tools'])


def shared_hub(site):
    F = site.F
    u = F.shared
    cards = ''.join(f'<a class="pr-card" href="{course_url(c)}"><span class="lvl lvl-{3 if c.get("prof") else 2}">{c["short"]}</span><strong>{esc(c["full"])}</strong>'
                    f'<span>{stats(site, c)["topics"]} lessons · {stats(site, c)["unique"]} questions · {stats(site, c)["mocks"]} full mocks · {stats(site, c)["labs"]} labs</span></a>'
                    for c in F.courses)
    links = [('Feature directory (quick reference)', 'features/'), ('SQL & PySpark reference', 'code/'), ('Compare concepts', 'compare/'),
             ('Exam requirement decoder', F.decoder_path), ('Cheat sheets', 'cheat-sheets/'), ('Interactive tools', 'tools/')]
    body = ('<h1 class="display">Databricks Data Engineer</h1><p class="lead">Two unofficial certification courses and the reference they share. '
            'Start with the Associate unless you already build production pipelines on Databricks; the Professional course links back to Associate lessons '
            'instead of repeating them.</p>'
            f'<div class="pr-cards">{cards}</div><h2>Shared by both courses</h2><ul class="aw-cmplist">' + ''.join(f'<li><a href="{u}{p}">{n}</a></li>' for n, p in links) + '</ul>'
            '<h2>Already on MiTechShots</h2><p>The courses link to the longer guides where they go deeper: '
            '<a href="Spark%20Databricks%20Reference.html">Spark &amp; Databricks</a>, <a href="Databricks%20Advanced%20Reference.html">Databricks Advanced</a>, <a href="Apache%20Spark%20Reference.html">Apache Spark</a> and the '
            '<a href="Delta%20Lake%20Reference.html">Delta Lake guide</a>.</p>' + site.reviewed())
    desc = 'Databricks Certified Data Engineer Associate and Professional preparation: courses, feature directory, SQL and PySpark, comparisons, cheat sheets and tools.'
    site.frame(None, u, f'Databricks Data Engineer: courses and reference · {site.ns["SITE"]}', desc, F.tab['Overview'], body,
               [(F.name, u)], ld_obj=site.resource('Databricks Data Engineer courses', desc, u, 'ItemList', numberOfItems=2))
    site.add(u, 'tools/build_dbxcert.py', 'Databricks Data Engineer courses', desc, ['Databricks', 'Data Engineer'])


def _svc_extra(site, fid):
    xs = [x for x in site.code if fid in x['svcs']]
    return [f'<a href="{code_url(site, xs[0]["id"])}">SQL &amp; PySpark ({len(xs)})</a>'] if xs else []


def _index_extra(site):
    return ([{'t': plain(x['title']), 'k': 'SQL & PySpark · ' + GROUP[x['group']], 'u': code_url(site, x['id']), 'w': ' '.join(x['svcs'])} for x in site.code]
            + [{'t': n, 'k': 'Interactive tool', 'u': f'{SHARED}tools/#{i}', 'w': ''} for i, n in TOOLS])


T = dict(
    unofficial=('<p class="qz-disclaimer aw-unofficial" role="note"><strong>Unofficial study material.</strong> MiTechShots is not affiliated with or endorsed by Databricks. '
                'Exam details are summarised from the official Databricks exam guides; always confirm them on the Databricks certification site.</p>'),
    courses='Databricks Data Engineer courses', svc_guide='Feature guide', full_ref='Full reference', svc_quiz='Practice quiz',
    example='Worked example', scenario='Practical scenario', svcs_label='Features:', task_title='Exam objective', unit='objective', tasks_label='Exam objectives:',
    svc_find='Find a feature', svc_find_ph='Name, keyword or former name', svc_h1='Databricks feature directory',
    svc_lead=('{n} Databricks features in {cats} categories, each with its purpose, which exam covers it, the exam objectives it serves, its current and former names, '
              'keywords and links to a practice quiz and the official documentation. {guides} have a full feature guide here and {cards} link to an existing MiTechShots guide.'),
    svc_desc='Quick reference to {n} Databricks features for the Data Engineer Associate and Professional exams: purpose, current and former names, exam relevance, guides and quizzes.',
    svc_title='Databricks feature directory for data engineers', svc_tab='Quick Reference', svc_crumb='Feature directory', svc_topic='features',
    svc_kicker='feature guide', svc_qcount='Practice questions on this feature:', svc_related='Related features',
    svc_page_desc='{name} for Databricks data engineers: {purpose} How it works, when to use it, limits and exam traps.',
    svc_page_title='Databricks Data Engineer feature guide', svc_kind='Databricks feature', svc_word='Feature',
    cmp_tab='Compare Concepts', cmp_h1='Compare Databricks concepts', cmp_crumb='Compare concepts', rows0='Compare any features',
    pick_h2='Compare any two or three features', pick_p='Pick features to see them side by side. {n} features have comparison data.', pick_label='Feature',
    cmp_lead=('{n} side-by-side comparisons of the features and techniques the exams ask you to choose between, each with a decision table of scenarios. '
              'Use the picker for any other pair, the <a href="{dec}">exam requirement decoder</a> to read requirements, and the <a href="{tools}">interactive tools</a> to try cases.'),
    cmp_desc='{n} Databricks comparisons for the Data Engineer exams (Auto Loader or COPY INTO, streaming table or materialized view, liquid clustering or partitioning and more), with decision tables and exam traps.',
    cmp_title='Compare Databricks concepts: decision tables for data engineers', cmp_group='comparisons', cmp_group_desc='Databricks comparisons',
    dec_name='Exam requirement decoder', dec_fit='Features that can fit:', dec_bad='Misleading options', dec_reason='Reasoning',
    dec_ph='A data engineer must load new files every hour with the least maintenance ...',
    dec_lead=('{n} requirement phrases that decide Databricks exam answers. For each: what it really means, which features can fit, the conditions that change the choice, '
              'and the options that look right but are not. Weigh every requirement in the question rather than matching one word to one feature.'),
    dec_desc='Decode Databricks exam requirements such as least maintenance, exactly once, incremental, near real time and least privilege: {n} phrases with features, conditions and traps.',
    dec_title='Databricks exam requirement decoder: reading questions', dec_crumb='Requirement decoder', dec_ld='Databricks exam requirement decoder', dec_kind='Exam requirement',
    lab_safety=LAB_SAFETY,
    lab_lead=('. Each has an objective, a diagram, prerequisites, time, what it needs (Free Edition or more), steps with SQL and Python, expected results, '
              'validation, troubleshooting, cleanup and a knowledge check.'),
    lab_desc='{n} hands-on Databricks labs for the {code} exam, most on Free Edition, with SQL and Python steps, validation and cleanup.', perms_lang='sql Privileges needed',
    tools_name='Interactive tools', tools_btn='Interactive tools',
    ch_lead=('short, printable sheets: SQL and PySpark syntax, ingestion, Lakeflow Jobs and pipelines, Delta optimization, Unity Catalog privileges, '
             'CI/CD, troubleshooting, renamed features and last-day revision. Use Print to save one as a PDF.'),
    ch_ph='e.g. Auto Loader, MERGE, GRANT',
    ch_desc='{n} printable Databricks Data Engineer cheat sheets for the Associate and Professional exams, including renamed features and last-day revision.',
    arch_label='Design:',
    scen_lead=('Choose your answer and submit: then you see why it is right, why each other option is wrong, the design reasoning, the exam keywords and links to the lesson, '
               'the feature guide and the official documentation.'),
    quiz_multi='',
    search_title='Search the Databricks Data Engineer courses', search_ph='Search features, lessons, code and labs ( / )')

DBX = certkit.Family(
    key='dbx', name='Databricks Data Engineer', brand='Databricks', src=SRC, srcdir='tools/dbxcert', svc_file='features', svc_path='features/',
    decoder_path='compare/requirements/', builder='tools/build_dbxcert.py',
    lab_notebooks=True,
    checked='17 December 2026', modified='2026-12-17', modified_iso='2026-12-17',
    shared=SHARED, docs='https://docs.databricks.com/aws/en/', courses=COURSES, tabs=TABS, cost=COST, cats=CATS, cmp_attrs=CMP_ATTRS,
    lang={'bash': 'Databricks CLI', 'json': 'JSON', 'yaml': 'YAML', 'python': 'Python', 'text': 'Text', 'sql': 'SQL', 'scala': 'Scala'}, cli_lang='bash',
    cli_note=('<p class="py-where">Shown for reference; run it only against your own workspace. Never put tokens or passwords in code: '
              'use OAuth, a secret scope or environment variables.</p>'),
    limits_main=True, track='devops', store='mt_dbxarch_v1', body_cls='dbx-page ', css=['assets/aws.css', 'assets/dbxcert.css'], js=['assets/aws.js', 'assets/dbxcert.js'],
    js_cfg={'arLabel': 'Recommended fix', 'ck': 'mt_dbx_course', 'def': 'dea', 'sk': 'mt_dbxscen_v1', 'mk': 'mt_dbxmock_v1', 'pk': 'mt_dbxplan_v1',
            'scoreNote': 'Databricks does not publish a passing score, so this percentage is a learning signal, not an official score or a prediction of a pass.'},
    assets=[('awscert/assets/aws.css', 'assets/aws.css'), ('awscert/assets/aws.js', 'assets/aws.js'),
            ('dbxcert/assets/dbx.css', 'assets/dbxcert.css'), ('dbxcert/assets/dbx.js', 'assets/dbxcert.js')], index='assets/dbx-index.json',
    data_dir='assets/dbxcert/', mock_multi=0, last_day={'dea': 'associate-last-day', 'dep': 'professional-last-day'},
    levels={'dea': {'Easy': 'Beginner', 'Medium': 'Intermediate', 'Hard': 'Advanced'}, 'dep': {'Easy': 'Intermediate', 'Medium': 'Advanced', 'Hard': 'Advanced'}},
    svc_extra=_svc_extra, index_extra=_index_extra, T=T,
    extra_refs={'code': code_url, 'tool': tool_url}, extra_titles={'code': code_title, 'tool': tool_title}, extra_data={'code': code_items})


def build(ns):
    """Returns (pages, search rows). prepare() runs first so build_certs can use the course pages and the question bank."""
    site = ns['DBX_SITE']
    shared_hub(site)
    build_code(site)
    build_tools(site)
    certkit.build_common(site)
    return site.pages, site.search


def prepare(ns):
    """Read and check all content and write the question data (before the quiz bank and certification pages are built)."""
    import cert_practice, certs
    site = certkit.prepare(ns, DBX, {'dea': cert_practice.DATABRICKS['questions'], 'dep': certs.DBX_SET['questions']})
    for x in site.code:
        bad = [f for f in x['svcs'] if f not in site.svc]
        assert not bad, (x['id'], 'unknown features', bad)
    return site
