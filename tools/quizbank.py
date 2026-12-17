"""Reusable question bank for the Quiz centre (quizzes/).

One record per question, with the metadata the brief asks for. A question can appear in several places:
its technology quiz, the mixed and daily quizzes, a certification's practice and the dashboard's bookmarks.

Existing practice sets (quiz_sql.py, quiz_python.py, cert_practice.py, certs.py) stay as they are, and their pages keep working.
Their questions are adapted into the bank with stable ids (<set slug>-NN), so the new pages share them without copying.

Fields:
  id, tech, topic, subtopic, level (Beginner/Intermediate/Advanced), type, q (HTML), options, answer (list of indexes),
  explain (HTML), code, article (guide file, section anchor or None), roles, certs, domain (exam domain), secs (estimated seconds),
  review ('verified' = the answer was checked by running code; 'reviewed' = checked by hand), updated (YYYY-MM-DD).
Types: single, multi, tf, code (what does this print or return), sql (SQL interpretation), scenario (production scenario),
design (architecture decision).
"""
import html as _html

TYPES = {'single': 'Single choice', 'multi': 'Multiple answers', 'tf': 'True or false', 'code': 'Code output',
         'sql': 'SQL interpretation', 'scenario': 'Production scenario', 'design': 'Architecture decision'}
LEVELS = ['Beginner', 'Intermediate', 'Advanced']
UPDATED = '2026-12-05'
BASE_SECS = {'tf': 25, 'single': 45, 'multi': 60, 'code': 75, 'sql': 75, 'scenario': 90, 'design': 90}


def Q(id, topic, level, type, q, options, answer, explain, code='', art=None, sub='', roles=(), certs=(), domain='', check=None):
    """Author a new question. options=None for true/false; answer is an index, or a list of indexes for multi."""
    if type == 'tf':
        options = ['True', 'False']
    return dict(id=id, topic=topic, subtopic=sub, level=level, type=type, q=q, options=list(options),
                answer=sorted(answer) if isinstance(answer, (list, tuple)) else [answer], explain=explain, code=code,
                article=art, roles=list(roles), certs=list(certs), domain=domain, check=check,
                secs=BASE_SECS[type] + (15 if level == 'Advanced' else 0), review='verified' if check else 'reviewed',
                updated=UPDATED)


