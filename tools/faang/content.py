"""Pages of the FAANG preparation hub. Every link goes through the registry (ids); only genuinely new guidance is written here."""
import html
from faang import companies_roles as CR
from faang import plans as PL

DISCLAIMER = ('Independent preparation material. MiTechShots is not affiliated with, endorsed by or a partner of any company named '
              'here. Collections are original MiTechShots selections, not official company question lists, and nothing here claims '
              'that a company asked a particular question.')

ICONS = {
    'code': '<polyline points="8 7 3 12 8 17"/><polyline points="16 7 21 12 16 17"/><line x1="14" y1="4" x2="10" y2="20"/>',
    'network': '<circle cx="12" cy="5" r="2.5"/><circle cx="5" cy="19" r="2.5"/><circle cx="19" cy="19" r="2.5"/><path d="M12 7.5v4M12 11.5l-6 5.2M12 11.5l6 5.2"/>',
    'database': '<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v14c0 1.7 3.6 3 8 3s8-1.3 8-3V5"/><path d="M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3"/>',
    'terminal': '<rect x="3" y="4" width="18" height="16" rx="2"/><polyline points="7 9 10 12 7 15"/><line x1="12" y1="15" x2="17" y2="15"/>',
    'building': '<rect x="4" y="3" width="10" height="18" rx="1"/><path d="M14 9h6v12h-6"/><path d="M7 7h1M10 7h1M7 11h1M10 11h1M7 15h1M10 15h1"/>',
    'chat': '<path d="M3 5h12v8H8l-4 3v-3H3z"/><path d="M15 9h6v8h-1v3l-4-3h-5v-4"/>',
    'timer': '<circle cx="12" cy="13" r="8"/><path d="M12 9v4l2.5 2.5M9 2h6"/>',
    'route': '<circle cx="6" cy="19" r="2.5"/><circle cx="18" cy="5" r="2.5"/><path d="M8.5 19H16a3.5 3.5 0 0 0 0-7H8a3.5 3.5 0 0 1 0-7h7.5"/>',
}


def svg(name):
    return (f'<svg width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" '
            f'stroke-linejoin="round" aria-hidden="true">{ICONS[name]}</svg>')


# ---------------------------------------------------------------- coding collections (original MiTechShots selections)
TOPIC = {'ARR': 'Arrays and hashing', 'WIN': 'Sliding window and intervals', 'SRT': 'Binary search and selection', 'STK': 'Stacks',
         'HEP': 'Heaps', 'CAC': 'Caches', 'REC': 'Recursion and backtracking', 'GRF': 'Graphs', 'TRE': 'Trees',
         'DP': 'Dynamic programming', 'MTH': 'Maths and bits', 'STR': 'Strings', 'LST': 'Linked lists', 'HSH': 'Hashing', 'DSN': 'Data structure design', 'QUE': 'Queues'}
ESSENTIALS = ['arr-01', 'arr-03', 'arr-05', 'arr-06', 'arr-08', 'win-01', 'win-04', 'win-05', 'srt-01', 'srt-02', 'srt-03', 'stk-02',
              'stk-03', 'hep-01', 'hep-02', 'rec-01', 'rec-05', 'grf-01', 'grf-03', 'grf-04', 'grf-05', 'tre-02', 'tre-04', 'tre-05',
              'dp-01', 'dp-04', 'dp-06', 'dp-08']
LEVEL_FOR = {'Easy': 'All levels', 'Medium': 'Mid-level and above', 'Hard': 'Senior and above'}


def problems(R, pred=lambda r: True):
    return [r for r in R.REG.values() if r['kind'] == 'problem' and pred(r)]


def priority(r):
    pid = r['id'][2:]
    return 'High' if pid in ESSENTIALS else ('Medium' if r['level'] != 'Hard' else 'Stretch')


def problem_table(x, cid, rows):
    """rows: registry entries. Done tick, problem, difficulty, topic, pattern, time box, level, priority."""
    body = ''.join(
        f'<tr><td>{x["done_box"](r["id"])}</td><td><a href="{html.escape(r["url"])}">{r["code"]}. {x["esc"](r["title"])}</a></td>'
        f'<td><span class="lvl lvl-{x["kit"].LEVELS[r["level"]]}">{r["level"]}</span></td><td>{TOPIC.get(r["code"].split("-")[0], "Other")}</td>'
        f'<td>{x["esc"](r["pattern"])}</td><td>{r["minutes"]} min</td><td>{LEVEL_FOR[r["level"]]}</td><td>{priority(r)}</td></tr>'
        for r in rows)
    return (f'<p class="fg-count" data-set="{cid}" hidden></p><div class="py-tbl fg-tbl" tabindex="0" data-set="{cid}"><table><thead><tr>'
            '<th><span class="fg-sr">Done</span>✓</th><th>Problem</th><th>Difficulty</th><th>Topic</th><th>Pattern</th><th>Time box</th>'
            f'<th>Recommended for</th><th>Revision priority</th></tr></thead><tbody>{body}</tbody></table></div>')


