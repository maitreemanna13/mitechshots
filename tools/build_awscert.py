"""AWS Solutions Architect courses: SAA-C03 (Associate) and SAP-C03 (Professional).

Content: tools/awscert/ (formats in tools/awslib.py). The shared engine (tools/certkit.py) builds the course pages; this module
holds the AWS family settings and the pages only AWS has: the hub, architecture patterns and architect tools.
Course homes stay at certifications/<slug>/ (built by build_certs.py with certkit.cert_pages, which also builds each course's
Study Plan and Quizzes pages so the saved plan, checklist and quiz history keep working).
  certifications/aws-architect/ ...        shared by both courses: services, comparisons, exam keywords, patterns, cheat sheets, tools
"""
import json, re
import awslib
import build_pyref as pr
import certkit
from certkit import course_url, esc, e, inline, plain, stats, table_of, points, check_html, flow, LEVEL_NAME, bank_records  # noqa: F401 (bank_records: used by build_site)

COURSES = [
    dict(key='saa', slug='aws-solutions-architect-associate', code='SAA-C03', short='Associate', name='AWS Solutions Architect Associate',
         full='AWS Certified Solutions Architect – Associate', nq=65, scored=50, minutes=130, pass_mark='720', fee='USD 150', track='cloud',
         level='A', store='mt_awssaa_v1', cert_name='AWS Solutions Architect Associate',
         official='https://aws.amazon.com/certification/certified-solutions-architect-associate/'),
    dict(key='sap', slug='aws-solutions-architect-professional', code='SAP-C03', short='Professional', name='AWS Solutions Architect Professional',
         full='AWS Certified Solutions Architect – Professional', nq=75, scored=65, minutes=180, pass_mark='750', fee='USD 300', track='adv',
         level='P', store='mt_awssap_v1', cert_name='AWS Solutions Architect Professional',
         official='https://aws.amazon.com/certification/certified-solutions-architect-professional/'),
]

for _c in COURSES:
    _c.update(
        facts=[('Exam code', _c['code']), ('Questions', f'{_c["nq"]} ({_c["scored"]} scored, {_c["nq"] - _c["scored"]} unscored)'), ('Time', f'{_c["minutes"]} minutes'),
               ('Passing score', f'{_c["pass_mark"]} (scaled 100 to 1,000)'), ('Fee', _c['fee'])],
        mock_lead=(f'Full-length mock exams with the real exam\'s length and timing: {_c["nq"]} questions in {_c["minutes"]} minutes, weighted like the exam ({{w}}). '
                   'No question appears in two mocks or in the practice questions.'),
        score_note=(f'the result is your raw percentage correct. AWS reports a scaled score from 100 to 1,000 (pass mark {_c["pass_mark"]}) '
                    f'and the real exam includes {_c["nq"] - _c["scored"]} unscored questions, so a percentage here does not convert to an AWS score and is not a prediction of passing.'),
        skills=_c['key'] == 'sap', prof=_c['key'] == 'sap')
# (label, where, path): where 'c' = the course's own page, 's' = shared page
TABS = [('Overview', 'c', ''), ('Study Plan', 'c', 'study-plan/'), ('Learn by Domain', 'c', 'learn/'), ('AWS Services', 's', 'services/'),
        ('Compare Services', 's', 'compare/'), ('Architecture Patterns', 's', 'patterns/'), ('Hands-on Labs', 'c', 'labs/'),
        ('Scenario Practice', 'c', 'scenarios/'), ('Quizzes', 'c', 'quizzes/'), ('Mock Exams', 'c', 'mock-exams/'),
        ('Cheat Sheets', 's', 'cheat-sheets/'), ('My Progress', 'c', 'progress/')]
COST = {'free': ('Free tier eligible', 'Uses resources that the AWS Free Tier covers for new accounts; outside it, small charges apply.'),
        'low': ('Low cost', 'Small charges are likely (usually cents) while the resources exist. Clean up as soon as you finish.'),
        'paid': ('Chargeable', 'Creates resources that are billed by the hour or by data. Follow the cleanup steps the same day.'),
        'sim': ('No AWS account needed', 'A design and simulation exercise: nothing is created in AWS.')}
