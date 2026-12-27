"""Company-wise and role-based preparation.

Company facts: only what each company's own careers pages state, checked on the review date shown on the page. Where a company does
not publish its interview process (or the page could not be read), the section says so and gives preparation advice clearly labelled
as general recommendations. No question frequencies, no claims that a company asked a particular question.
"""
import html

COMPANIES = [
    dict(id='google', name='Google', tagline='Algorithms, distributed systems and problem solving',
         overview='Products and platforms at very large scale: Search, Ads, YouTube, Android, Google Cloud and the infrastructure under them. '
                  'Engineering candidates meet problems where data size, latency and reliability matter.',
         domains=['Search and information retrieval', 'Large-scale infrastructure and storage', 'Google Cloud', 'Ads and data processing', 'Mobile (Android)', 'Machine learning'],
         documented=[], documented_note='Google publishes its hiring steps and interview tips on its careers site (linked below). When this '
                     'page was reviewed, the text of those pages could not be extracted reliably, so it is not restated here. Read them directly '
                     'and ask your recruiter how the loop for your role is organised.',
         themes=['Algorithmic problem solving', 'Graphs, trees and dynamic programming', 'Advanced coding patterns', 'Distributed systems and scalability',
                 'System design', 'Data processing architecture', 'Clear technical communication'],
         coding=['fg:essentials', 'dsa:tree-graph-problems', 'dsa:dp-problems', 'dsa:patterns'], sql=['fg:sql'],
         design=['sd:sd-case-news-feed', 'sd:sd-case-url-shortener', 'sd:sd-dist-fundamentals', 'sd:sd-consensus'],
         de=['sd:sd-case-batch-1tb', 'dsa:aggregation-topk', 'dsa:sketches'],
         problems=['p:grf-02', 'p:grf-03', 'p:tre-01', 'p:dp-03', 'p:dp-09', 'p:win-03'], cases=['sd:sd-case-news-feed', 'sd:sd-case-realtime-recs'],
         roadmap='days-60', official=[('How we hire (Google Careers)', 'https://www.google.com/about/careers/applications/how-we-hire/'),
                                     ('Interview tips (Google Careers)', 'https://www.google.com/about/careers/applications/interview-tips/'),
                                     ('Site Reliability Engineering books (free online)', 'https://sre.google/books/')]),
    dict(id='amazon', name='Amazon', tagline='Leadership principles, coding and architecture',
         overview='Retail, AWS, devices, logistics, advertising and media. Engineering work spans customer-facing services, very large internal '
                  'platforms and the AWS cloud itself.',
         domains=['AWS cloud services', 'E-commerce and marketplace systems', 'Logistics and supply chain', 'Advertising', 'Devices and media'],
         documented=[
             ('Amazon publishes 16 Leadership Principles and states that it uses them every day, including when discussing ideas.', 'https://atoz.amazon/en-us/discover/leadership-principles'),
             ('Its hiring process page lists online application, assessments, phone screening and an interview loop.', 'https://atoz.amazon/en-us/jobs/hiring-process'),
             ('For SDE II, the preparation page describes an online assessment with two technical questions, a systems design section and a work style survey, followed by an interview loop of four 55-minute interviews.', 'https://atoz.amazon/en-us/jobs/hiring-process/interview-prep/software-development-engineer-ii'),
             ('The same page says to expect syntactically correct code rather than pseudo code, at least one software systems design question, and two or three behavioural questions per interviewer based on the Leadership Principles.', 'https://atoz.amazon/en-us/jobs/hiring-process/interview-prep/software-development-engineer-ii'),
             ('It recommends the STAR method, with data or metrics where applicable, and says Amazon does not ask brain teasers.', 'https://atoz.amazon/en-us/jobs/hiring-process/interview-prep/software-development-engineer-ii'),
         ], documented_note='Details above are for SDE II as described on Amazon\'s page; other roles and levels differ.',
         themes=['Coding and problem solving', 'System design', 'AWS architecture', 'Distributed systems', 'Operational excellence and reliability',
                 'Cost optimisation', 'Leadership Principles with STAR stories'],
         coding=['fg:essentials', 'dsa:arrays-hashing', 'dsa:stacks-heaps'], sql=['fg:sql'],
         design=['sd:sd-cloud-aws', 'sd:sd-reliability', 'sd:sd-case-rate-limiter', 'sd:sd-case-ticket-booking'],
         de=['sd:sd-case-cdc-framework', 'aws:de-services', 'sd:sd-de-cost'],
         problems=['p:hep-01', 'p:grf-01', 'p:win-04', 'p:arr-06', 'p:cac-01'], cases=['sd:sd-case-ticket-booking', 'sd:sd-case-cdc-framework'],
         roadmap='days-30', official=[('Leadership Principles', 'https://atoz.amazon/en-us/discover/leadership-principles'),
                                     ('Hiring process', 'https://atoz.amazon/en-us/jobs/hiring-process'),
                                     ('SDE II interview preparation', 'https://atoz.amazon/en-us/jobs/hiring-process/interview-prep/software-development-engineer-ii'),
                                     ("Amazon Builders' Library", 'https://aws.amazon.com/builders-library/')]),
    dict(id='meta', name='Meta', tagline='Coding efficiency and large-scale system design',
         overview='Facebook, Instagram, WhatsApp and Messenger, the ads and AI infrastructure behind them, and Reality Labs. Systems serve billions '
                  'of users, so efficiency and product thinking both matter.',
         domains=['Social products and messaging', 'Ads and ranking', 'AI and ML infrastructure', 'Data infrastructure and analytics', 'Reality Labs'],
         documented=[('Meta\'s software engineering preparation page says the full loop interview assesses technical skills, helps hiring managers get to know you and consists of several different conversations, and links to a full loop interview guide.', 'https://www.metacareers.com/swe-prep-onsite/')],
         documented_note='The specific interview types are described in Meta\'s own guide linked from that page; read it for your role.',
         themes=['Coding accuracy and efficiency', 'Arrays, strings and hashing', 'Trees and graphs', 'System design and product architecture',
                 'Large-scale data processing', 'Analytical SQL for data roles', 'Data modelling and product analytics'],
         coding=['fg:essentials', 'dsa:arrays-hashing', 'dsa:window-pointers', 'dsa:tree-graph-problems'], sql=['fg:sql', 'sqlq:month-over-month-growth'],
         design=['sd:sd-case-news-feed', 'sd:sd-case-chat', 'sd:sd-caching'],
         de=['desd:video', 'dmc:streaming', 'dsa:three-ways-windows'],
         problems=['p:arr-01', 'p:arr-03', 'p:arr-06', 'p:win-01', 'p:tre-05', 'p:grf-05'], cases=['sd:sd-case-news-feed', 'sd:sd-case-chat'],
         roadmap='days-30', official=[('Preparing for your full loop interview (software engineering)', 'https://www.metacareers.com/swe-prep-onsite/'),
                                     ('Engineering at Meta', 'https://engineering.fb.com/')]),
    dict(id='apple', name='Apple', tagline='Technical depth, performance and domain expertise',
         overview='Hardware, operating systems, silicon and services such as iCloud, the App Store and media. Many roles need deep expertise in '
                  'one domain, with strong attention to performance, privacy and quality.',
         domains=['Operating systems and frameworks', 'Silicon and hardware engineering', 'Cloud services', 'Machine learning', 'Data and analytics'],
         documented=[('Apple\'s careers site highlights values including accessibility, privacy, and inclusion and diversity. It does not publish a standard interview process.', 'https://www.apple.com/careers/us/')],
         documented_note='Interviews are organised by the hiring team, so ask the recruiter what to expect for the role.',
         themes=['Role-specific technical depth', 'Performance optimisation', 'Data structures and concurrency', 'Software design',
                 'Data processing and reliability', 'Privacy and security', 'Domain expertise'],
         coding=['fg:essentials', 'dsa:complexity', 'dsa:maths-bits'], sql=['fg:sql'],
         design=['sd:sd-oo-design', 'sd:sd-concurrency', 'sd:sd-security', 'sd:sd-performance'],
         de=['dsa:columnar', 'da:privacy', 'dsa:btree-lsm'],
         problems=['p:mth-02', 'p:stk-01', 'p:hep-02', 'p:cac-01', 'p:tre-01'], cases=['sd:lld-04', 'sd:sd-case-enterprise-rag'],
         roadmap='days-60', official=[('Apple Careers', 'https://www.apple.com/careers/us/'), ('Apple Privacy', 'https://www.apple.com/privacy/'),
                                     ('Apple Machine Learning Research', 'https://machinelearning.apple.com/')]),
    dict(id='netflix', name='Netflix', tagline='Distributed architecture, reliability and engineering judgment',
         overview='A global streaming service: content delivery, personalisation, studio technology and the data platforms behind them. Netflix '
                  'publishes widely on reliability, streaming and data engineering on its technology blog.',
         domains=['Streaming and content delivery', 'Personalisation and recommendations', 'Data platform', 'Reliability and resilience', 'Studio technology'],
         documented=[('The Netflix culture memo describes values including judgment, candor, courage, curiosity and resilience, and ideas such as leading with context rather than control.', 'https://jobs.netflix.com/culture')],
         documented_note='No public description of the interview process was found when this page was reviewed.',
         themes=['Distributed systems and microservices', 'Cloud architecture', 'Streaming', 'Reliability, observability and failure recovery',
                 'Data platforms', 'Engineering judgment and technical ownership'],
         coding=['fg:essentials', 'dsa:stacks-heaps', 'dsa:tree-graph-problems'], sql=['fg:sql'],
         design=['sd:sd-reliability', 'sd:sd-observability', 'sd:sd-arch-patterns', 'sd:sd-cloud-deploy'],
         de=['sd:sd-de-streaming', 'desd:video', 'sd:sd-case-realtime-recs'],
         problems=['p:win-03', 'p:hep-02', 'p:grf-03', 'p:srt-02'], cases=['sd:sd-case-realtime-recs', 'sd:sd-case-chat'],
         roadmap='days-60', official=[('Netflix Culture Memo', 'https://jobs.netflix.com/culture'), ('Netflix Technology Blog', 'https://netflixtechblog.com/')]),
    dict(id='microsoft', name='Microsoft', tagline='Coding, cloud architecture and collaboration',
         overview='Azure, Microsoft 365, Windows, developer tools including GitHub, LinkedIn and gaming. Many roles involve cloud services and '
                  'collaboration across large organisations.',
         domains=['Azure cloud', 'Productivity software', 'Developer tools', 'Data and AI platforms', 'Operating systems'],
         documented=[
             ('Microsoft\'s hiring tips say most interviews include 2 to 4 conversations with potential teammates and cross-functional colleagues, each up to an hour, by phone, Teams or in person.', 'https://careers.microsoft.com/v2/global/en/hiring-tips'),
             ('Some roles may ask candidates to write code or provide work samples.', 'https://careers.microsoft.com/v2/global/en/hiring-tips'),
             ('Its interview tips recommend the STAR(R) model (Situation, Task, Action, Result, Reflection) and suggest asking clarifying questions and stating assumptions.', 'https://careers.microsoft.com/v2/global/en/hiring-tips/interview-tips.html'),
             ('Its candidate code of conduct asks candidates to represent themselves honestly and to demonstrate their own skills without outside assistance unless explicitly permitted.', 'https://careers.microsoft.com/v2/global/en/hiring-tips'),
         ], documented_note='',
         themes=['Coding and data structures', 'System design and cloud architecture', 'Distributed systems', 'Data engineering',
                 'Object-oriented design', 'Collaboration and technical leadership'],
         coding=['fg:essentials', 'dsa:arrays-hashing', 'dsa:trees-graphs-dp'], sql=['fg:sql'],
         design=['sd:sd-cloud-multi', 'sd:sd-oo-design', 'sd:sd-case-rate-limiter', 'sd:sd-api-design'],
         de=['sd:sd-de-platform', 'sd:sd-case-cdc-framework', 'da:governance'],
         problems=['p:tre-02', 'p:tre-04', 'p:grf-04', 'p:dp-02', 'p:arr-02'], cases=['sd:lld-01', 'sd:sd-case-rate-limiter'],
         roadmap='days-30', official=[('How we hire and hiring tips', 'https://careers.microsoft.com/v2/global/en/hiring-tips'),
                                     ('Interview tips', 'https://careers.microsoft.com/v2/global/en/hiring-tips/interview-tips.html'),
                                     ('Azure Architecture Center', 'https://learn.microsoft.com/en-us/azure/architecture/')]),
]