def resource_table(x, cid, ids, cols=('Resource', 'Type', 'Topic')):
    kinds = {'question': 'Question', 'exercise': 'Exercise (runs in the browser)', 'chapter': 'Chapter', 'guide': 'Guide section',
             'page': 'Page', 'mock': 'Mock interview', 'case': 'Case study', 'lld': 'LLD problem', 'scenario': 'Scenario',
             'problem': 'Problem'}
    rows = ''.join(f'<tr><td>{x["done_box"](i)}</td><td>{x["link"](i)}</td><td>{kinds[x["R"].get(i)["kind"]]}</td>'
                   f'<td>{x["esc"](x["R"].get(i)["topic"])}</td></tr>' for i in ids)
    return (f'<p class="fg-count" data-set="{cid}" hidden></p><div class="py-tbl fg-tbl" tabindex="0" data-set="{cid}"><table><thead><tr>'
            f'<th><span class="fg-sr">Done</span>✓</th>' + ''.join(f'<th>{c}</th>' for c in cols) + f'</tr></thead><tbody>{rows}</tbody></table></div>')


def coding_collections(R):
    hard = lambda r: r['level'] == 'Hard'
    return [
        ('essentials', 'FAANG Essentials', 'The patterns that come up most often across coding interviews: start here.',
         'problems', [R.get('p:' + p) for p in ESSENTIALS]),
        ('core', 'FAANG Core: every problem', 'All tested problems in the FAANG coding track, easy to hard.', 'problems', problems(R)),
        ('graphs-trees', 'Graph and Tree Mastery', 'Traversals, topological order, shortest paths, union-find and tree recursion.',
         'problems', problems(R, lambda r: r['code'].split('-')[0] in ('GRF', 'TRE'))),
        ('dp', 'Dynamic Programming Mastery', 'From 1-D recurrences to knapsack, sequences and edit distance.', 'problems',
         problems(R, lambda r: r['code'].startswith('DP-'))),
        ('advanced', 'Advanced Algorithms', 'The hard problems: monotonic structures, k-way merges, partition search, LFU caches.',
         'problems', problems(R, hard)),
        ('senior', 'Senior Engineer Coding Challenge', 'Hard problems plus production-flavoured scenarios and mini projects.',
         'resources', ['p:' + r['id'][2:] for r in problems(R, hard)] + ['dsa:scenarios-batch', 'dsa:scenarios-streaming',
                                                                         'dsa:projects-storage', 'dsa:projects-pipelines']),
        ('de-coding', 'Data Engineer Coding', 'Coding problems shaped like data work: dedupe, sessionise, intervals, merges, ordering.',
         'resources', sorted(i for i in R.REG if i.startswith('pyx:')) + ['p:arr-03', 'p:win-04', 'p:hep-02', 'p:grf-01', 'p:srt-01',
                                                                           'dsa:three-ways-windows', 'dsa:three-ways-joins']),
        ('distributed', 'Distributed Algorithms Practice', 'Partitioning, skew, distributed joins, sketches, watermarks and reconciliation.',
         'resources', ['dsa:cost-model', 'dsa:partitioning', 'dsa:aggregation-topk', 'dsa:skew', 'dsa:joins', 'dsa:sketches',
                       'dsa:streaming', 'dsa:reconciliation', 'dsa:btree-lsm', 'dsa:columnar', 'dsa:execution', 'dsa:kafka-log']),
    ]