CATS = ['Compute', 'Containers', 'Serverless', 'Storage', 'Databases', 'Networking', 'Security', 'Analytics', 'Application integration',
        'Migration', 'Management and governance', 'Monitoring', 'DevOps', 'Disaster recovery', 'AI and Machine Learning', 'Cost management']
CMP_ATTRS = [('purpose', 'Purpose'), ('use', 'Use case and when to choose'), ('how', 'Architecture'), ('resilience', 'Availability'),
        ('performance', 'Scalability and performance'), ('security', 'Security'), ('pricing', 'Pricing model'), ('limits', 'Limitations'),
        ('avoid', 'When not to choose'), ('tip', 'Exam decision criteria')]
LAB_SAFETY = ('<div class="aw-safety rm-box" role="note"><h2>Before you start</h2><ul>'
          '<li><strong>Use your own sandbox account</strong>, ideally a separate account in an organization with a budget alert. This site never asks for credentials and never creates anything for you.</li>'
          '<li><strong>Costs are estimates.</strong> Each lab states what it creates and its assumptions. Check the <a href="https://aws.amazon.com/pricing/" rel="noopener" target="_blank">official pricing pages</a> and the '
          '<a href="https://calculator.aws/" rel="noopener" target="_blank">AWS Pricing Calculator</a> for your Region before you begin.</li>'
          '<li><strong>Clean up the same day.</strong> Every lab ends with cleanup steps; NAT gateways, load balancers, databases and endpoints bill by the hour.</li>'
          '<li><strong>Prefer a simulation?</strong> Labs marked “No AWS account needed” are design exercises; chargeable labs give a simulation alternative.</li></ul></div>')


def _svc_extra(site, sid):
    pats = [p for p in site.patterns if sid in awslib.split_list(p['head'][3])]
    return [f'<a href="{AWS.shared}patterns/?svc={sid}">Architecture scenarios ({len(pats)})</a>'] if pats else []


T = dict(
    unofficial='<p class="qz-disclaimer aw-unofficial" role="note"><strong>Unofficial study material.</strong> MiTechShots is not affiliated with or endorsed by Amazon Web Services. Exam details are summarised from the official AWS exam guides; always confirm them on the AWS Certification site.</p>',
    courses='AWS Solutions Architect courses', svc_guide='Service guide', full_ref='Full reference', svc_quiz='Practice quiz',
    example='Architecture example', scenario='Practical scenario', svcs_label='Services:', task_title='Exam task', unit='task statement', tasks_label='Exam tasks:',
    svc_find='Find a service', svc_find_ph='Name, keyword or use case', svc_h1='AWS services directory',
    svc_lead=('{n} services in {cats} categories, each with its purpose, which exam covers it, the exam tasks it serves, keywords and links to the full guide, '
              'a practice quiz and the official documentation. {guides} have a full service guide here and {cards} link to an existing MiTechShots reference.'),
    svc_desc='Searchable directory of {n} AWS services for the Solutions Architect Associate and Professional exams: purpose, exam relevance, keywords, guides and quizzes.',
    svc_title='AWS services directory for Solutions Architects', svc_tab='AWS Services', svc_crumb='AWS services', svc_topic='services', svc_kicker='service guide',
    svc_qcount='Practice questions on this service:', svc_related='Related services',
    svc_page_desc='{name} for AWS Solutions Architects: {purpose} Features, when to use it, security, resilience, pricing, limits and exam traps.',
    svc_page_title='Solutions Architect service guide', svc_kind='AWS service', svc_word='Service',
    cmp_tab='Compare Services', cmp_h1='Compare AWS services', cmp_crumb='Compare services', rows0='Compare any services',
    pick_h2='Compare any two or three services', pick_p='Pick services to see them side by side. {n} services have full comparison data.', pick_label='Service',
    cmp_lead=('{n} side-by-side comparisons of the services the exams ask you to choose between, each with a decision table of scenarios. '
              'Use the picker for any other pair, the <a href="{dec}">exam keyword decoder</a> to read requirements, and the <a href="{tools}">decision tools</a> to try choices.'),
    cmp_desc='{n} AWS service comparisons for Solutions Architect exams, with decision tables, exam traps and an interactive side-by-side picker.',
    cmp_title='Compare AWS services: decision tables for architects', cmp_group='service comparisons', cmp_group_desc='AWS service comparisons',
    dec_name='Exam keyword decoder', dec_fit='Services that can fit:', dec_bad='Misleading options', dec_reason='Architecture reasoning',
    dec_ph='A company needs ... with the least operational overhead ...',
    dec_lead=('{n} requirement phrases that decide AWS exam answers. For each: what it really means, which services can fit, the conditions that change the choice, '
              'and the options that look right but are not. The point is to weigh requirements, not to map one word to one service.'),
    dec_desc='Decode AWS exam requirements such as least operational overhead, most cost-effective and minimal downtime: {n} phrases with services, conditions and traps.',
    dec_title='AWS exam keyword decoder: reading requirements', dec_crumb='Exam keywords', dec_ld='AWS exam keyword decoder', dec_kind='Exam keyword',
    lab_safety=LAB_SAFETY,
    lab_lead=('. Each has an objective, a diagram, prerequisites, time, cost assumptions, permissions, steps with AWS CLI examples, '
              'expected results, validation, troubleshooting, cleanup and a knowledge check.'),
    lab_desc='{n} hands-on AWS labs for {code} with steps, CLI examples, cost notes, validation and cleanup.', perms_lang='json IAM policy',
    tools_name='Architect tools', tools_btn='Interactive architect tools',
    ch_lead=('short, printable sheets: service selection, limits, networking, security, databases, DR, migration, governance, cost and last-day revision. '
             'Use Print to save one as a PDF.'),
    ch_ph='e.g. Route 53, KMS, RTO',
    ch_desc='{n} printable AWS Solutions Architect cheat sheets for SAA-C03 and SAP-C03, including AWS in 30 minutes and last-day revision.',
    arch_label='Architecture:',
    scen_lead=('Choose your answer and submit: then you see why it is right, why each other option is wrong, the architecture, the exam keywords and links to the lesson, '
               'the service guide and the official documentation.'),
    quiz_multi='Multiple-response questions say how many answers to choose. ',
    search_title='Search the AWS Solutions Architect courses', search_ph='Search services, lessons, patterns and labs ( / )')