# ------------------------------------------------------------------ technologies (configuration: add a tech here)
TECHS = [
    dict(slug='sql', name='SQL', track='de', roles=['Data Engineer', 'Analytics Engineer', 'Data Analyst'],
         guide=('SQL Interview Questions Reference.html', 'SQL interview questions'),
         title='SQL quiz: free online SQL practice questions with answers',
         desc='Free SQL quiz with explained answers: NULLs, joins, window functions, aggregation and query performance. '
              'Pick a difficulty and a topic, then practise or take a timed test.',
         intro='SQL questions on the behaviour that trips people up in interviews and in production: NULL logic, join fan-out, '
               'window frames, grouping and sargable filters. Most "what does this return" answers were checked by running the query.'),
    dict(slug='python', name='Python', track='ds', roles=['Data Engineer', 'Python Developer', 'Data Scientist'],
         guide=('Python Reference.html', 'Python guide'),
         title='Python quiz: free Python practice questions with answers',
         desc='Free Python quiz with explained answers: core syntax, functions, OOP, generators, exceptions, pandas and NumPy. '
              'Every "what does this print" answer was checked by running the code.',
         intro='Python questions on references, mutable defaults, closures, classes, generators, exceptions, pandas and NumPy. '
               'Every "what does this print" answer was checked by running the code.'),
    dict(slug='pyspark', name='PySpark', track='de', roles=['Data Engineer', 'Big Data Engineer'],
         guide=('Spark Databricks Reference.html', 'Spark and Databricks guide'),
         title='PySpark quiz: free Spark practice questions with answers',
         desc='Free PySpark quiz with explained answers: transformations, joins, window functions, partitioning, skew, '
              'caching and Structured Streaming. Output questions were checked on Spark 3.5.',
         intro='PySpark questions on lazy evaluation, joins, NULL handling, window frames, shuffles, skew, memory and streaming. '
               'Every "what does this print" answer was checked by running it on Spark 3.5.'),
    dict(slug='databricks', name='Databricks', track='devops', roles=['Data Engineer', 'Databricks Engineer', 'Data Architect'],
         guide=('Databricks Advanced Reference.html', 'Databricks advanced guide'),
         title='Databricks quiz: free Databricks practice questions with answers',
         desc='Free Databricks quiz with explained answers: Delta Lake, Unity Catalog, Auto Loader, Lakeflow, jobs, '
              'performance and governance. Includes certification-style scenario questions.',
         intro='Databricks questions on Delta Lake, Unity Catalog, Auto Loader, Lakeflow pipelines and jobs, performance and '
               'governance. Many are scenario questions from the certification practice sets.'),
    dict(slug='aws', name='AWS', track='cloud', roles=['Data Engineer', 'Cloud Engineer', 'Solutions Architect'],
         guide=('AWS Reference.html', 'AWS guide'),
         title='AWS quiz: free AWS data and architecture practice questions',
         desc='Free AWS quiz with explained answers: S3, Glue, Kinesis, Redshift, Lambda, IAM, networking, resilience and cost. '
              'Scenario questions in the style of the AWS certifications.',
         intro='AWS scenario questions on storage, ingestion, analytics, security, networking, resilience and cost, drawn from the '
               'Data Engineer and Solutions Architect practice sets.'),
    dict(slug='kafka', name='Kafka', track='adv', roles=['Data Engineer', 'Streaming Engineer'],
         guide=('Streaming Kafka Kinesis Reference.html', 'Streaming, Kafka and Kinesis guide'),
         title='Kafka quiz: free Apache Kafka practice questions with answers',
         desc='Free Apache Kafka quiz with explained answers: partitions, ordering, consumer groups, offsets, delivery '
              'guarantees, replication, compaction and production troubleshooting.',
         intro='Kafka questions on partitions and ordering, consumer groups and rebalances, offsets, delivery guarantees, '
               'replication, compaction and the incidents you meet in production.'),
    dict(slug='airflow', name='Airflow', track='devops', roles=['Data Engineer', 'Platform Engineer'],
         guide=('Apache Airflow Reference.html', 'Apache Airflow guide'),
         title='Airflow quiz: free Apache Airflow practice questions with answers',
         desc='Free Apache Airflow quiz with explained answers: DAGs, scheduling, catchup, operators, XCom, sensors, assets, '
              'retries and deployment, written for Airflow 3.',
         intro='Airflow questions on DAG design, scheduling and data intervals, catchup and backfills, operators, XCom, sensors, '
               'assets, retries and idempotency. Written for Airflow 3; differences from 2.x are called out.'),
    dict(slug='data-architecture', name='Data architecture', track='adv', roles=['Data Architect', 'Lead Data Engineer', 'Senior Data Engineer'],
         guide=('Data Architect Reference.html', 'Data architect guide'),
         title='Data architecture quiz: lakehouse, modelling and design questions',
         desc='Free data architecture quiz with explained answers: lakehouse and medallion, Lambda and Kappa, data mesh, '
              'dimensional modelling, SCDs, CDC, table formats and governance.',
         intro='Architecture decision questions: lakehouse and medallion layers, batch versus streaming, data mesh, dimensional '
               'modelling, slowly changing dimensions, CDC, open table formats, governance and data quality.'),
    dict(slug='generative-ai', name='Generative AI', track='genai', roles=['AI Engineer', 'Data Engineer', 'ML Engineer'],
         guide=('Generative AI Reference.html', 'Generative AI guide'),
         title='Generative AI quiz: LLM, RAG and prompting questions with answers',
         desc='Free generative AI quiz with explained answers: tokens and context windows, prompting, embeddings, RAG, '
              'tool use, evaluation, cost and safety, for engineers building with LLMs.',
         intro='Generative AI questions for engineers: tokens and context, prompting, structured output, embeddings and vector '
               'search, retrieval-augmented generation, tool use, evaluation, cost and guardrails.'),
]
TECH = {t['slug']: t for t in TECHS}
MIXED = dict(slug='mixed', name='Mixed technical quiz', track='de',
             title='Mixed data engineering quiz: SQL, Spark, Kafka, AWS and more',
             desc='A free mixed technical quiz across SQL, Python, PySpark, Databricks, AWS, Kafka, Airflow, data architecture '
                  'and generative AI, with explained answers. Includes a daily quiz and a weekly challenge.',
             intro='Questions from every technology in the quiz centre, shuffled together, the way interviews jump between topics. '
                   'The daily quiz and the weekly challenge are picked from here.')