# ---------------------------------------------------------------- system design collections
# (title, status, resource ids, difficulty, minutes, concepts, roles). status: case = full case study; design = worked design in
# another guide; dev = in development (related reading shown, no case study yet)
SD_ESSENTIAL = [
    ('URL shortener', 'case', ['sd:sd-case-url-shortener'], 'Intermediate', 45, 'Caching, id generation, read-heavy scaling', 'SWE, DE'),
    ('Rate limiter', 'case', ['sd:sd-case-rate-limiter'], 'Intermediate', 45, 'Token bucket, distributed counters, gateways', 'SWE'),
    ('Chat application', 'case', ['sd:sd-case-chat'], 'Advanced', 60, 'WebSockets, ordering, presence, offline delivery', 'SWE'),
    ('Social media feed', 'case', ['sd:sd-case-news-feed'], 'Advanced', 60, 'Fan-out, caching, hot keys', 'SWE'),
    ('Ticket booking with seat holds', 'case', ['sd:sd-case-ticket-booking'], 'Advanced', 60, 'Strong consistency, holds, queues, sagas', 'SWE'),
    ('Distributed cache', 'dev', ['sd:sd-caching', 'sd:lld-04'], 'Intermediate', 45, 'Eviction, consistency, sharding', 'SWE'),
    ('Notification service', 'dev', ['sd:sd-messaging', 'sd:sd-reliability'], 'Intermediate', 45, 'Queues, fan-out, retries, idempotency', 'SWE'),
    ('Distributed message queue', 'dev', ['dsa:kafka-log', 'sd:sd-messaging'], 'Advanced', 60, 'Logs, partitions, replication, offsets', 'SWE, DE'),
    ('Distributed job scheduler', 'dev', ['sd:lld-05', 'sd:sd-consensus'], 'Advanced', 60, 'Leases, leader election, at-least-once', 'SWE, DE'),
    ('Search autocomplete', 'dev', ['dsa:trees'], 'Intermediate', 45, 'Tries, top-k, caching', 'SWE'),
    ('File storage', 'dev', ['sd:sd-storage-arch'], 'Advanced', 60, 'Chunking, metadata, replication', 'SWE'),
    ('Video streaming platform', 'dev', ['desd:video'], 'Advanced', 60, 'CDN, encoding, analytics', 'SWE, DE'),
    ('E-commerce platform', 'dev', ['dmc:ecommerce', 'sd:sd-arch-patterns'], 'Advanced', 60, 'Services, inventory, orders', 'SWE, DE'),
    ('Payment system', 'dev', ['sd:sd-dist-transactions', 'sd:q09'], 'Advanced', 60, 'Idempotency, ledgers, sagas, reconciliation', 'SWE'),
    ('Ride-sharing platform', 'dev', ['desd:ride'], 'Advanced', 60, 'Geo indexing, matching, streaming', 'SWE, DE'),
    ('Monitoring platform', 'dev', ['sd:sd-observability'], 'Advanced', 60, 'Metrics ingestion, time series, alerting', 'SWE, DE'),
]
SD_ADVANCED = [
    ('Large-scale recommendation system', 'case', ['sd:sd-case-realtime-recs'], 'Expert', 60, 'Candidate retrieval, ranking, features', 'SWE, ML'),
    ('Distributed key-value store', 'dev', ['sd:sd-storage-internals', 'sd:sd-replication'], 'Expert', 60, 'LSM trees, quorums, partitioning', 'SWE'),
    ('Multi-region architecture', 'dev', ['sd:sd-de-security-dr', 'sd:q26'], 'Expert', 60, 'Replication, failover, conflict handling', 'SWE, DE, Architect'),
    ('Distributed search engine', 'case', ['sd:sd-case-ai-search', 'sd:sd-storage-arch'], 'Expert', 60, 'Inverted and vector indexes, sharding, hybrid ranking', 'SWE, ML'),
    ('Global payment platform', 'dev', ['sd:sd-dist-transactions'], 'Expert', 60, 'Ledgers, regions, compliance', 'SWE'),
    ('Collaborative document editor', 'dev', ['sd:sd-replication'], 'Expert', 60, 'CRDTs or operational transforms, presence', 'SWE'),
    ('Distributed logging platform', 'dev', ['sd:sd-observability', 'dsa:kafka-log'], 'Expert', 60, 'Ingestion, retention, indexing', 'SWE, DE'),
    ('Distributed transaction processing', 'dev', ['sd:sd-dist-transactions'], 'Expert', 60, 'Two-phase commit, sagas, outbox', 'SWE'),
    ('High-availability storage', 'dev', ['sd:sd-replication', 'sd:sd-reliability'], 'Expert', 60, 'Replication, durability, backups', 'SWE'),
    ('Enterprise API gateway', 'dev', ['sd:sd-api-design'], 'Advanced', 45, 'Auth, rate limits, routing, versioning', 'SWE, Architect'),
    ('Large-scale LLM inference platform', 'case', ['sd:sd-case-llm-inference'], 'Expert', 60, 'KV-cache capacity, continuous batching, priorities', 'ML, AI Engineer'),
    ('Distributed model training platform', 'case', ['sd:sd-case-training-platform'], 'Expert', 60, 'Gang scheduling, FSDP, checkpoint intervals, quotas', 'ML, AI Engineer'),
    ('AI model gateway and routing', 'case', ['sd:sd-case-model-gateway'], 'Expert', 60, 'Circuit breakers, data policy, budgets, metering', 'SWE, AI Engineer, Architect'),
    ('Multi-tenant AI chatbot', 'case', ['sd:sd-case-chatbot'], 'Expert', 60, 'Tenant isolation, fair sharing, grounding', 'SWE, AI Engineer'),
    ('Multi-agent workflow platform', 'case', ['sd:sd-case-multi-agent'], 'Expert', 60, 'Durable execution, tool policy, approvals', 'AI Engineer, Architect'),
    ('Real-time content moderation', 'case', ['sd:sd-case-content-moderation'], 'Expert', 60, 'Layered classifiers, cost-based thresholds, review queues', 'SWE, ML'),
]
SD_DE = [
    ('Real-time fraud detection', 'case', ['sd:sd-case-fraud', 'sa:project-fraud'], 'Expert', 60, 'Streaming features, latency budget, fallbacks', 'DE, Senior DE'),
    ('CDC ingestion framework', 'case', ['sd:sd-case-cdc-framework', 'sa:project-cdc'], 'Expert', 60, 'Log-based CDC, ordering, MERGE, reconciliation', 'DE, Senior DE'),
    ('Large-scale Spark processing (1 TB in an hour)', 'case', ['sd:sd-case-batch-1tb', 'page:spark-tune-1tb'], 'Advanced', 60, 'Sizing, skew, joins, atomic publish', 'DE'),
    ('Regulatory risk reporting', 'case', ['sd:sd-case-risk-reporting'], 'Expert', 60, 'Lineage, as-of data, controls', 'Senior DE, Architect'),
    ('Enterprise RAG platform', 'case', ['sd:sd-case-enterprise-rag'], 'Expert', 60, 'Permissions, hybrid retrieval, evaluation', 'DE, ML, Architect'),
    ('Intelligent document processing', 'case', ['sd:sd-case-idp'], 'Expert', 60, 'Extraction confidence, validation, review loops', 'DE, ML'),
    ('Enterprise text-to-SQL assistant', 'case', ['sd:sd-case-text-to-sql'], 'Expert', 60, 'Schema retrieval, SQL validation, user identity', 'DE, AI Engineer'),
    ('AI-powered data governance', 'case', ['sd:sd-case-ai-governance'], 'Expert', 60, 'PII classification, lineage propagation, tag policies', 'DE, Architect'),
    ('Large-scale embedding pipeline', 'case', ['sd:sd-case-embedding-pipeline'], 'Expert', 60, 'Incremental embedding, versioned indexes', 'DE, ML'),
    ('Enterprise data lakehouse', 'design', ['da:impl-lakehouse', 'sd:sd-de-platform'], 'Advanced', 60, 'Medallion, governance, serving', 'DE, Architect'),
    ('Metadata-driven ETL', 'design', ['sd:lld-07', 'page:spark-metadata-etl'], 'Advanced', 45, 'Configuration, idempotency, audit', 'DE'),
    ('Data quality framework', 'design', ['sd:lld-08', 'page:spark-dq'], 'Advanced', 45, 'Rules, severity, quarantine', 'DE'),
    ('Data lineage platform', 'design', ['da:enterprise-lineage', 'da:lineage'], 'Advanced', 45, 'Lineage capture, catalogues', 'Architect'),
    ('Customer 360', 'design', ['page:spark-c360', 'da:mdm'], 'Advanced', 60, 'Entity resolution, master data', 'DE'),
    ('Real-time analytics', 'design', ['sa:project-aws', 'desd:video'], 'Advanced', 60, 'Streams, windows, serving', 'DE'),
    ('Streaming transaction monitoring', 'design', ['sa:project-bank'], 'Advanced', 60, 'Stateful streams, alerts', 'DE'),
    ('Large-scale data migration', 'design', ['awsm:interview', 'da:modernise'], 'Advanced', 60, 'Phased migration, cutover, rollback', 'Senior DE, Architect'),
    ('Clickstream processing', 'dev', ['desd:video', 'sd:sd-de-streaming'], 'Advanced', 60, 'Sessionisation, late data', 'DE'),
    ('Feature store', 'dev', ['sd:sd-ai-ml'], 'Advanced', 60, 'Point-in-time joins, online and offline stores', 'DE, ML'),
    ('Multi-region data platform', 'dev', ['sd:sd-de-security-dr'], 'Expert', 60, 'Replication, residency, DR', 'Architect'),
]
STATUS = {'case': ('Case study', 'fg-ok'), 'design': ('Worked design', 'fg-ok'), 'dev': ('In development', 'fg-dev')}