AWS = certkit.Family(
    key='aws', name='AWS Solutions Architect', brand='AWS', src=awslib.AWS, srcdir='tools/awscert', svc_file='services', builder='tools/build_awscert.py',
    checked='16 December 2026', modified='2026-12-16', modified_iso='2026-12-16',
    shared='certifications/aws-architect/', docs='https://docs.aws.amazon.com/', courses=COURSES, tabs=TABS, cost=COST, cats=CATS, cmp_attrs=CMP_ATTRS,
    lang={'bash': 'AWS CLI', 'json': 'JSON', 'yaml': 'YAML', 'python': 'Python', 'text': 'Text', 'hcl': 'Terraform', 'sql': 'SQL'}, cli_lang='bash',
    cli_note=('<p class="py-where">Shown for reference; not run by this site. '
              'Replace placeholder names and IDs, and never put access keys in code.</p>'),
    limits_main=False, track='cloud', store='mt_awsarch_v1', body_cls='', css=['assets/aws.css'], js=['assets/aws.js'], js_cfg={},
    assets=[('awscert/assets/aws.css', 'assets/aws.css'), ('awscert/assets/aws.js', 'assets/aws.js')], index='assets/aws-index.json',
    data_dir='assets/awscert/', mock_multi=5, last_day={'saa': 'associate-last-day', 'sap': 'professional-last-day'},
    levels={'saa': {'Easy': 'Beginner', 'Medium': 'Intermediate', 'Hard': 'Advanced'}, 'sap': {'Easy': 'Intermediate', 'Medium': 'Advanced', 'Hard': 'Advanced'}},
    svc_extra=_svc_extra, index_extra=lambda site: [], T=T)
F = AWS