ROLES = [
    dict(id='software-engineer', name='Software Engineer', tagline='DSA, coding, LLD, HLD, databases and APIs',
         skills=['DSA and coding', 'Object-oriented programming', 'Low-level design', 'High-level design', 'Databases', 'APIs', 'Distributed systems'],
         order=['dsa:method', 'fg:essentials', 'sd:sd-oo-design', 'sd:lld-01', 'sd:sd-databases', 'sd:sd-api-design', 'sd:sd-cap', 'sd:sd-case-url-shortener'],
         coding='essentials', cases=['sd:sd-case-url-shortener', 'sd:sd-case-rate-limiter', 'sd:sd-case-chat', 'sd:sd-case-news-feed'],
         mocks=['coding-1', 'coding-2', 'hld-1', 'lld-1', 'beh-1']),
    dict(id='data-engineer', name='Data Engineer', tagline='Python, SQL, DSA, ETL, modelling, Spark and pipelines',
         skills=['Python', 'SQL', 'DSA', 'ETL and ELT', 'Data modelling', 'Spark and distributed processing', 'Batch and streaming pipelines', 'Data engineering system design'],
         order=['fg:sql', 'pyx:dedupe-latest-record', 'fg:essentials', 'inc:cdc', 'dwh:schema', 'page:spark-execution', 'sd:sd-de-streaming', 'sd:sd-case-batch-1tb'],
         coding='de-coding', cases=['sd:sd-case-batch-1tb', 'sd:sd-case-cdc-framework', 'desd:video'],
         mocks=['sql-1', 'python-1', 'de-1', 'desd-1', 'beh-1']),
    dict(id='senior-data-engineer', name='Senior Data Engineer', tagline='Advanced SQL and PySpark, tuning, streaming, quality, troubleshooting',
         skills=['Advanced SQL', 'Advanced PySpark', 'Distributed algorithms', 'Spark performance tuning', 'Cluster sizing', 'Lakehouse architecture',
                 'Kafka and streaming', 'Data quality and governance', 'Production troubleshooting', 'System design'],
         order=['asql:windows', 'page:spark-skew', 'page:spark-sizing', 'dsa:skew', 'sd:sd-de-lakehouse', 'sk:kafka-semantics', 'da:quality', 'sd:sd-iv-trouble-data'],
         coding='senior', cases=['sd:sd-case-cdc-framework', 'sd:sd-case-fraud', 'sd:sd-case-batch-1tb'],
         mocks=['sql-2', 'de-1', 'desd-1', 'beh-1']),
    dict(id='staff-principal', name='Staff and Principal Data Engineer', tagline='Enterprise architecture, trade-offs, migration, cost and leadership',
         skills=['Enterprise data architecture', 'Distributed systems', 'Architectural trade-offs', 'Platform scalability', 'Data contracts and governance',
                 'Multi-region architecture', 'Migration strategy', 'Cost optimisation', 'Technical leadership', 'Cross-team decisions'],
         order=['da:selection', 'sd:sd-dist-fundamentals', 'da:tradeoffs', 'sd:sd-de-governance', 'sd:sd-de-security-dr', 'da:modernise', 'sd:sd-de-cost', 'fg:scenarios'],
         coding='essentials', cases=['sd:sd-case-risk-reporting', 'sd:sd-case-cdc-framework', 'sd:sd-case-enterprise-rag'],
         mocks=['desd-1', 'staff-1', 'beh-1']),
    dict(id='data-architect', name='Data Architect', tagline='Platforms, lakehouse, mesh, governance, security and DR',
         skills=['Enterprise data platforms', 'Lakehouse and warehouse', 'Data mesh and data fabric', 'Data modelling', 'Security and governance',
                 'Regulatory requirements', 'Disaster recovery', 'Architecture decision records', 'Technology selection'],
         order=['da:selection', 'dap:platforms', 'dap:mesh', 'dmc:method', 'da:governance', 'da:security', 'sd:sd-de-security-dr', 'da:design-questions'],
         coding='distributed', cases=['sd:sd-case-risk-reporting', 'sd:sd-case-cdc-framework', 'da:impl-lakehouse'],
         mocks=['desd-1', 'staff-1', 'beh-1']),
    dict(id='engineering-manager', name='Engineering Manager', tagline='Leadership, delivery, people and enough design depth',
         skills=['System design', 'Technical leadership', 'Engineering strategy', 'Delivery management', 'Stakeholder management', 'Team development',
                 'Conflict resolution', 'Incident management', 'Technical debt', 'Hiring and mentoring', 'Behavioural interviews'],
         order=['fg:star', 'fg:bq', 'fg:senior', 'sd:sd-iv-method', 'sd:sd-reliability', 'sd:sd-iv-trouble-services', 'page:rm-dem'],
         coding='essentials', cases=['sd:sd-case-news-feed', 'sd:sd-case-cdc-framework'],
         mocks=['em-1', 'beh-1', 'hld-1']),
    dict(id='ai-ml-engineer', name='AI and ML Engineer', tagline='Python, DSA, ML system design, RAG and agents',
         skills=['Python', 'DSA', 'ML system design', 'Feature stores', 'Model serving', 'Data pipelines', 'RAG architecture', 'Vector databases',
                 'LLM evaluation', 'AI agents', 'AI platform reliability'],
         order=['pyr:data-structures', 'fg:essentials', 'mle:compare', 'dl:troubleshooting', 'nlp:attention', 'sd:sd-ai-ml', 'mle:production', 'genai:embeddings', 'llm:structured', 'sd:sd-ai-rag', 'rag:eval', 'genai:failures', 'sd:sd-ai-agents', 'ag:mcp', 'ft:lora', 'ops:gate', 'sec:injection', 'page:genai-mc', 'page:rm-genai'],
         coding='essentials', cases=['sd:sd-case-enterprise-rag', 'sd:sd-case-realtime-recs', 'sd:sd-case-data-agent'],
         mocks=['coding-1', 'python-1', 'hld-2', 'beh-1']),
]