def sd_cards(x, rows):
    out = []
    for title, st, ids, diff, mins, concepts, roles in rows:
        lab, cls = STATUS[st]
        first = x['R'].get(ids[0])
        head = (f'<a href="{html.escape(first["url"])}">{x["esc"](title)}</a>' if st != 'dev' else x['esc'](title))
        rel = ('Related reading: ' if st == 'dev' else 'Also: ') + x['links'](ids if st == 'dev' else ids[1:]) if (st == 'dev' or ids[1:]) else ''
        out.append(f'<li class="fg-sd"><div class="fg-sdh"><strong>{head}</strong><span class="fg-st {cls}">{lab}</span></div>'
                   f'<p class="fg-meta">{diff} · {mins} minutes · {x["esc"](roles)}</p><p>{x["esc"](concepts)}</p>'
                   + (f'<p class="fg-rel">{rel}</p>' if rel else '') + (f'<label class="fg-sddone" hidden>{x["done_box"](ids[0])} Done</label>' if st != 'dev' else '') + '</li>')
    return '<ul class="fg-sds">' + ''.join(out) + '</ul>'


def count_status(rows, st):
    return sum(1 for r in rows if r[1] == st)


# ---------------------------------------------------------------- SQL path
SQL_LEVELS = [
    ('Beginner', 'Filtering, aggregation, joins, grouping and subqueries.',
     ['asql:select', 'sqli:joins', 'sqli:aggregation', 'asql:grouping', 'sqli:nulls', 'sqli:subqueries',
      'sqlx:customers-without-orders', 'sqlx:find-duplicate-emails', 'sqlx:paid-orders-per-customer', 'sqlq:not-in-with-null']),
    ('Intermediate', 'Window functions, ranking, CTEs, running totals, deduplication and conditional aggregation.',
     ['sqli:windows', 'asql:windows', 'asql:ctes', 'sqlq:row-number-vs-rank-vs-dense-rank', 'sqlq:top-n-per-group-with-ties',
      'sqlq:running-total-and-moving-average', 'sqlq:remove-duplicates-keep-latest', 'sqlq:nth-highest-distinct-salary',
      'sqlx:second-highest-salary', 'sqlx:top-earner-per-department', 'sqlx:keep-latest-row-per-key', 'sqlx:running-total-by-day',
      'sqlq:filter-on-window-function', 'sqlq:last-value-window-frame-trap']),
    ('Advanced', 'Gaps and islands, recursive queries, SCD Type 2, reconciliation, plans and performance.',
     ['sqlq:gaps-and-islands-consecutive-days', 'sqlx:login-streaks', 'asql:recursive', 'sqli:hierarchies', 'dwh:scd', 'dwh:scd2-spark',
      'sqlq:join-fan-out-double-counting', 'sqlx:join-fan-out', 'sqlq:sargable-predicates-and-indexes', 'sqli:performance',
      'asql:performance', 'sqli:dml', 'dsa:reconciliation', 'sqli:puzzles']),
    ('Product analytics', 'Growth, engagement and conversion metrics.',
     ['sqlq:month-over-month-growth', 'sqlx:month-over-month-growth', 'sqli:types']),
]


