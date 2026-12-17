"""Architecture recommender: technical requirements in, validated recommendations out (standard library only).

The Module 16 project. It combines the module's patterns:
  extraction to a schema with validation and clarifying questions   (chapter 4)
  retrieval from a pattern knowledge base with citations             (chapters 3 and 7)
  deterministic scoring for decisions; the model only writes          (chapters 5 and 6)
  draft validation with retries and human review                     (chapters 4 and 8)
  evaluation against expert labels, token accounting, audit log      (chapters 8, 9 and 10)
  a neutral model interface so a real provider can be plugged in     (chapter 11)
The 'model' is a local deterministic stand-in, so no paid API is needed. Clients and briefs are fictional.
"""
import math
import re
from collections import Counter

# ---------------------------------------------------------------- knowledge base of patterns

PATTERNS = {
    'batch-lakehouse': {
        'title': 'Batch lakehouse',
        'text': 'Object storage with an open table format such as Iceberg, Spark or SQL engines, and an orchestrator. '
                'Fits hourly or daily freshness, large volumes and cost-sensitive teams.',
        'components': ['object storage', 'Iceberg', 'Spark', 'Airflow'], 'complexity': 2, 'base_cost': 1500, 'per_gb': 10},
    'streaming': {
        'title': 'Streaming pipeline',
        'text': 'An event log such as Kafka, a stream processor such as Flink and a low-latency serving store. '
                'Fits freshness in seconds from event sources.',
        'components': ['Kafka', 'Flink', 'serving store'], 'complexity': 3, 'base_cost': 4000, 'per_gb': 25},
    'cdc-warehouse': {
        'title': 'CDC into a cloud warehouse',
        'text': 'Change data capture from relational databases into a cloud warehouse, modelled with dbt. '
                'Fits freshness of minutes from operational databases and small teams.',
        'components': ['CDC connector', 'cloud warehouse', 'dbt'], 'complexity': 1, 'base_cost': 1000, 'per_gb': 30},
    'data-mesh': {
        'title': 'Data mesh on a shared lakehouse platform',
        'text': 'Domain-owned data products on a self-serve lakehouse platform with federated governance. '
                'Fits many domains with their own teams in large organisations.',
        'components': ['data products', 'self-serve platform', 'Iceberg', 'data catalog'], 'complexity': 4, 'base_cost': 20000, 'per_gb': 12},
}
ADDONS = {
    'pii-controls': {'title': 'Personal data controls', 'text': 'Classification, masking, access policies and audit for personal data.',
                     'components': ['data catalog', 'masking policies', 'audit log']},
    'eu-residency': {'title': 'EU residency', 'text': 'Deploy storage, compute, backups and logs in EU regions only.',
                     'components': ['EU region']},
}


# ---------------------------------------------------------------- 1. extraction (local stand-in for an LLM call)

SCHEMA = {'client': str, 'freshness_seconds': int, 'daily_volume_gb': int, 'sources': list, 'domains': int,
          'team_size': int, 'budget_per_month': int, 'pii': bool, 'residency': str}
QUESTIONS = {
    'freshness_seconds': 'How fresh must the data be?',
    'daily_volume_gb': 'How much data arrives per day?',
    'sources': 'Which source systems feed it?',
    'team_size': 'How many engineers will run it?',
    'budget_per_month': 'What is the monthly budget?',
}
REQUIRED = ['freshness_seconds', 'daily_volume_gb', 'sources', 'team_size', 'budget_per_month']


def num(s):
    return int(s.replace(',', ''))