def build_patterns(site):
    base = F.shared + 'patterns/'
    rows = [('All patterns', base, None)] + [(p['head'][1], f'{base}{p["head"][0]}/', None) for p in site.patterns]
    cards = ''.join(f'<a class="pr-card aw-pat" href="{base}{p["head"][0]}/" data-svc="{e(" ".join(awslib.split_list(p["head"][3])))}" data-lv="{e(" ".join(awslib.split_list(p["head"][2])))}">'
                    f'<span class="lvl lvl-{2 if "P" not in p["head"][2] else 3}">{" · ".join(LEVEL_NAME[l] for l in awslib.split_list(p["head"][2]))}</span>'
                    f'<strong>{n}. {esc(p["head"][1])}</strong><span>{inline(awslib.lines_of(p["x"]["req"][0][1])[0] if p["x"].get("req") else "")}</span>'
                    f'<small>{", ".join(site.svc[s]["name"] for s in awslib.split_list(p["head"][3])[:5])}</small></a>' for n, p in enumerate(site.patterns, 1))
    body = (f'<h1 class="display">AWS architecture patterns</h1><p class="lead">{len(site.patterns)} practical architectures: the business requirement, a diagram, the request or data flow, '
            'why each service was chosen, an alternative, security, scale, availability, cost, failure scenarios and an exam-style question.</p>'
            '<p class="aw-filtered" data-patfilter hidden></p>' + f'<div class="pr-cards aw-pats">{cards}</div>' + site.reviewed())
    desc = f'{len(site.patterns)} AWS architecture patterns with diagrams, data flow, service choices, alternatives, failure scenarios and exam questions.'
    site.frame(None, base, f'AWS architecture patterns for Solutions Architects · {site.ns["SITE"]}', desc, F.tab['Architecture Patterns'], body,
               [('AWS Solutions Architect', F.shared), ('Architecture patterns', base)], side=site.side(None, F.tab['Architecture Patterns'], rows, base),
               ld_obj=site.resource('AWS architecture patterns', desc, base, 'ItemList', numberOfItems=len(site.patterns)))
    site.add(base, 'tools/awscert/patterns.txt', 'AWS architecture patterns', desc, ['AWS', 'architecture'])
    for i, p in enumerate(site.patterns):
        slug, title, levels, svcs = p['head']
        u = f'{base}{slug}/'
        x = p['x']
        one = lambda t: x[t][0][1] if t in x else ''
        for need in ('req', 'flow', 'dataflow', 'services', 'alt', 'security', 'scale', 'avail', 'cost', 'failure', 'question'):
            assert one(need), (slug, need)
        sec = lambda h, inner, sid: f'<section id="{sid}"><h2>{h}</h2>{inner}</section>'
        q = awslib.parse_check(one('question'))
        sees = [awslib.cells(l) for l in awslib.lines_of(one('see'))]
        body = (f'<span class="kicker">Architecture pattern {i + 1} of {len(site.patterns)} · {" and ".join(LEVEL_NAME[l] for l in awslib.split_list(levels))}</span>'
                f'<h1 class="display">{esc(title)}</h1><div class="aw-svcrow">{site.svc_chips(awslib.split_list(svcs))}</div>'
                f'<div class="py-topic aw-patbody" id="pattern" data-key="t:pat/{slug}" data-url="{u}" data-title="{e(title)}">'
                + sec('Business requirement', points(one('req')), 'requirement') + sec('Architecture diagram', flow(one('flow')), 'diagram')
                + sec('Request and data flow', '<ol>' + ''.join(f'<li>{inline(l.removeprefix("- "))}</li>' for l in awslib.lines_of(one('dataflow'))) + '</ol>', 'flow')
                + sec('Services and why each was chosen', table_of(one('services')), 'services') + sec('Alternative architecture', pr.paras(one('alt')), 'alternative')
                + sec('Security', points(one('security')), 'security') + sec('Scalability', points(one('scale')), 'scalability')
                + sec('Availability', points(one('avail')), 'availability') + sec('Cost considerations', points(one('cost')), 'cost')
                + sec('Failure scenarios', table_of(one('failure')), 'failures') + sec('Exam-style question', check_html(q, f'pat-{slug}'), 'question')
                + (('<p class="aw-see"><strong>See also:</strong> ' + ' · '.join(f'<a href="{site.ref_url(r, "saa") or site.ref_url(r, "sap")}">{inline(l)}</a>' for r, l in sees) + '</p>') if sees else '')
                + f'<div class="py-acts">{pr.ACT_BTNS}</div></div>' + site.reviewed()
                + '<nav class="py-pn" aria-label="Patterns">' + (f'<a href="{base}{site.patterns[i - 1]["head"][0]}/"><small>Previous</small>{esc(site.patterns[i - 1]["head"][1])}</a>' if i else '<span></span>')
                + (f'<a class="is-next" href="{base}{site.patterns[i + 1]["head"][0]}/"><small>Next</small>{esc(site.patterns[i + 1]["head"][1])}</a>' if i + 1 < len(site.patterns) else '') + '</nav>')
        for r, _ in sees:
            assert site.ref_url(r, 'saa') or site.ref_url(r, 'sap'), (slug, r)
        toc = [('Business requirement', 'requirement'), ('Architecture diagram', 'diagram'), ('Request and data flow', 'flow'), ('Services and why', 'services'),
               ('Alternative', 'alternative'), ('Security', 'security'), ('Scalability', 'scalability'), ('Availability', 'availability'), ('Cost', 'cost'),
               ('Failure scenarios', 'failures'), ('Exam-style question', 'question')]
        desc = re.sub(r'[`*]', '', f'{title}: AWS architecture pattern. {plain(awslib.lines_of(one("req"))[0])} Diagram, data flow, service choices, alternatives and failure scenarios.')[:300]
        site.frame(None, u, f'{title}: AWS architecture pattern · {site.ns["SITE"]}', desc, F.tab['Architecture Patterns'], body,
                   [('AWS Solutions Architect', F.shared), ('Architecture patterns', base), (title, u)], side=site.side(None, F.tab['Architecture Patterns'], rows, u), toc=toc,
                   ld_obj=site.resource(title, desc, u, 'TechArticle', headline=title))
        site.add(u, 'tools/awscert/patterns.txt', f'Architecture pattern: {title}', desc, ['AWS', 'architecture'])