# ------------------------------------------------------------------ existing practice sets -> bank
SET_TECH = {'sql-fundamentals': 'sql', 'python-fundamentals': 'python', 'python-oop-advanced': 'python',
            'python-for-data-engineers': 'python', 'numpy-pandas': 'python',
            'databricks-data-engineer-associate': 'databricks', 'databricks-data-engineer-professional': 'databricks',
            'aws-data-engineer-associate': 'aws', 'aws-solutions-architect-associate': 'aws',
            'aws-solutions-architect-professional': 'aws'}
SET_LEVEL = {'sql-fundamentals': 'Intermediate', 'python-fundamentals': 'Beginner', 'python-oop-advanced': 'Advanced',
             'python-for-data-engineers': 'Intermediate', 'numpy-pandas': 'Intermediate',
             'databricks-data-engineer-associate': 'Intermediate', 'databricks-data-engineer-professional': 'Advanced',
             'aws-data-engineer-associate': 'Intermediate', 'aws-solutions-architect-associate': 'Intermediate',
             'aws-solutions-architect-professional': 'Advanced'}
# the SQL set has no topic labels, so they are given here, in question order
SQL_TOPICS = ['Window functions', 'Aggregation', 'Joins', 'NULLs', 'Window functions', 'Performance', 'Window functions',
              'NULLs', 'Types', 'Set operations', 'Joins', 'Aggregation']
CERT_NAMES = {'databricks-data-engineer-associate': 'Databricks Data Engineer Associate',
              'databricks-data-engineer-professional': 'Databricks Data Engineer Professional',
              'aws-data-engineer-associate': 'AWS Data Engineer Associate',
              'aws-solutions-architect-associate': 'AWS Solutions Architect Associate',
              'aws-solutions-architect-professional': 'AWS Solutions Architect Professional'}


def adapt(z, updated, sql_extra_topics=()):
    """Bank records for an existing practice set (its page and its stored scores are not touched)."""
    out = []
    tech = SET_TECH[z['slug']]
    cert = z['slug'] in CERT_NAMES
    more = (z.get('more') or [(TECH[tech]['guide'][0], '')])[0]
    for i, q in enumerate(z['questions']):
        if z['slug'] == 'sql-fundamentals':
            topic = SQL_TOPICS[i]
            kind = 'sql' if '<code>' in q['q'] and ('SELECT' in q['q'] or 'OVER' in q['q'] or 'JOIN' in q['q']) else 'single'
        else:
            topic = q.get('domain', 'General')
            kind = 'scenario' if cert else ('code' if q.get('code') else 'single')
        if [o.lower() for o in q['options']] == ['true', 'false']:
            kind = 'tf'
        ans = q['answer'] if isinstance(q['answer'], list) else [q['answer']]
        level = q.get('level', SET_LEVEL[z['slug']])
        out.append(dict(id=f'{z["slug"]}-{i + 1:02d}', tech=tech, topic=topic, subtopic='', level=level, type=kind,
                        q=q['q'], options=list(q['options']), answer=ans, explain=q['explain'], code=q.get('code', ''),
                        article=(more[0], None), roles=TECH[tech]['roles'], certs=[CERT_NAMES[z['slug']]] if cert else [],
                        domain=q.get('domain', '') if cert else '', secs=BASE_SECS[kind] + (15 if level == 'Advanced' else 0),
                        review='verified' if (q.get('check') or q.get('run')) else 'reviewed', updated=updated,
                        source=z.get('path') or f'practice/{z["slug"]}-quiz/', mono=bool(q.get('mono'))))
    return out