def extract(brief):
    """Turn a free-text brief into the schema. Missing facts stay None; they become questions, never guesses."""
    t = brief.lower()
    out = {k: None for k in SCHEMA}
    out['client'] = brief.split(' wants')[0].split(' needs')[0].split(' has')[0]
    if m := re.search(r'within (\d+) seconds', t):
        out['freshness_seconds'] = int(m.group(1))
    elif m := re.search(r'every (\d+) minutes', t):
        out['freshness_seconds'] = int(m.group(1)) * 60
    elif 'every hour' in t or 'hourly' in t:
        out['freshness_seconds'] = 3600
    elif 'daily' in t:
        out['freshness_seconds'] = 86400
    if m := re.search(r'([\d,]+) gb a day', t):
        out['daily_volume_gb'] = num(m.group(1))
    srcs = []
    if re.search(r'postgresql|oracle|sql server|mysql|database', t):
        srcs.append('database')
    if re.search(r'event|clickstream|sensor', t):
        srcs.append('events')
    if re.search(r'csv|files', t):
        srcs.append('files')
    if 'saas' in t:
        srcs.append('saas')
    out['sources'] = srcs or None
    out['domains'] = num(m.group(1)) if (m := re.search(r'(\d+) domains', t)) else 1
    if m := re.search(r'team of (\d+)', t) or re.search(r'([\d,]+) data engineers', t):
        out['team_size'] = num(m.group(1))
    if m := re.search(r'budget of ([\d,]+)', t):
        out['budget_per_month'] = num(m.group(1))
    out['pii'] = bool(re.search(r'personal data|emails|names|card', t))
    out['residency'] = 'eu' if 'in the eu' in t else 'none'
    return out


def validate_requirements(req):
    problems, questions = [], []
    for k, typ in SCHEMA.items():
        if req[k] is not None and not isinstance(req[k], typ):
            problems.append(f'{k} should be {typ.__name__}')
    for k in REQUIRED:
        if req[k] is None:
            questions.append(QUESTIONS[k])
    return problems, questions


# ---------------------------------------------------------------- 2. retrieval with citations

STOP = set('a an the and or of for to in with from such as is are fits'.split())


def words(text):
    return [w for w in re.findall(r'[a-z]+', text.lower()) if w not in STOP]


def query_terms(req):
    """Describe the requirements in the knowledge base's own words, for retrieval."""
    f = req['freshness_seconds']
    terms = ['seconds' if f <= 60 else 'minutes' if f < 3600 else 'hourly daily']
    for src in req['sources'] or []:
        terms += {'database': ['databases', 'operational'], 'events': ['event'], 'files': ['storage'], 'saas': []}[src]
    if (req['daily_volume_gb'] or 0) >= 1000:
        terms.append('large volumes')
    if (req['team_size'] or 0) <= 5:
        terms.append('small teams')
    if req['domains'] >= 5:
        terms.append('many domains organisations')
    return ' '.join(terms)


def retrieve(query, k=2):
    docs = {pid: p['title'] + ' ' + p['text'] for pid, p in PATTERNS.items()}
    df = Counter(w for d in docs.values() for w in set(words(d)))
    n = len(docs)
    scores = []
    for pid, d in docs.items():
        tf = Counter(words(d))
        s = sum(tf[w] * math.log((n + 1) / (df[w] + 0.5)) for w in set(words(query)) if w in tf)
        scores.append((round(s, 2), pid))
    return sorted(scores, reverse=True)[:k]


# ---------------------------------------------------------------- 3. deterministic scoring: code decides, not the model

def monthly_cost(pid, gb):
    p = PATTERNS[pid]
    return p['base_cost'] + p['per_gb'] * (gb or 0)