def pages(x, B, L):
    R, links, link, inline, esc, checklist = x['R'], x['links'], x['link'], x['inline'], x['esc'], x['checklist']
    p = lambda *t: ''.join(f'<p>{inline(s)}</p>' for s in t)
    ul = lambda items: '<ul>' + ''.join(f'<li>{inline(i)}</li>' for i in items) + '</ul>'
    np = len(problems(R))
    out = []

    # ============================================================== 0. landing
    cols = coding_collections(R)
    sd_cases = sum(count_status(rows, 'case') for rows in (SD_ESSENTIAL, SD_ADVANCED, SD_DE))
    areas = [
        ('code', 'peach', 'DSA &amp; Problem Solving', f'{np} tested coding problems, the patterns behind them and timed mocks.',
         'coding/', f'Existing material · {np} problems, 10 mock interviews'),
        ('network', 'lav', 'System Design', 'HLD, LLD, distributed systems and architecture case studies.',
         'system-design/', f'Existing material · {sd_cases} case studies, 8 LLD problems'),
        ('database', 'rose', 'Data Engineering Design', 'Large-scale pipelines, lakehouse, streaming and governance.',
         'data-engineering/', f'Existing material · {len(SD_DE)} designs and case studies'),
        ('terminal', 'sand', 'Advanced SQL &amp; Python', 'Coding rounds, analytical queries and optimisation.',
         'sql-python/', f'Existing material · {sum(1 for i in R.REG if i[:5] in ("sqlq:", "sqlx:", "pyx:"))} practice items'),
        ('building', 'lilac', 'Company-wise Preparation', 'Google, Amazon, Meta, Apple, Netflix and Microsoft.',
         'companies/', f'New guidance · public sources reviewed {x["REVIEWED"]}'),
        ('chat', 'clay', 'Behavioral &amp; Leadership', 'STAR method, ownership, leadership and conflict management.',
         'behavioral/', f'New content · {len(B.QUESTIONS)} questions, {len(B.PRINCIPLES)} Amazon principles, {len(L.SCENARIOS)} senior scenarios'),
        ('timer', 'lav', 'Mock Interviews', 'Timed coding, architecture and behavioural interview practice.',
         'mock-interviews/', f'Curated preparation · {len(PL.MOCKS)} mock interview plans'),
        ('route', 'peach', 'Preparation Roadmaps', '15, 30, 60 and 90-day interview preparation plans.',
         'roadmaps/', f'New content · {len(PL.ROADMAPS)} roadmaps, every task linked'),
    ]
    area_html = '<ul class="dsa-cards fg-areas">' + ''.join(
        f'<li><a class="dsa-card sd-{tone}" href="{x["url"](u)}">{svg(ic)}<strong>{t}</strong><span>{d}</span><small class="fg-foot">{f}</small></a></li>'
        for ic, tone, t, d, u, f in areas) + '</ul>'
    cos = '<ul class="fg-cos">' + ''.join(
        f'<li><a href="{x["url"]("companies/")}#{c["id"]}"><span class="fg-mono" aria-hidden="true">{c["name"][0]}</span>'
        f'<strong>{c["name"]}</strong><span>{esc(c["tagline"])}</span></a></li>' for c in CR.COMPANIES) + '</ul>'
    roles = '<ul class="fg-roles">' + ''.join(
        f'<li><a href="{x["url"]("roles/")}#{r["id"]}"><strong>{esc(r["name"])}</strong><span>{esc(r["tagline"])}</span></a></li>'
        for r in CR.ROLES) + '</ul>'
    tracks = ul([f'{link("page:dsa-hub")}: classical, distributed and FAANG coding tracks',
                 f'{link("page:sd-hub")}: eight tracks from fundamentals to AI design',
                 f'{link("sqli:joins", "SQL interview questions")}, {link("asql:select", "Advanced SQL")} and the {link("page:sql-playground")}',
                 f'{link("page:py-practice")} and {link("page:py-interview")}',
                 f'{link("page:spark-interview")}, {link("page:dbx-interview")} and {link("deq:streaming")}',
                 f'{link("dap:choosing", "Data architecture patterns")} and the {link("da:design-questions", "Data Architect guide")}',
                 f'{link("aws:de-services", "AWS for data engineering")} and the {link("page:aws-saa")}',
                 f'{link("genai:rag", "GenAI for data engineers")} and {link("sd:sd-ai-rag", "RAG system design")}'])
    rounds = '<ol class="fg-rounds">' + ''.join(
        f'<li><a href="{x["url"]("interview-rounds/")}#round-{i}"><small>Round {i}</small><strong>{esc(r[0])}</strong></a></li>'
        for i, r in enumerate(PL.ROUNDS, 1)) + '</ol>'
    landing = f'''
<h2 id="start">Start your preparation</h2>
<ol class="fg-steps">
<li><strong>What should I prepare?</strong> Pick a <a href="{x["url"]("companies/")}">target company</a> and a <a href="{x["url"]("roles/")}">target role</a>: each lists the areas to cover, in order.</li>
<li><strong>In what order?</strong> Follow a <a href="{x["url"]("roadmaps/")}">15, 30, 60 or 90-day roadmap</a>; every day links to a lesson, problem or case study.</li>
<li><strong>Am I ready?</strong> Use the <a href="{x["url"]("revision/")}#readiness">readiness self-assessment</a> and the checklist below. Ticks are saved in this browser and appear in <a href="my-learning.html">My learning</a>.</li>
</ol>
<h2 id="areas">Preparation areas</h2>
{area_html}
<h2 id="companies">Choose your target company</h2>
{cos}
<p class="fg-small">Company sections separate what each company publishes about its hiring from general preparation advice. Company names are used only to describe preparation targets.</p>
<h2 id="roles">Choose your target role</h2>
{roles}
<h2 id="tracks">Technical preparation tracks</h2>
{tracks}
<h2 id="rounds">Interview round preparation</h2>
{rounds}
<p class="fg-small">The number, order and content of rounds differ by company, team, level and location. Treat the rounds as a way to organise preparation, not as a description of any company's process.</p>
<h2 id="revision">Quick revision</h2>
<p>One page of links to the cheat sheets and quick-revision sections across the site: <a href="{x["url"]("revision/")}">Quick revision and readiness</a>.</p>
<h2 id="checklist">Preparation readiness checklist</h2>
<p class="fg-small">Tick an item when it is true for you. Ticks are saved in this browser only.</p>
{checklist('ready', PL.READINESS)}
'''
    out.append(('FAANG Interview Preparation: DSA, System Design and SQL',
                'Prepare for FAANG-level technical interviews with DSA, System Design, SQL, Python, Data Engineering, company-specific '
                'roadmaps, mock interviews and behavioral preparation.',
                'Master coding, system design, distributed systems, data engineering and leadership interviews through structured '
                'preparation roadmaps, practical problems and production-grade architecture case studies.',
                landing, [('Start your preparation', 'start'), ('Preparation areas', 'areas'), ('Target company', 'companies'),
                          ('Target role', 'roles'), ('Technical tracks', 'tracks'), ('Interview rounds', 'rounds'),
                          ('Quick revision', 'revision'), ('Readiness checklist', 'checklist')]))

    # ============================================================== 1. coding
    body = p(f'Collections are built from the {np} tested problems in the {link("page:dsa-faang", "FAANG coding track")} and the '
             f'Python and SQL practice pages. Each link opens the original problem, with hints and a tested solution folded away. '
             'Time boxes are suggestions for practice, not measurements.',
             f'Before the problems, learn the method: {link("dsa:method")}, {link("dsa:patterns")} and {link("dsa:python-toolkit")}.')
    body += ('<h2 id="concepts">Concepts by topic</h2>' + '<div class="py-tbl" tabindex="0"><table><thead><tr><th>Topic</th><th>Learn</th>'
             '<th>Go deeper</th></tr></thead><tbody>' + ''.join(
                 f'<tr><td>{t}</td><td>{links(a)}</td><td>{links(b)}</td></tr>' for t, a, b in PL.DSA_TOPICS) + '</tbody></table></div>')
    toc = [('Concepts by topic', 'concepts')]
    for cid, title, desc, kind, rows in cols:
        n = len(rows)
        body += f'<h2 id="{cid}">{title} <span class="fg-n">{n} {"problems" if kind == "problems" else "items"}</span></h2>{p(desc)}'
        body += problem_table(x, cid, rows) if kind == 'problems' else resource_table(x, cid, rows)
        toc.append((title, cid))
    body += ('<h2 id="method">How to practise</h2>' + ul([
        'Clarify inputs, outputs and edge cases aloud; write two examples before any code.',
        'State the brute force and its cost, then improve it; name the pattern you are using.',
        'Code cleanly, then test with your examples and one edge case. State time and space complexity.',
        'Work a problem twice: once untimed with hints, once timed (time box above) without them.',
        f'Revise with spaced repetition: ticked problems return in {link("page:my-learning", "My learning")}.']))
    toc.append(('How to practise', 'method'))
    out.append(('DSA and Coding · FAANG Preparation', 'Curated FAANG coding collections from tested problems: essentials, graphs and trees, dynamic programming, advanced algorithms and data engineering coding.',
                'Curated problem collections for coding rounds, built from existing tested problems. Original MiTechShots collections, not company question lists.',
                body, toc))

    # ============================================================== 2. system design
    body = p(f'Case studies come from the {link("page:sd-hub", "System Design course")}. **Case study** means a full 23-step worked design; '
             '**Worked design** means a design worked through in another guide; **In development** means no full case study exists yet, '
             'so related reading is shown instead of a link to a solution.')
    body += '<h2 id="foundations">Foundations</h2>' + ul([f'{t}: {links(ids)}' for t, ids in PL.SD_FOUNDATIONS])
    body += f'<h2 id="essential">Essential system design <span class="fg-n">{count_status(SD_ESSENTIAL, "case")} of {len(SD_ESSENTIAL)} available</span></h2>{sd_cards(x, SD_ESSENTIAL)}'
    body += f'<h2 id="advanced">Advanced system design <span class="fg-n">{count_status(SD_ADVANCED, "case")} of {len(SD_ADVANCED)} available</span></h2>{sd_cards(x, SD_ADVANCED)}'
    body += ('<h2 id="lld">Low-level design</h2>' + p(f'Tested object-oriented designs: {links([i for i in R.REG if i.startswith("sd:lld-")])}. '
             f'Patterns: {links(["sd:sd-oo-design", "sd:sd-patterns-creational", "sd:sd-patterns-structural", "sd:sd-patterns-behavioural", "sd:sd-concurrency"])}.'))
    body += ('<h2 id="distributed">Distributed systems</h2>' + p(links(['sd:sd-dist-fundamentals', 'sd:sd-cap', 'sd:sd-replication', 'sd:sd-consensus',
                                                                       'sd:sd-messaging', 'sd:sd-dist-transactions', 'sd:sd-reliability'])))
    body += ('<h2 id="practice">Questions, scenarios and exercises</h2>' + p(
        f'Interview questions: {links(["sd:sd-iv-q-core", "sd:sd-iv-q-data", "sd:sd-iv-q-cloud-ai"])}. Troubleshooting: '
        f'{links(["sd:sd-iv-trouble-services", "sd:sd-iv-trouble-data"])}. Estimation: {link("sd:sd-iv-capacity")}. '
        f'Method: {link("sd:sd-iv-method")}, {link("sd:sd-iv-patterns")}, {link("sd:sd-iv-cheatsheets")}.'))
    out.append(('System Design · FAANG Preparation', 'Curated system design case studies for interviews: essential and advanced designs, low-level design and distributed systems, with availability shown honestly.',
                'Essential and advanced system design collections, linked to the full case studies. Designs still being written are marked In development.',
                body, [('Foundations', 'foundations'), ('Essential', 'essential'), ('Advanced', 'advanced'), ('Low-level design', 'lld'),
                       ('Distributed systems', 'distributed'), ('Questions and exercises', 'practice')]))

    # ============================================================== 3. data engineering
    body = '<h2 id="depth">Technical depth</h2>' + '<div class="py-tbl" tabindex="0"><table><thead><tr><th>Area</th><th>Learn</th><th>Practise</th></tr></thead><tbody>' + ''.join(
        f'<tr><td>{t}</td><td>{links(a)}</td><td>{links(b)}</td></tr>' for t, a, b in PL.DE_DEPTH) + '</tbody></table></div>'
    body += f'<h2 id="de-design">Data engineering system design <span class="fg-n">{count_status(SD_DE, "case")} case studies, {count_status(SD_DE, "design")} worked designs</span></h2>{sd_cards(x, SD_DE)}'
    body += '<h2 id="method">Method</h2>' + p(f'{link("desd:method")} · {link("sd:sd-de-platform")} · {link("dap:choosing")} · {link("da:tradeoffs")}')
    out.append(('Data Engineering Interviews · FAANG Preparation', 'Data engineering interview preparation: Spark, Kafka, streaming, lakehouse, data quality and data engineering system design case studies.',
                'Technical depth questions and data engineering system design, linked to the existing guides, projects and case studies.',
                body, [('Technical depth', 'depth'), ('Data engineering design', 'de-design'), ('Method', 'method')]))

    # ============================================================== 4. SQL and Python
    body = p('Analytical SQL questions only make sense with a clear definition. Before writing a query, state the business metric, the '
             'grain of each table (one row per what?), the time zone used to define a day, how duplicates are handled and the exact '
             'output columns. Each linked question does this.')
    toc = []
    for lvl, desc, ids in SQL_LEVELS:
        hid = 'sql-' + lvl.lower().replace(' ', '-')
        body += f'<h2 id="{hid}">SQL: {lvl} <span class="fg-n">{len(ids)} items</span></h2>{p(desc)}{resource_table(x, hid, ids)}'
        toc.append((f'SQL: {lvl}', hid))
    body += '<h2 id="sql-gaps">SQL topics not yet covered by a practice question</h2>' + p(
        'Sessionisation, cohort retention, funnel conversion, churn, DAU/MAU and A/B test metrics do not have dedicated practice '
        'questions yet. Until they do, the closest material is ' + links(['sqlq:gaps-and-islands-consecutive-days', 'dsa:three-ways-windows', 'pyx:sessionize-events']) + '.')
    py_ids = sorted(i for i in R.REG if i.startswith('pyx:')) + ['page:py-interview', 'pyr:data-structures', 'pyr:functions', 'pyr:oop-faq',
                                                                 'pyr:advanced', 'page:py-collections', 'page:py-concurrency', 'page:py-dsa']
    body += f'<h2 id="python">Python interview collection <span class="fg-n">{len(py_ids)} items</span></h2>' + resource_table(x, 'python', py_ids)
    body += '<h2 id="pyspark">PySpark</h2>' + p(links(['page:spark-windows', 'page:spark-practice-adv', 'page:spark-practice-prod', 'page:pyspark-quiz', 'dsa:three-ways-joins']))
    toc += [('Not yet covered', 'sql-gaps'), ('Python', 'python'), ('PySpark', 'pyspark')]
    out.append(('Advanced SQL and Python · FAANG Preparation', 'SQL interview path from joins to gaps and islands, SCD Type 2 and query plans, plus a Python coding collection.',
                'A SQL path from beginner to advanced and a Python collection, built from the question bank, the SQL playground and the Python exercises.',
                body, toc))

    # ============================================================== 5. companies, 6. roles
    out.append(CR.companies_page(x))
    out.append(CR.roles_page(x, cols))

    # ============================================================== 7. rounds
    body = p('The actual number and order of rounds vary by company, team, level and location; recruiters usually explain the loop for '
             'a specific role. This page organises preparation by the kind of round you are likely to meet.')
    toc = []
    for i, (title, covers, ids, tips) in enumerate(PL.ROUNDS, 1):
        body += f'<h2 id="round-{i}">Round {i}: {title}</h2><p><strong>Covers:</strong> {esc(covers)}</p>{ul(tips)}<p><strong>Prepare with:</strong> {links(ids)}</p>'
        toc.append((f'Round {i}: {title}', f'round-{i}'))
    out.append(('Interview Rounds · FAANG Preparation', 'Prepare round by round: coding, SQL, data engineering depth, system design, data engineering system design and behavioural interviews.',
                'Six kinds of interview round and how to prepare for each, linked to the material that covers it.', body, toc))

    # ============================================================== 8. behavioral, 9. leadership
    out.append(B.page(x))
    out.append(L.page(x))

    # ============================================================== 10. mocks
    out.append(PL.mocks_page(x))
    # ============================================================== 11. roadmaps
    out.append(PL.roadmaps_page(x))
    # ============================================================== 12. revision and readiness
    out.append(PL.revision_page(x))
    return out


def STATS_LINE(x, B, L):
    return (f'{len(B.QUESTIONS)} behavioural questions, {len(B.PRINCIPLES)} leadership principles, {len(L.SCENARIOS)} senior scenarios, '
            f'{len(PL.MOCKS)} mock plans, {len(PL.ROADMAPS)} roadmaps, {len(CR.COMPANIES)} companies, {len(CR.ROLES)} roles')