TOOLS = [('cidr', 'CIDR and subnet calculator'), ('dr', 'Disaster recovery selector'), ('service', 'AWS service selector'), ('storage', 'S3 storage class selector'),
         ('database', 'Database selector'), ('cost', 'Cost comparison calculator'), ('challenge', 'Architecture decision challenge')]


def challenges(site):
    """Decision challenge questions: each architecture pattern's question and each keyword decoder example."""
    out = []
    for p in site.patterns:
        for q, o, a, x in awslib.parse_check(p['x']['question'][0][1]):
            out.append({'q': inline(q), 'o': [inline(y) for y in o], 'a': a, 'x': inline(x), 'from': 'Pattern: ' + p['head'][1], 'u': f'{F.shared}patterns/{p["head"][0]}/'})
    for d in site.decoder:
        if d['x'].get('example'):
            for q, o, a, x in awslib.parse_check(d['x']['example'][0][1]):
                out.append({'q': inline(q), 'o': [inline(y) for y in o], 'a': a, 'x': inline(x), 'from': f'Exam keyword: “{d["head"][1]}”', 'u': f'{F.shared}compare/exam-keywords/#{d["head"][0]}'})
    return json.dumps(out, ensure_ascii=False).replace('</', '<' + chr(92) + '/')


def build_tools(site):
    u = F.shared + 'tools/'
    rows = [('Compare any services', F.shared + 'compare/', None), ('Exam keyword decoder', F.shared + 'compare/exam-keywords/', None), ('Architect tools', u, [(n, f'{u}#{i}') for i, n in TOOLS])]
    secs = ''.join(f'<section class="aw-tool rm-box" id="{i}" data-tool="{i}"><h2>{n}</h2><div class="aw-toolbody"><noscript>This tool needs JavaScript.</noscript></div></section>' for i, n in TOOLS)
    body = ('<h1 class="display">AWS architect tools</h1><p class="lead">Seven interactive tools that run in your browser: nothing is sent anywhere. '
            'Selectors explain their reasoning and the trade-offs; they are study aids, not a substitute for reading each service\'s documentation. '
            'The cost calculator uses only prices you enter from the official pricing pages: no prices are built in.</p>'
            + secs + f'<script type="application/json" class="aw-chdata">{challenges(site)}</script>' + '<p class="py-doc">Official pricing: <a href="https://aws.amazon.com/pricing/" rel="noopener" target="_blank">AWS pricing</a> · '
            '<a href="https://calculator.aws/" rel="noopener" target="_blank">AWS Pricing Calculator</a> · '
            '<a href="https://docs.aws.amazon.com/vpc/latest/userguide/subnet-sizing.html" rel="noopener" target="_blank">VPC subnet sizing</a></p>' + site.reviewed())
    desc = 'Free AWS architect tools: CIDR subnet calculator, disaster recovery selector, service, storage class and database selectors, cost comparison and a decision challenge.'
    site.frame(None, u, f'AWS architect tools: CIDR, DR, storage and cost · {site.ns["SITE"]}', desc, F.tab['Compare Services'], body,
               [('AWS Solutions Architect', F.shared), ('Architect tools', u)], side=site.side(None, F.tab['Compare Services'], rows, u), toc=[(n, i) for i, n in TOOLS],
               ld_obj=site.resource('AWS architect tools', desc, u, 'WebApplication', applicationCategory='EducationalApplication', operatingSystem='Any'))
    site.add(u, 'assets/aws.js', 'AWS architect tools', desc, ['AWS', 'CIDR', 'calculator', 'tools'])