def score(req):
    f, gb, srcs = req['freshness_seconds'], req['daily_volume_gb'] or 0, req['sources'] or []
    team, budget = req['team_size'] or 0, req['budget_per_month']
    options, rejected = [], []
    for pid, p in PATTERNS.items():
        reasons = []
        if pid == 'batch-lakehouse' and f < 3600:
            reasons.append('needs fresher data than hourly batch gives')
        if pid == 'streaming' and 'events' not in srcs:
            reasons.append('no event sources')
        if pid == 'cdc-warehouse' and ('database' not in srcs or f < 300 or gb > 500):
            reasons.append('needs database sources, freshness of 5 minutes or more and under 500 GB a day')
        if pid == 'data-mesh' and (req['domains'] < 5 or team < 30):
            reasons.append('needs 5 or more domains and 30 or more engineers')
        if f <= 60 and pid != 'streaming':
            reasons.append('only streaming meets freshness under a minute')
        if reasons:
            rejected.append((pid, reasons[0]))
            continue
        s, notes = 100, []
        gap = p['complexity'] * 2 - team
        if gap > 0:
            s -= gap * 5
            notes.append(f'complex for a team of {team}')
        cost = monthly_cost(pid, gb)
        if budget is not None and cost > budget:
            s -= 30
            notes.append(f'estimated {cost:,} a month is over the budget of {budget:,}')
        if pid == 'streaming' and f >= 3600:
            s -= 20
            notes.append('more than the freshness needs')
        if pid == 'data-mesh':
            s += 25
        if pid == 'batch-lakehouse' and req['domains'] >= 5:
            s -= 10
        options.append({'pattern': pid, 'score': s, 'cost': cost, 'notes': notes})
    options.sort(key=lambda o: -o['score'])
    addons = (['pii-controls'] if req['pii'] else []) + (['eu-residency'] if req['residency'] == 'eu' else [])
    return options, rejected, addons


# ---------------------------------------------------------------- 4. drafting through a neutral model interface

class LocalModel:
    """Deterministic stand-in for an LLM writer. faults maps client -> list of bad first drafts to simulate."""
    name = 'local-template-writer'

    def __init__(self, faults=None):
        self.faults = dict(faults or {})
        self.calls = 0

    def write(self, prompt, context):
        self.calls += 1
        bad = self.faults.get(context['client'])
        if bad:
            return bad.pop(0)
        p = PATTERNS[context['pattern']]
        add = [ADDONS[a] for a in context['addons']]
        comps = p['components'] + [c for a in add for c in a['components']]
        lines = [
            f"## Recommendation\n{p['title']} for {context['client']} [kb/{context['pattern']}].",
            f"## Why\nFreshness target {context['freshness']} and about {context['volume']} GB a day. Components: {', '.join(comps)}.",
            '## Risks\n' + ('; '.join(context['notes']) if context['notes'] else 'No major risks found by the rules.'),
            '## Open questions\n' + ('; '.join(context['questions']) if context['questions'] else 'None.'),
        ]
        lines += [f"Also apply {a['title']} [kb/{k}]." for k, a in zip(context['addons'], add)]
        return '\n'.join(lines)


SECTIONS = ['## Recommendation', '## Why', '## Risks', '## Open questions']
KNOWN_PRODUCTS = {'Iceberg', 'Spark', 'Airflow', 'Kafka', 'Flink', 'dbt', 'Snowflake', 'Databricks', 'BigQuery', 'Redshift', 'Glue'}


def check_draft(draft, context):
    """Grounding and structure checks before anything reaches a client."""
    problems = [f'missing section {s}' for s in SECTIONS if s not in draft]
    if f"[kb/{context['pattern']}]" not in draft:
        problems.append('no citation of the chosen pattern')
    allowed = set(PATTERNS[context['pattern']]['components'])
    for a in context['addons']:
        allowed |= set(ADDONS[a]['components'])
        if f'[kb/{a}]' not in draft:
            problems.append(f'required control {a} not mentioned')
    for product in KNOWN_PRODUCTS:
        if re.search(rf'\b{product}\b', draft) and product not in allowed:
            problems.append(f'{product} is not part of the chosen pattern')
    if context['freshness_seconds'] <= 60 and re.search(r'\b(nightly|daily batch)\b', draft, re.I):
        problems.append('claims batch timing for a seconds-level requirement')
    return problems