def companies_page(x):
    links, inline, esc, url = x['links'], x['inline'], x['esc'], x['url']
    intro = ("Each section separates **publicly documented** information (from the company's own careers pages, with sources) from "
             "**general preparation recommendations** (MiTechShots advice). Themes are suggestions, not universal or guaranteed "
             "requirements. Sources reviewed on " + x["REVIEWED"] + ".")
    body = ('<p>' + inline(intro) + '</p>'
            '<p class="fg-small">Other companies such as Uber, Airbnb, LinkedIn, Salesforce, Snowflake and Databricks are not covered yet; the role-based paths apply to them too.</p>')
    toc = []
    for c in COMPANIES:
        doc = ''.join(f'<li>{esc(t)} <a href="{html.escape(u)}" target="_blank" rel="noopener">Source</a></li>' for t, u in c['documented'])
        rm = {'days-30': '30-day roadmap', 'days-60': '60-day roadmap'}[c['roadmap']]
        off = ' · '.join(f'<a href="{html.escape(u)}" target="_blank" rel="noopener">{esc(l)}</a>' for l, u in c['official'])
        body += f'''<section class="fg-co" id="{c["id"]}"><h2><span class="fg-mono" aria-hidden="true">{c["name"][0]}</span> {c["name"]}</h2>
<p>{esc(c["overview"])}</p>
<p><strong>Engineering domains:</strong> {esc(", ".join(c["domains"]))}.</p>
<div class="fg-doc"><h3>Publicly documented</h3>{"<ul>" + doc + "</ul>" if doc else ""}{"<p>" + esc(c["documented_note"]) + "</p>" if c["documented_note"] else ""}</div>
<h3>General preparation recommendations</h3>
<p><strong>Themes to emphasise:</strong> {esc(", ".join(c["themes"]))}.</p>
<div class="py-tbl" tabindex="0"><table><tbody>
<tr><th>Role-specific guidance</th><td>Software engineers: weight coding and system design equally. Data engineers: add SQL, data modelling and data system design. Senior and above: expect deeper design, trade-offs and leadership stories. See <a href="{url("roles/")}">role-based preparation</a>.</td></tr>
<tr><th>Coding</th><td>{links(c["coding"])}</td></tr>
<tr><th>SQL (data roles)</th><td>{links(c["sql"])}</td></tr>
<tr><th>System design</th><td>{links(c["design"])}</td></tr>
<tr><th>Data engineering</th><td>{links(c["de"])}</td></tr>
<tr><th>Behavioural</th><td>{links(["fg:star", "fg:bq"] + (["fg:lp"] if c["id"] == "amazon" else []))}</td></tr>
<tr><th>Practice problems</th><td>{links(c["problems"])}</td></tr>
<tr><th>Case studies</th><td>{links(c["cases"])}</td></tr>
<tr><th>Suggested roadmap</th><td><a href="{url("roadmaps/")}#{c["roadmap"]}">{rm}</a>, adding the themes above</td></tr>
<tr><th>Official resources</th><td>{off}</td></tr>
</tbody></table></div>
<h3>Readiness checklist</h3>
{x["checklist"]("co-" + c["id"], [("I have read " + c["name"] + "'s official hiring guidance linked above.", None), ("I have practised the problems and case studies listed for " + c["name"] + ".", None), ("I can explain why I want to work on " + c["name"] + "'s products, with specifics.", None), ("I have stories ready for the themes above.", "fg:stories")])}
</section>'''
        toc.append((c['name'], c['id']))
    return ('Company-wise Preparation · FAANG Preparation', 'Preparation for Google, Amazon, Meta, Apple, Netflix and Microsoft interviews: documented hiring guidance with sources, and recommended preparation.',
            'Preparation by company, with what each company publishes about its hiring kept apart from general recommendations.', body, toc)