def build_bank(existing_sets, new_questions, updated_of):
    """existing_sets: the practice sets; new_questions: {tech: [Q(...)]}; updated_of(set) -> YYYY-MM-DD."""
    bank = []
    for z in existing_sets:
        if z['slug'] in SET_TECH:
            bank += adapt(z, updated_of(z))
    for tech, qs in new_questions.items():
        for q in qs:
            r = dict(q); r['tech'] = tech
            r['roles'] = r['roles'] or TECH[tech]['roles']
            r['source'] = f'quizzes/{tech}/'
            r['mono'] = r['type'] == 'code'
            bank.append(r)
    return bank


def validate(bank, sections, guide_files):
    """Errors as strings: duplicate ids, bad answers, unknown topics/levels/types, broken guide links."""
    errs, seen = [], set()
    for q in bank:
        i = q['id']
        if i in seen:
            errs.append(f'{i}: duplicate id')
        seen.add(i)
        if q['tech'] not in TECH:
            errs.append(f'{i}: unknown tech {q["tech"]}')
        if q['level'] not in LEVELS:
            errs.append(f'{i}: level {q["level"]}')
        if q['type'] not in TYPES:
            errs.append(f'{i}: type {q["type"]}')
        n = len(q['options'])
        if n < 2 or not q['answer'] or any(not 0 <= a < n for a in q['answer']):
            errs.append(f'{i}: answer out of range')
        if q['type'] == 'multi' and len(q['answer']) < 2:
            errs.append(f'{i}: multi needs two or more answers')
        if q['type'] != 'multi' and len(q['answer']) != 1:
            errs.append(f'{i}: one answer expected')
        if len(set(q['options'])) != n:
            errs.append(f'{i}: duplicate options')
        a = q.get('article')
        if a:
            f, anchor = a[:2]
            if f.endswith('/'):                                    # a lesson address (art=(path, anchor, title)); check_links.py checks the anchor
                if len(a) < 3:
                    errs.append(f'{i}: a lesson link needs a title: (path, anchor, title)')
            elif f not in guide_files:
                errs.append(f'{i}: unknown guide {f}')
            elif anchor and (f, anchor) not in sections:
                errs.append(f'{i}: unknown section {f}#{anchor}')
    return errs


def public(q, titles, sections):
    """The record as shipped to the browser (no answer checks or source paths needed beyond the page link)."""
    f, anchor = (q['article'] or (None, None))[:2]
    art = None
    if f and f.endswith('/'):
        art = {'u': f + (f'#{anchor}' if anchor else ''), 't': q['article'][2]}
    elif f:
        label = sections.get((f, anchor)) if anchor else None
        import legacy_guides                                   # old anchors now live in a split-out guide: link there directly
        moved = legacy_guides.WANT.get(f, {}).get(anchor.split('--')[0]) if anchor else None
        if moved:
            home = next(g for p, g in (('spark/', 'Apache Spark Reference.html'), ('databricks-advanced/', legacy_guides.OLD_ADV),
                                       ('databricks/', legacy_guides.OLD)) if moved.startswith(p))
            art = {'u': f'{moved}#{anchor}', 't': _html.unescape(titles.get(home, home)) + (f': {label}' if label else '')}
        else:
            art = {'u': f.replace(' ', '%20') + (f'#{anchor}' if anchor else ''),
                   't': _html.unescape(titles.get(f, f)) + (f': {label}' if label else '')}
    import topic_links                                         # one table: question -> lesson, wider topic, similar practice
    art, rev, sim = topic_links.resolve(q, art)
    return {'id': q['id'], 'tech': q['tech'], 'topic': q['topic'], 'sub': q['subtopic'], 'level': q['level'], 'type': q['type'],
            'q': q['q'], 'o': q['options'], 'a': q['answer'], 'x': q['explain'], 'code': q['code'], 'mono': q.get('mono', False),
            'art': art, **({'rev': rev} if rev else {}), **({'sim': sim} if sim else {}), 'roles': q['roles'], 'certs': q['certs'], 'domain': q['domain'], 'secs': q['secs'],
            'review': q['review'], 'updated': q['updated'], 'src': q['source'],
            **({'svc': q['svc']} if q.get('svc') else {}), **({'task': q['task']} if q.get('task') else {})}