def human_freshness(sec):
    value, unit = (sec, 'second') if sec < 60 else (sec // 60, 'minute') if sec < 3600 else (sec // 3600, 'hour')
    return f"{value} {unit}{'' if value == 1 else 's'}"


def recommend(brief, model, audit, max_drafts=3):
    req = extract(brief)
    problems, questions = validate_requirements(req)
    audit.append((req['client'], 'extracted', f"{sum(v is not None for v in req.values())} of {len(req)} fields"))
    if problems:
        audit.append((req['client'], 'invalid', '; '.join(problems)))
        return {'client': req['client'], 'status': 'rejected', 'problems': problems}
    if req['freshness_seconds'] is None or req['sources'] is None:
        audit.append((req['client'], 'needs input', '; '.join(questions)))
        return {'client': req['client'], 'status': 'needs input', 'questions': questions}
    options, rejected, addons = score(req)
    if not options:
        audit.append((req['client'], 'no fit', 'no pattern meets the hard constraints'))
        return {'client': req['client'], 'status': 'no fit', 'rejected': rejected}
    top = options[0]
    cites = retrieve(query_terms(req))
    context = {'client': req['client'], 'pattern': top['pattern'], 'addons': addons, 'notes': top['notes'],
               'questions': questions, 'freshness': human_freshness(req['freshness_seconds']),
               'freshness_seconds': req['freshness_seconds'], 'volume': req['daily_volume_gb']}
    draft, issues, attempts = None, [], 0
    for attempts in range(1, max_drafts + 1):
        draft = model.write('Write the recommendation from the context only.', context)
        issues = check_draft(draft, context)
        audit.append((req['client'], f'draft {attempts}', 'ok' if not issues else '; '.join(issues)))
        if not issues:
            break
    review = bool(issues) or bool(top['notes']) or bool(questions)
    status = 'human review' if review else 'ready'
    audit.append((req['client'], status, top['pattern']))
    return {'client': req['client'], 'status': status, 'requirements': req, 'options': options, 'rejected': rejected,
            'addons': addons, 'draft': draft, 'attempts': attempts, 'issues': issues, 'questions': questions,
            'retrieved': cites}


# ---------------------------------------------------------------- briefs, expert labels, evaluation

BRIEFS = [
    'Norrland Retail wants sales dashboards refreshed daily from their PostgreSQL order database and CSV files from stores, '
    'about 200 GB a day. Team of 4 engineers. Budget of 6,000 per month. Customer emails are stored with orders. Data must stay in the EU.',
    'Aster Mobility needs fraud alerts within 5 seconds from clickstream events and payment events, about 900 GB a day. '
    'Team of 12. Budget of 40,000 per month. Payment records include card holder names.',
    'Brightwell Insurance wants policy and claims reporting every 15 minutes from Oracle and SQL Server databases, '
    'about 40 GB a day. Team of 3. Budget of 5,000 per month.',
    'Quarry Group has 14 domains, each with its own data team, and 80 data engineers in total. They load files and SaaS exports daily, '
    'about 3,000 GB a day. Budget of 120,000 per month. The HR domain holds personal data of employees. Data must stay in the EU.',
    'Orrin Labs wants experiment results every hour from event logs, about 60 GB a day. Team of 2.',
    'Tidewater Ports needs vessel positions on a live map within 30 seconds from sensor events, about 50 GB a day. '
    'Team of 2. Budget of 3,000 per month.',
    'Halden Energy wants meter readings every 10 minutes from smart meter events, about 400 GB a day. Team of 5. Budget of 15,000 per month.',
]

EXPERT = {   # what a senior architect chose, for evaluation
    'Norrland Retail': 'batch-lakehouse', 'Aster Mobility': 'streaming', 'Brightwell Insurance': 'cdc-warehouse',
    'Quarry Group': 'data-mesh', 'Orrin Labs': 'batch-lakehouse', 'Tidewater Ports': 'streaming',
    'Halden Energy': 'micro-batch lakehouse (not in the knowledge base)',
}

FAULTS = {   # bad first drafts the writer produces, to exercise the checks
    'Aster Mobility': ['## Recommendation\nA nightly batch with Airflow [kb/streaming].\n## Why\nSimple.\n## Risks\nNone.\n## Open questions\nNone.'],
    'Quarry Group': ['## Recommendation\nData mesh on Snowflake [kb/data-mesh].\n## Why\nDomains.\n## Risks\nNone.\n## Open questions\nNone.'],
}


def tokens(text):
    return max(1, len(text) // 4)