def shared_hub(site):
    u = F.shared
    cards = ''.join(f'<a class="pr-card" href="{course_url(c)}"><span class="lvl lvl-{2 if c["key"] == "saa" else 3}">{c["code"]}</span><strong>{esc(c["name"])}</strong>'
                    f'<span>{stats(site, c)["topics"]} lessons · {stats(site, c)["unique"]} questions · {stats(site, c)["mocks"]} full mocks</span></a>' for c in F.courses)
    links = [('AWS services directory', 'services/'), ('Compare services', 'compare/'), ('Exam keyword decoder', 'compare/exam-keywords/'),
             ('Architecture patterns', 'patterns/'), ('Cheat sheets', 'cheat-sheets/'), ('Architect tools', 'tools/')]
    body = ('<h1 class="display">AWS Solutions Architect</h1><p class="lead">Two courses and the material they share. Choose a course, or go straight to the shared reference.</p>'
            f'<div class="pr-cards">{cards}</div><h2>Shared by both courses</h2><ul class="aw-cmplist">' + ''.join(f'<li><a href="{u}{p}">{n}</a></li>' for n, p in links) + '</ul>' + site.reviewed())
    desc = 'AWS Solutions Architect Associate (SAA-C03) and Professional (SAP-C03) preparation: courses, services, comparisons, patterns, cheat sheets and tools.'
    site.frame(None, u, f'AWS Solutions Architect: courses and reference · {site.ns["SITE"]}', desc, F.tab['Overview'], body,
               [('AWS Solutions Architect', u)], ld_obj=site.resource('AWS Solutions Architect courses', desc, u, 'ItemList', numberOfItems=2))
    site.add(u, 'tools/build_awscert.py', 'AWS Solutions Architect courses', desc, ['AWS', 'Solutions Architect'])


def build(ns):
    """Returns (pages, search rows). prepare() runs first so build_certs can use the course pages and the question bank."""
    site = ns['AWS_SITE']
    errs = certkit.check_mocks(site)
    if errs:
        raise SystemExit('AWS mock errors:\n  ' + '\n  '.join(errs))
    files = site.files
    shared_hub(site)
    certkit.build_services(site)
    certkit.build_compare(site)
    build_tools(site)
    build_patterns(site)
    certkit.build_cheats(site)
    for c in F.courses:
        certkit.build_learn(site, c)
        certkit.build_labs(site, c)
        certkit.build_scenarios(site, c, files)
        certkit.build_mocks(site, c, files)
        certkit.build_progress(site, c, files)
    return site.pages, site.search


def prepare(ns):
    """Read and check all content and write the question data (before the quiz bank and certification pages are built)."""
    import certs
    return certkit.prepare(ns, AWS, {'saa': certs.SAA_SET['questions'], 'sap': certs.SAP_SET['questions']})