def roles_page(x, cols):
    links, esc, url = x['links'], x['esc'], x['url']
    names = {cid: title for cid, title, *_ in cols}
    from faang.plans import MOCKS
    mock_t = {m[0]: m[1] for m in MOCKS}
    body = f'<p>{x["inline"]("Choose your target role. Each path lists the skills, a learning order with links, a coding collection, case studies, a mock interview plan and a readiness checklist. Levels overlap: a senior engineer should also be comfortable with the earlier paths.")}</p>'
    toc = []
    for r in ROLES:
        mocks = ' · '.join(f'<a href="{url("mock-interviews/")}#{m}">{esc(mock_t[m])}</a>' for m in r['mocks'])
        body += f'''<section class="fg-role" id="{r["id"]}"><h2>{esc(r["name"])}</h2><p class="fg-meta">{esc(r["tagline"])}</p>
<p><strong>Required skills:</strong> {esc(", ".join(r["skills"]))}.</p>
<p><strong>Recommended learning order:</strong></p><ol>{"".join("<li>" + links([i]) + "</li>" for i in r["order"])}</ol>
<p><strong>Essential coding:</strong> <a href="{url("coding/")}#{r["coding"]}">{esc(names[r["coding"]])}</a></p>
<p><strong>Recommended case studies:</strong> {links(r["cases"])}</p>
<p><strong>Mock interview plan:</strong> {mocks}</p>
<p><strong>Readiness checklist:</strong></p>
{x["checklist"]("role-" + r["id"], [("I can explain each required skill with an example from my own work.", None), ("I have worked through the learning order above.", None), ("I have completed the mock interview plan.", "fg:mocks"), ("I have rated myself on the readiness self-assessment for this role.", "fg:readiness")])}
</section>'''
        toc.append((r['name'], r['id']))
    return ('Role-based Preparation · FAANG Preparation', 'Interview preparation paths for software engineers, data engineers, senior and staff data engineers, data architects, engineering managers and AI engineers.',
            'Preparation paths for seven roles, each built from existing lessons, problems and case studies.', body, toc)
