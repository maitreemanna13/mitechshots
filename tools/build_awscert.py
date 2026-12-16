"""AWS Solutions Architect courses: SAA-C03 (Associate) and SAP-C03 (Professional).

Content: tools/awscert/ (formats in tools/awslib.py). Course homes stay at certifications/<slug>/ (built by build_certs.py, which
also builds each course's Study Plan and Quizzes pages so the saved plan, checklist and quiz history keep working).
This module builds everything else:
  certifications/<slug>/learn/ ...         Learn by Domain: domain overview, syllabus coverage matrix, lesson pages
  certifications/<slug>/labs/ ...          Hands-on labs
  certifications/<slug>/scenarios/         Scenario practice (questions load as JSON when the page opens)
  certifications/<slug>/mock-exams/        Mini mocks and full-length mock exams
  certifications/<slug>/progress/          My Progress
  certifications/aws-architect/ ...        shared by both courses: services, comparisons, exam keywords, patterns, cheat sheets, tools
Page frame, topic progress, bookmarks and search are shared with the Python guide (assets/pyref.*, assets/sparkref.*).
"""
import hashlib, html, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import awslib
import build_pyref as pr

e = html.escape
esc = lambda s: html.escape(s, quote=False)
inline = awslib.inline
CHECKED = '16 December 2026'
SHARED = 'certifications/aws-architect/'
DOCS = 'https://docs.aws.amazon.com/'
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
BY_KEY = {c['key']: c for c in COURSES}
# (label, where, path): where 'c' = the course's own page, 's' = shared page
TABS = [('Overview', 'c', ''), ('Study Plan', 'c', 'study-plan/'), ('Learn by Domain', 'c', 'learn/'), ('AWS Services', 's', 'services/'),
        ('Compare Services', 's', 'compare/'), ('Architecture Patterns', 's', 'patterns/'), ('Hands-on Labs', 'c', 'labs/'),
        ('Scenario Practice', 'c', 'scenarios/'), ('Quizzes', 'c', 'quizzes/'), ('Mock Exams', 'c', 'mock-exams/'),
        ('Cheat Sheets', 's', 'cheat-sheets/'), ('My Progress', 'c', 'progress/')]
TAB = {t[0]: i for i, t in enumerate(TABS)}
COST = {'free': ('Free tier eligible', 'Uses resources that the AWS Free Tier covers for new accounts; outside it, small charges apply.'),
        'low': ('Low cost', 'Small charges are likely (usually cents) while the resources exist. Clean up as soon as you finish.'),
        'paid': ('Chargeable', 'Creates resources that are billed by the hour or by data. Follow the cleanup steps the same day.'),
        'sim': ('No AWS account needed', 'A design and simulation exercise: nothing is created in AWS.')}
LEVEL_NAME = {'A': 'Associate', 'P': 'Professional'}


def plain(x):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', inline(x)))).strip()


def course_url(c, path=''):
    return f'certifications/{c["slug"]}/{path}'


def tab_url(c, i):
    label, where, path = TABS[i]
    return course_url(c, path) if where == 'c' else SHARED + path


def flow(text):
    rows = []
    for line in awslib.lines_of(text):
        boxes = []
        for b in line.split(' -> '):
            name, _, note = b.partition(': ')
            boxes.append(f'<li><strong>{inline(name)}</strong>{f"<span>{inline(note)}</span>" if note else ""}</li>')
        rows.append('<ol class="sp-flow">' + ''.join(boxes) + '</ol>')
    return '<figure class="sp-diagram aw-diagram" aria-label="Architecture diagram">' + ''.join(rows) + '</figure>'


def table_of(text, cls=''):
    return pr.table([awslib.cells(l) for l in text.split('\n') if l.strip()], cls)


def points(text, cls='', title=''):
    li = ''.join(f'<li>{inline(l.removeprefix("- "))}</li>' for l in awslib.lines_of(text))
    return (f'<h4>{title}</h4>' if title else '') + f'<ul class="{cls}">{li}</ul>'


def code(arg, body):
    lang, _, title = (arg or 'text').partition(' ')
    name = {'bash': 'AWS CLI', 'json': 'JSON', 'yaml': 'YAML', 'python': 'Python', 'text': 'Text', 'hcl': 'Terraform', 'sql': 'SQL'}.get(lang, lang)
    return pr.code_block(body, name if not title else f'{name} · {title}', note='<p class="py-where">Shown for reference; not run by this site. '
                         'Replace placeholder names and IDs, and never put access keys in code.</p>' if lang == 'bash' else '')


def check_html(items, key):
    """Knowledge check: choose, then Check shows right or wrong and the explanation."""
    out = []
    for n, (q, opts, ans, why) in enumerate(items):
        name = f'{key}-{n}'
        multi = len(ans) > 1
        o = ''.join(f'<li><label><input type="{"checkbox" if multi else "radio"}" name="{e(name)}" value="{i}"> <span>{inline(x)}</span></label></li>' for i, x in enumerate(opts))
        out.append(f'<div class="aw-check" data-ans="{",".join(map(str, ans))}"><p class="aw-cq"><strong>{inline(q)}</strong>'
                   + (f' <em>(Choose {len(ans)}.)</em>' if multi else '') + f'</p><ol class="aw-opts" type="A">{o}</ol>'
                   f'<button type="button" class="py-act aw-go">Check</button><div class="aw-res" hidden></div>'
                   f'<details class="aw-why" hidden><summary>Show explanation</summary><p>{inline(why)}</p></details></div>')
    return '<div class="aw-checks"><h3>Quick knowledge check</h3>' + ''.join(out) + '</div>'


class Site:
    def __init__(self, ns):
        self.ns = ns
        self.syl = awslib.syllabus()
        self.services = awslib.services()
        self.svc = {s['id']: s for s in self.services}
        self.lessons = {c['key']: awslib.lessons(c['key']) for c in COURSES}
        self.compares = awslib.compares()
        self.decoder = awslib.decoder()
        self.patterns = awslib.patterns()
        self.labs = awslib.labs()
        self.cheats = awslib.cheats()
        self.practice = {c['key']: [q for q in awslib.questions('questions/*.txt', 'practice') if q['exam'] == c['key']] for c in COURSES}
        self.mocks = {c['key']: {} for c in COURSES}
        for q in awslib.questions('mocks/*.txt', 'mock'):
            n = int(re.search(r'(\d+)\.txt$', q['file']).group(1))
            self.mocks[q['exam']].setdefault(n, []).append(q)
        self.pages, self.search = [], []
        self.lesson_url = {}            # 'saa:page#topic' and 'saa:page' -> url
        for c in COURSES:
            for s in self.lessons[c['key']]:
                u = course_url(c, f'learn/{s["slug"]}/')
                self.lesson_url[f'{c["key"]}:{s["slug"]}'] = u
                for t in s['topics']:
                    self.lesson_url[f'{c["key"]}:{s["slug"]}#{t["id"]}'] = f'{u}#{t["id"]}'
        self.check()

    # ------------------------------------------------------------------ checks
    def check(self):
        errs = []
        sections = self.ns.get('_sections', {})
        for s in self.services:
            for _, card in s['x'].get('card', []):
                f, _, a = card.partition('#')
                if (f, a) not in sections and not (not a and os.path.exists(os.path.join(HERE, '..', f))):
                    errs.append(f'service {s["id"]}: no section {card}')
            for _, r in s['x'].get('related', []):
                errs += [f'service {s["id"]}: unknown related {x}' for x in awslib.split_list(r) if x not in self.svc]
        ids = set()
        for c in COURSES:
            valid = awslib.task_ids(self.syl, c['key'])
            for s in self.lessons[c['key']]:
                for t in s['topics']:
                    errs += [f'{c["key"]} {s["slug"]}#{t["id"]}: unknown task {x}' for x in t['tasks'] if x not in valid]
                    errs += [f'{c["key"]} {s["slug"]}#{t["id"]}: unknown service {x}' for x in t['svcs'] if x not in self.svc]
            for q in self.practice[c['key']] + [q for qs in self.mocks[c['key']].values() for q in qs]:
                if q['id'] in ids:
                    errs.append(f'duplicate question id {q["id"]}')
                ids.add(q['id'])
                if q['task'] not in valid:
                    errs.append(f'{q["id"]}: unknown task {q["task"]}')
                errs += [f'{q["id"]}: unknown service {x}' for x in q['svcs'] if x not in self.svc]
                if q.get('ref') and self.ref_url(q['ref'], c['key']) is None:
                    errs.append(f'{q["id"]}: unknown ref {q["ref"]}')
        for x in self.compares + self.patterns:
            errs += [f'{x["head"][0]}: unknown service {s}' for s in awslib.split_list(x['head'][3]) if s not in self.svc]
        # the same question text must not appear twice (practice and mocks are separate sets)
        seen = {}
        for c in COURSES:
            for q in self.practice[c['key']] + [q for qs in self.mocks[c['key']].values() for q in qs]:
                k = re.sub(r'\W+', ' ', (q.get('problem', '') + ' ' + q['q']).lower()).strip()     # scenario text + stem: shared stems are fine
                if k in seen:
                    errs.append(f'{q["id"]}: same question as {seen[k]}')
                seen[k] = q['id']
        if errs:
            raise SystemExit('AWS course errors:\n  ' + '\n  '.join(errs))

    def ref_url(self, ref, exam):
        """'page#topic' (lesson of this exam), 'saa:page#topic', 'svc:id', 'pattern:slug', 'compare:id', 'lab:slug', 'cheat:id' -> url"""
        kind, _, rest = ref.partition(':')
        if kind in ('saa', 'sap'):
            return self.lesson_url.get(ref)
        if kind == 'svc':
            return self.svc_url(rest) if rest in self.svc else None
        if kind == 'pattern':
            return f'{SHARED}patterns/{rest}/' if any(p['head'][0] == rest for p in self.patterns) else None
        if kind == 'compare':
            x = next((x for x in self.compares if x['head'][0] == rest), None)
            return f'{SHARED}compare/{group_slug(x["head"][2])}/#{rest}' if x else None
        if kind == 'lab':
            x = next((x for x in self.labs if x['head'][0] == rest), None)
            return course_url(BY_KEY[x['head'][2]], f'labs/{rest}/') if x else None
        if kind == 'cheat':
            return f'{SHARED}cheat-sheets/{rest}/' if any(x['id'] == rest for x in self.cheats) else None
        if kind == 'decoder':
            return f'{SHARED}compare/exam-keywords/#{rest}' if any(x['head'][0] == rest for x in self.decoder) else None
        if '#' not in ref and f'{exam}:{ref}' not in self.lesson_url:      # a bare topic id: find its lesson
            hits = [k for k in self.lesson_url if k.startswith(exam + ':') and k.endswith('#' + ref)]
            return self.lesson_url[hits[0]] if len(hits) == 1 else None
        return self.lesson_url.get(f'{exam}:{ref}')

    def topic_ref(self, ref, exam):
        """'roles-temp' -> 'iam-access#roles-temp' (bare topic ids are allowed in content)"""
        if ':' in ref or '#' in ref or f'{exam}:{ref}' in self.lesson_url:
            return ref
        hit = next(k for k in self.lesson_url if k.startswith(exam + ':') and k.endswith('#' + ref))
        return hit.split(':', 1)[1]

    def ref_title(self, ref, exam):
        ref = self.topic_ref(ref, exam) if not ref.partition(':')[0] in ('svc', 'pattern', 'compare', 'lab', 'decoder', 'cheat', 'saa', 'sap') else ref
        kind, _, rest = ref.partition(':')
        if kind == 'svc':
            return self.svc[rest]['name']
        if kind in ('pattern', 'compare', 'lab', 'decoder'):
            src = {'pattern': self.patterns, 'compare': self.compares, 'lab': self.labs, 'decoder': self.decoder}[kind]
            return next(x['head'][1] for x in src if x['head'][0] == rest)
        if kind == 'cheat':
            return next(x['title'] for x in self.cheats if x['id'] == rest)
        ex, r = (kind, rest) if kind in ('saa', 'sap') else (exam, ref)
        page, _, tid = r.partition('#')
        s = next(s for s in self.lessons[ex] if s['slug'] == page)
        return next(t['title'] for t in s['topics'] if t['id'] == tid) if tid else s['title']

    # ------------------------------------------------------------------ services
    def has_guide(self, s):
        return bool(s['x'].get('what'))

    def svc_url(self, sid):
        s = self.svc[sid]
        if self.has_guide(s):
            return f'{SHARED}services/{sid}/'
        card = s['x'].get('card')
        return card[0][1].replace(' ', '%20') if card else f'{SHARED}services/#{sid}'

    def svc_links(self, sid, exam='saa'):
        """Full guide · practice quiz · cheat sheet · scenarios · official docs for one service."""
        s = self.svc[sid]
        out = []
        if self.has_guide(s):
            out.append(f'<a href="{SHARED}services/{sid}/">Service guide</a>')
        for _, card in s['x'].get('card', []):
            out.append(f'<a href="{card.replace(" ", "%20")}">Full reference</a>')
        c = BY_KEY[exam] if (LEVEL_NAME['A' if exam == 'saa' else 'P'][0] in s['levels'] or True) else None
        out.append(f'<a href="{course_url(c, "quizzes/")}?svc={sid}#quiz-modes">Practice quiz</a>')
        sheets = [x for x in self.cheats if sid in re.findall(r'svc:([\w-]+)', x['ref'])]
        if sheets:
            out.append(f'<a href="{SHARED}cheat-sheets/{sheets[0]["id"]}/">Cheat sheet</a>')
        pats = [p for p in self.patterns if sid in awslib.split_list(p['head'][3])]
        if pats:
            out.append(f'<a href="{SHARED}patterns/?svc={sid}">Architecture scenarios ({len(pats)})</a>')
        for u, label in [awslib.cells(l) for l in awslib.lines_of(s['x']['doc'][0][1])][:1]:
            out.append(f'<a href="{e(u if u.startswith("http") else DOCS + u)}" rel="noopener" target="_blank">Official documentation</a>')
        return out

    def svc_chips(self, ids, exam='saa'):
        return ''.join(f'<a class="aw-svc" href="{self.svc_url(i)}">{esc(self.svc[i]["name"])}</a>' for i in ids)

    # ------------------------------------------------------------------ topic rendering (lessons and service guides)
    def topic_html(self, t, url, key, exam, title_tag='h2'):
        x = awslib.as_dict(t['parts'])
        one = lambda tag: x[tag][0][1] if tag in x else ''
        main, more = [], []
        main.append(f'<p class="py-what">{inline(one("what"))}</p>')
        if one('why'):
            main.append(f'<p class="py-why"><strong>Why it matters:</strong> {inline(one("why"))}</p>')
        if one('how'):
            main.append(f'<p class="sp-how"><strong>How it works:</strong> {inline(one("how"))}</p>')
        if one('use') or one('avoid'):
            main.append('<div class="aw-when">' + (f'<p><strong>Use it when:</strong> {inline(one("use"))}</p>' if one('use') else '')
                        + (f'<p><strong>Avoid it when:</strong> {inline(one("avoid"))}</p>' if one('avoid') else '') + '</div>')
        for tag, arg, b in t['parts']:
            if tag == 'flow':
                main.append(flow(b))
            elif tag == 'table':
                main.append(table_of(b))
            elif tag == 'code':
                main.append(code(arg, b))
        if one('keywords'):
            main.append('<p class="aw-kw"><strong>Exam keywords:</strong> ' + ''.join(f'<span class="py-chip">{esc(k.strip())}</span>' for k in one('keywords').split(',') if k.strip()) + '</p>')
        if 'features' in x or 'deep' in x or one('internals'):
            body = (points(one('features'), '', 'Key features') if 'features' in x else '')
            body += ''.join((f'<h4>{inline(a)}</h4>' if a else '') + pr.paras(b) for a, b in x.get('deep', []))
            body += (f'<h4>How it works internally</h4>{pr.paras(one("internals"))}' if one('internals') else '')
            more.append(('Deep dive', body))
        if one('example'):
            more.append(('Architecture example', pr.paras(one('example'))))
        prod = ''.join(points(one(k), '', h) for k, h in (('security', 'Security'), ('resilience', 'Availability and resilience'),
                                                           ('performance', 'Performance'), ('pricing', 'Pricing model'), ('limits', 'Limits and quotas'),
                                                           ('best', 'Best practices')) if k in x)
        if one('prod'):
            prod += pr.paras(one('prod'))
        if prod:
            more.append(('Production considerations', prod))
        if one('tip') or 'traps' in x:
            more.append(('Exam tip', (f'<p>{inline(one("tip"))}</p>' if one('tip') else '') + (points(one('traps'), '', 'Common exam traps') if 'traps' in x else '')))
        if 'mistakes' in x:
            more.append(('Common mistakes', points(one('mistakes'))))
        if 'scenario' in x:
            qs = [[p.strip() for p in l.split(' || ', 1)] for l in awslib.lines_of(one('scenario'))]
            more.append(('Practical scenario', ''.join(f'<p><strong>{inline(q)}</strong></p><p>{inline(a)}</p>' for q, a in qs)))
        details = ''.join(f'<details class="py-more aw-more"><summary>{h}</summary>{b}</details>' for h, b in more)
        chk = check_html(awslib.parse_check(one('check')), key.replace(':', '-').replace('/', '-')) if 'check' in x else ''
        sees = [awslib.cells(l) for a, b in x.get('see', []) for l in awslib.lines_of(b)]
        see = ''
        if sees:
            see = '<p class="aw-see"><strong>See also:</strong> ' + ' · '.join(f'<a href="{self.ref_url(r, exam) or "#"}">{inline(lbl)}</a>' for r, lbl in sees) + '</p>'
            for r, _ in sees:
                assert self.ref_url(r, exam), (url, 'unknown see', r)
        svcs = ''
        if t.get('svcs'):
            svcs = '<div class="aw-svcrow"><strong>Services:</strong> ' + self.svc_chips(t['svcs'], exam) + '</div>'
        docs = [awslib.cells(l) for a, b in x.get('doc', []) for l in awslib.lines_of(b)]
        doc = ('<p class="py-doc">Official documentation: ' + ' · '.join(f'<a href="{e(u if u.startswith("http") else DOCS + u)}" target="_blank" rel="noopener">{inline(l)}</a>' for u, l in docs) + '</p>') if docs else ''
        tasks = ''.join(f'<span class="aw-task" title="Exam task {e(k)}">{esc(k)}</span>' for k in t.get('tasks', []))
        return (f'<section class="py-topic aw-topic" id="{t["id"]}" data-key="{e(key)}" data-url="{e(url)}" data-title="{e(plain(t["title"]))}">'
                f'<div class="py-thead"><{title_tag}>{inline(t["title"])}</{title_tag}>{tasks}</div>{"".join(main)}{details}{chk}{svcs}{see}{doc}'
                f'<div class="py-acts">{pr.ACT_BTNS}</div></section>')

    # ------------------------------------------------------------------ frame
    def frame(self, c, path, title, desc, tab, body, crumbs, side='', toc=None, ld_obj=None, store=None, extra_js='', cls='', robots=''):
        ns = self.ns
        head, header, footer, ld, breadcrumb_ld = ns['head'], ns['header'], ns['footer'], ns['ld'], ns['breadcrumb_ld']
        BASE_URL = ns['BASE_URL']
        all_crumbs = [('Home', ''), ('Certifications', 'certifications/')] + crumbs
        crumb_html = ('<nav class="crumbs" aria-label="Breadcrumb">' + '<span aria-hidden="true">/</span>'.join(
            (f'<a href="{u or "index.html"}">{esc(n)}</a>' if i < len(all_crumbs) - 1 else f'<span aria-current="page">{esc(n)}</span>') for i, (n, u) in enumerate(all_crumbs)) + '</nav>')
        mtp = json.dumps({'kind': 'guide', 'url': path, 'title': title.split(' · ')[0], 'track': 'cloud'}, ensure_ascii=False).replace('</', '<\\/')
        v = self.v
        extra = (f'{robots}<link rel="stylesheet" href="assets/pyref.css?v={v}">\n<link rel="stylesheet" href="assets/sparkref.css?v={v}">\n'
                 f'<link rel="stylesheet" href="assets/aws.css?v={v}">\n')
        h = head(title, desc, extra, page=path, ld_html='')
        h = h.replace('</head>', (ld(ld_obj) if ld_obj else '') + ld(breadcrumb_ld(all_crumbs)) + '</head>', 1)
        toc_html = (f'<aside class="py-toc" aria-label="On this page"><h2>On this page</h2><ul>' + ''.join(f'<li><a href="{path}#{i}">{inline(t)}</a></li>' for t, i in toc) + '</ul></aside>') if toc else ''
        grid = 'py-grid' + (' has-side' if side else '') + (' has-toc' if toc else '')
        tabs = self.tabs_html(c, tab)
        doc = f'''{h}
<body class="py-page sp-page aw-page {cls}" data-track="{c["track"] if c else "cloud"}" data-course="{c["key"] if c else ""}">
{header()}
<main id="main" class="py">
  <div class="container">
    {crumb_html}
    {tabs}
    {self.tools}
    <div class="{grid}">{side}<div class="py-body">
{body}
    </div>{toc_html}</div>
    <p class="qz-disclaimer aw-unofficial" role="note"><strong>Unofficial study material.</strong> MiTechShots is not affiliated with or endorsed by Amazon Web Services. Exam details are summarised from the official AWS exam guides; always confirm them on the AWS Certification site.</p>
  </div>
</main>
<script>window.MT_PAGE = {mtp}; window.MT_PYREF = {{ v: "{v}", key: "{store or (c["store"] if c else "mt_awsarch_v1")}", name: "AWS", items: ".py-topic, .py-q" }};
window.MT_AWS = {json.dumps({"course": c["key"] if c else "", "shared": SHARED, "courses": {k["key"]: {"slug": k["slug"], "code": k["code"], "short": k["short"], "store": k["store"]} for k in COURSES}})};</script>
{extra_js}
{footer()}'''
        doc = doc.replace('<head>\n', '<head>\n<base href="/">\n', 1).replace('href="#main"', f'href="{path}#main"')
        doc = doc.replace('</body>', f'<script src="assets/pyref.js?v={v}" defer></script>\n<script src="assets/sparkref.js?v={v}" defer></script>\n'
                                     f'<script src="assets/aws.js?v={v}" defer></script>\n</body>')
        doc = re.sub(r'href="([^"]* Reference\.html)', lambda m: 'href="' + m.group(1).replace(' ', '%20'), doc)
        ns['write'](path + 'index.html', doc)

    def tabs_html(self, c, current):
        cc = c or COURSES[0]
        lis = ''.join(f'<li><a href="{tab_url(cc, i)}" data-tab="{i}"{" data-ctab" if TABS[i][1] == "c" else ""}{" aria-current=page" if i == current else ""}>{n}</a></li>'
                      for i, (n, _, _) in enumerate(TABS))
        switch = ''
        if c is None:      # shared page: choose which course the tab bar opens
            switch = ('<div class="aw-switch" role="group" aria-label="Course">' + ''.join(
                f'<button type="button" class="qc-pill" data-course="{k["key"]}" aria-pressed="{"true" if k is COURSES[0] else "false"}">{k["code"]}</button>' for k in COURSES) + '</div>')
        name = f'{cc["name"]} ({cc["code"]})' if c else 'AWS Solutions Architect courses'
        return f'<nav class="py-tabs sp-tabs aw-tabs" aria-label="{e(name)} sections">{switch}<ul>{lis}</ul></nav>'

    def side(self, c, tab, rows, current, title=None):
        """rows: [(label, url, sub-rows or None)]"""
        out = []
        for label, u, sub in rows:
            here = u == current
            s = ''
            if here and sub:
                s = '<ul>' + ''.join(f'<li><a href="{su}">{inline(sl)}</a></li>' for sl, su in sub) + '</ul>'
            out.append(f'<li{" class=is-here" if here else ""}><a href="{u}"{" aria-current=page" if here else ""}>{inline(label)}</a>{s}</li>')
        cc = c or COURSES[0]
        other = ''.join(f'<li><a href="{tab_url(cc, i)}"{" data-ctab" if TABS[i][1] == "c" else ""} data-tab="{i}">{n}</a></li>' for i, (n, _, _) in enumerate(TABS) if i != tab)
        return (f'<nav class="py-side" id="py-side" aria-label="Topics"><button type="button" class="py-sideclose" aria-label="Close the topic list">×</button>'
                f'<h2>{esc(title or TABS[tab][0])}</h2><ol class="sp-side">{"".join(out)}</ol><h2>Other tabs</h2><ol class="sp-other">{other}</ol></nav>')

    def resource(self, title, desc, path, kind='LearningResource', **more):
        ns = self.ns
        return dict({'@context': 'https://schema.org', '@type': kind, 'name': title, 'description': desc, 'url': ns['BASE_URL'] + path, 'inLanguage': 'en',
                     'isAccessibleForFree': True, 'author': ns['ORG'], 'publisher': ns['ORG'], 'dateModified': '2026-12-16'}, **more)

    def add(self, path, src, title, desc, topics):
        self.pages.append((path, src))
        self.search.append(dict(title=title, desc=desc[:400], topics=topics, url=path, track='AWS Solutions Architect', key='cloud', q=1))

    def reviewed(self):
        return f'<p class="aw-reviewed">Last reviewed {CHECKED} against the official AWS documentation and exam guides.</p>'


NOT_COVERED = '<em>Not yet covered</em>'


def group_slug(g):
    return re.sub(r'[^a-z0-9]+', '-', g.lower()).strip('-')


def domain_of(syl, exam, task):
    """'1.2' or '1.2.3' -> domain dict"""
    return next(d for d in syl[exam]['domains'] if d['id'] == task.split('.')[0])


# ====================================================================== page builders
def stats(site, c):
    k = c['key']
    topics = sum(len(s['topics']) for s in site.lessons[k])
    prac = site.practice[k] + site.legacy[k]
    mocks = site.mocks[k]
    labs = [x for x in site.labs if x['head'][2] == k]
    mins = topics * 6 + sum(int(x['head'][3]) for x in labs) + len(prac) * 2 + len(mocks) * c['minutes']
    return dict(domains=len(site.syl[k]['domains']), lessons=len(site.lessons[k]), topics=topics, practice=len(prac),
                scenarios=sum(1 for q in prac if q.get('problem')), mocks=len(mocks), mockq=sum(len(v) for v in mocks.values()),
                labs=len(labs), hours=round(mins / 60), unique=len(prac) + sum(len(v) for v in mocks.values()))


def build_learn(site, c):
    k, syl = c['key'], site.syl
    pages = site.lessons[k]
    base = course_url(c, 'learn/')
    by_dom = {d['id']: [s for s in pages if str(s['domain']) == d['id']] for d in syl[k]['domains']}
    rows = [('Domains and coverage', base, [(d['name'], f'{base}#d{d["id"]}') for d in syl[k]['domains']])]
    for d in syl[k]['domains']:
        for s in by_dom[d['id']]:
            rows.append((f'{d["id"]}. {s["short"]}', site.lesson_url[f'{k}:{s["slug"]}'], [(t['title'], f'{site.lesson_url[k + ":" + s["slug"]]}#{t["id"]}') for t in s['topics']]))
    # coverage: task or skill -> lessons, practice, mocks, labs
    cover = {}
    def mark(task, kind, ref):
        cover.setdefault(task, {}).setdefault(kind, []).append(ref)
    for s in pages:
        for t in s['topics']:
            for x in t['tasks']:
                mark(x, 'lesson', (t['title'], f'{site.lesson_url[k + ":" + s["slug"]]}#{t["id"]}'))
    for q in site.practice[k]:
        mark(q['task'], 'practice', q['id'])
    for n, qs in site.mocks[k].items():
        for q in qs:
            mark(q['task'], 'mock', q['id'])
    for lab in site.labs:
        if lab['head'][2] == k:
            for x in awslib.split_list(lab['head'][5]):
                mark(x, 'lab', (lab['head'][1], course_url(c, f'labs/{lab["head"][0]}/')))
    def roll(tid, kind):           # a task counts its skills too
        return [r for key, v in cover.items() if key == tid or key.startswith(tid + '.') for r in v.get(kind, [])]
    matrix, gaps = [], []
    for d in syl[k]['domains']:
        for t in d['tasks']:
            units = [(t['id'], t['title'])] if k == 'saa' else [(sid, txt) for sid, txt in t['skills']]
            for uid, txt in units:
                ls, pq, mq, lb = roll(uid, 'lesson'), roll(uid, 'practice'), roll(uid, 'mock'), roll(uid, 'lab')
                if not ls:
                    gaps.append(uid)
                links = ' · '.join(f'<a href="{u}">{inline(n)}</a>' for n, u in ls[:4]) + (f' <small>+{len(ls) - 4} more</small>' if len(ls) > 4 else '')
                short = txt if k == 'saa' else re.sub(r' \(for example.*$', '', txt)
                matrix.append(f'<tr><th scope="row"><span class="aw-task">{esc(uid)}</span> {esc(short)}</th>'
                              f'<td>{links or NOT_COVERED}</td><td>{len(pq)}</td><td>{len(mq)}</td><td>{len(lb)}</td></tr>')
    site.gaps[k] = gaps
    dom_html = ''
    for d in syl[k]['domains']:
        cards = ''.join(f'<a class="pr-card" href="{site.lesson_url[k + ":" + s["slug"]]}"><span class="lvl lvl-2">{len(s["topics"])} topics</span><strong>{esc(s["title"])}</strong>'
                        f'<span>{inline(s["intro"][:180])}{"…" if len(s["intro"]) > 180 else ""}</span>'
                        f'<small class="py-prog" data-prefix="t:{s["slug"]}/" data-total="{len(s["topics"])}">{len(s["topics"])} topics</small></a>' for s in by_dom[d['id']])
        tasks = ''.join(f'<li><span class="aw-task">{t["id"]}</span> {esc(t["title"])}</li>' for t in d['tasks'])
        dom_html += (f'<section class="aw-dom" id="d{d["id"]}"><h2>Domain {d["id"]}: {esc(d["name"])} <small>{d["weight"]}% of scored content</small></h2>'
                     f'<ul class="aw-tasks">{tasks}</ul><div class="pr-cards">{cards}</div></section>')
    unit = 'task statement' if k == 'saa' else 'skill'
    body = (f'<h1 class="display">Learn by domain: {esc(c["code"])}</h1>'
            f'<p class="lead">Lessons follow the official {c["code"]} outline: {len(syl[k]["domains"])} domains, '
            f'{sum(len(d["tasks"]) for d in syl[k]["domains"])} task statements'
            + (f' and {sum(len(t["skills"]) for d in syl[k]["domains"] for t in d["tasks"])} skills' if k == 'sap' else '') +
            f'. Each topic gives the main idea in a minute or two; open the expandable parts for depth, production detail and exam tips.</p>'
            + (f'<p class="aw-note">Professional lessons assume the Associate material. Where a topic builds on it, the lesson links to the '
               f'<a href="{course_url(COURSES[0], "learn/")}">Associate lesson</a> instead of repeating it.</p>' if k == 'sap' else '')
            + dom_html +
            f'<section id="coverage"><h2>Syllabus coverage matrix</h2><p>Every official {unit} with the lessons that teach it and how many practice questions, '
            f'mock exam questions and labs test it. Source: <a href="{syl[k]["guide"]}" rel="noopener" target="_blank">official exam guide</a>, checked {CHECKED}.</p>'
            f'<div class="py-tbl aw-matrix" tabindex="0"><table><thead><tr><th>{unit.capitalize()}</th><th>Lessons</th><th>Practice</th><th>Mock</th><th>Labs</th></tr></thead>'
            f'<tbody>{"".join(matrix)}</tbody></table></div></section>' + site.reviewed())
    toc = [(f'Domain {d["id"]}: {d["name"]}', f'd{d["id"]}') for d in syl[k]['domains']] + [('Syllabus coverage matrix', 'coverage')]
    desc = f'Learn the {c["code"]} exam by domain: original lessons for every official task statement, with a syllabus coverage matrix.'
    site.frame(c, base, f'Learn by domain: {c["name"]} ({c["code"]}) · {site.ns["SITE"]}', desc, TAB['Learn by Domain'], body,
               [(c['name'], course_url(c)), ('Learn by domain', base)], side=site.side(c, TAB['Learn by Domain'], rows, base), toc=toc,
               ld_obj=site.resource(f'{c["name"]}: learn by domain', desc, base, 'Course', provider=site.ns['ORG']))
    site.add(base, 'tools/awscert/syllabus.txt', f'{c["name"]}: learn by domain', desc, ['AWS', c['code']])
    # lesson pages
    order = [s for d in syl[k]['domains'] for s in by_dom[d['id']]]
    for i, s in enumerate(order):
        u = site.lesson_url[f'{k}:{s["slug"]}']
        d = next(x for x in syl[k]['domains'] if x['id'] == str(s['domain']))
        links = ''.join(f'<li><a href="{site.ref_url(l[0], k) or l[0]}">{inline(l[1])}</a></li>' for l in s['links'])
        rev = (f'<section class="py-rev" aria-labelledby="revise"><h2 id="revise">Revise in two minutes</h2><ul>{"".join(f"<li>{inline(x)}</li>" for x in s["revise"])}</ul></section>' if s['revise'] else '')
        tasks = sorted({x for t in s['topics'] for x in t['tasks']}, key=lambda z: [int(p) for p in z.split('.')])
        pn = (f'<nav class="py-pn" aria-label="Lessons">' + (f'<a href="{site.lesson_url[k + ":" + order[i - 1]["slug"]]}"><small>Previous</small>{esc(order[i - 1]["title"])}</a>' if i else '<span></span>')
              + (f'<a class="is-next" href="{site.lesson_url[k + ":" + order[i + 1]["slug"]]}"><small>Next</small>{esc(order[i + 1]["title"])}</a>' if i + 1 < len(order)
                 else f'<a class="is-next" href="{course_url(c, "scenarios/")}"><small>Next</small>Scenario practice</a>') + '</nav>')
        body = (f'<span class="kicker">Domain {d["id"]} · {esc(d["name"])} · {d["weight"]}%</span><h1 class="display">{esc(s["title"])}</h1><p class="lead">{inline(s["intro"])}</p>'
                f'<p class="aw-tasksline">Exam tasks: ' + ''.join(f'<span class="aw-task">{x}</span>' for x in tasks) + '</p>'
                f'<div class="py-jump"><span class="py-prog" data-prefix="t:{s["slug"]}/" data-total="{len(s["topics"])}">{len(s["topics"])} topics</span>'
                f'<button type="button" class="py-act sp-openall" hidden>Expand all</button></div>'
                + (f'<ul class="sp-links">{links}</ul>' if links else '') + rev
                + ''.join(site.topic_html(t, f'{u}#{t["id"]}', f't:{s["slug"]}/{t["id"]}', k) for t in s['topics'])
                + f'<p class="aw-quizme"><a class="btn btn-line" href="{course_url(c, "quizzes/")}?dom={d["id"]}#quiz-modes">Practise this domain</a> <a class="btn btn-line" href="{course_url(c, "scenarios/")}?dom={d["id"]}">Scenarios for this domain</a></p>'
                + site.reviewed() + pn)
        toc = ([('Revise in two minutes', 'revise')] if s['revise'] else []) + [(t['title'], t['id']) for t in s['topics']]
        desc = re.sub(r'[`*]', '', f'{plain(s["intro"])} {c["code"]} lesson: {len(s["topics"])} topics.')[:300]
        site.frame(c, u, f'{s["title"]} · {c["code"]} · {site.ns["SITE"]}', desc, TAB['Learn by Domain'], body,
                   [(c['name'], course_url(c)), ('Learn by domain', base), (s['short'], u)], side=site.side(c, TAB['Learn by Domain'], rows, u), toc=toc,
                   ld_obj=site.resource(s['title'], desc, u, 'TechArticle', headline=s['title'], teaches=[plain(t['title']) for t in s['topics']]))
        site.add(u, f'tools/awscert/{s["file"]}', f'{c["code"]}: {s["title"]}', ', '.join(plain(t['title']) for t in s['topics']), ['AWS', c['code'], d['name']])


CATS = ['Compute', 'Containers', 'Serverless', 'Storage', 'Databases', 'Networking', 'Security', 'Analytics', 'Application integration',
        'Migration', 'Management and governance', 'Monitoring', 'DevOps', 'Disaster recovery', 'AI and Machine Learning', 'Cost management']


def lvl_badges(levels):
    return ''.join(f'<span class="aw-lv aw-lv-{l}">{LEVEL_NAME[l]}</span>' for l in levels)


def build_services(site):
    base = SHARED + 'services/'
    by_cat = {cat: [s for s in site.services if s['cat'] == cat] for cat in CATS}
    unknown = {s['cat'] for s in site.services} - set(CATS)
    assert not unknown, unknown
    guides = [s for s in site.services if site.has_guide(s)]
    rows = [('Service directory', base, [(cat, f'{base}#{group_slug(cat)}') for cat in CATS if by_cat[cat]])] + \
           [(s['name'], f'{base}{s["id"]}/', None) for s in sorted(guides, key=lambda s: s['name'].lower())]
    def card(s):
        x = s['x']
        one = lambda t: x[t][0][1] if t in x else ''
        kw = ''.join(f'<span class="py-chip">{esc(k.strip())}</span>' for k in one('keywords').split(',')[:6] if k.strip())
        rel = ', '.join(f'<a href="{site.svc_url(r)}">{esc(site.svc[r]["name"])}</a>' for r in awslib.split_list(one('related')))
        tasks = ''.join(f'<span class="aw-task">{esc(t)}</span>' for t in s['tasks'])
        feats = ''.join(f'<li>{inline(l)}</li>' for l in awslib.lines_of(one('features'))[:3])
        links = ' · '.join(site.svc_links(s['id'], 'saa' if 'A' in s['levels'] else 'sap'))
        words = ' '.join([s['name'], s['cat'], one('keywords'), one('purpose')]).lower()
        return (f'<article class="aw-card" id="{s["id"]}" data-cat="{e(s["cat"])}" data-lv="{" ".join(s["levels"])}" data-w="{e(words)}">'
                f'<h3>{esc(s["name"])}</h3><p class="aw-purpose">{inline(one("purpose"))}</p><p class="aw-badges">{lvl_badges(s["levels"])}{tasks}</p>'
                + (f'<ul class="aw-feats">{feats}</ul>' if feats else '') + (f'<p class="aw-kw">{kw}</p>' if kw else '')
                + (f'<p class="aw-tip"><strong>Quick revision:</strong> {inline(one("tip"))}</p>' if one('tip') else '')
                + (f'<p class="aw-rel"><strong>Related:</strong> {rel}</p>' if rel else '') + f'<p class="aw-links">{links}</p></article>')
    secs = ''.join(f'<section class="aw-cat" id="{group_slug(cat)}"><h2>{esc(cat)} <small>{len(by_cat[cat])}</small></h2><div class="aw-cards">'
                   + ''.join(card(s) for s in sorted(by_cat[cat], key=lambda s: s['name'].lower())) + '</div></section>' for cat in CATS if by_cat[cat])
    filt = ('<div class="aw-filter rm-box"><label for="aw-q"><strong>Find a service</strong></label> <input type="search" id="aw-q" placeholder="Name, keyword or use case" autocomplete="off">'
            '<div class="qc-pills" role="group" aria-label="Exam"><button type="button" class="qc-pill" data-lv="" aria-pressed="true">All</button>'
            '<button type="button" class="qc-pill" data-lv="A" aria-pressed="false">Associate</button><button type="button" class="qc-pill" data-lv="P" aria-pressed="false">Professional</button></div>'
            '<p class="aw-count" data-count></p></div>')
    n_card = sum(1 for s in site.services if s['x'].get('card'))
    body = (f'<h1 class="display">AWS services directory</h1><p class="lead">{len(site.services)} services in {sum(1 for c in CATS if by_cat[c])} categories, '
            f'each with its purpose, which exam covers it, the exam tasks it serves, keywords and links to the full guide, a practice quiz and the official documentation. '
            f'{len(guides)} have a full service guide here and {n_card} link to an existing MiTechShots reference.</p>{filt}<div class="aw-dir">{secs}</div>' + site.reviewed())
    desc = f'Searchable directory of {len(site.services)} AWS services for the Solutions Architect Associate and Professional exams: purpose, exam relevance, keywords, guides and quizzes.'
    site.frame(None, base, f'AWS services directory for Solutions Architects · {site.ns["SITE"]}', desc, TAB['AWS Services'], body,
               [('AWS Solutions Architect', SHARED), ('AWS services', base)], side=site.side(None, TAB['AWS Services'], rows, base),
               toc=[(c, group_slug(c)) for c in CATS if by_cat[c]], ld_obj=site.resource('AWS services directory', desc, base, 'ItemList', numberOfItems=len(site.services)))
    site.add(base, 'tools/awscert/services.txt', 'AWS services directory', desc, ['AWS', 'services'])
    for s in guides:
        u = f'{base}{s["id"]}/'
        x = s['x']
        one = lambda t: x[t][0][1] if t in x else ''
        cmp_ = [cx for cx in site.compares if s['id'] in awslib.split_list(cx['head'][3])]
        pats = [p for p in site.patterns if s['id'] in awslib.split_list(p['head'][3])]
        labs = [lb for lb in site.labs if s['id'] in re.findall(r'svc:([\w-]+)', ' '.join(b for _, _, b in lb['parts'])) or s['id'] in lb['head'][1].lower()]
        nq = {c['key']: sum(1 for q in site.practice[c['key']] if s['id'] in q['svcs']) for c in COURSES}
        rel = ''.join(f'<li><a href="{site.svc_url(r)}">{esc(site.svc[r]["name"])}</a>: {inline(site.svc[r]["x"]["purpose"][0][1])}</li>' for r in awslib.split_list(one('related')))
        extra = ''
        if cmp_:
            extra += '<h3>Compare</h3><ul>' + ''.join(f'<li><a href="{site.ref_url("compare:" + cx["head"][0], "saa")}">{esc(cx["head"][1])}</a></li>' for cx in cmp_) + '</ul>'
        if pats:
            extra += '<h3>Architecture patterns that use it</h3><ul>' + ''.join(f'<li><a href="{SHARED}patterns/{p["head"][0]}/">{esc(p["head"][1])}</a></li>' for p in pats) + '</ul>'
        topic = {'id': 'guide', 'title': f'{s["name"]} at a glance', 'tasks': s['tasks'], 'svcs': [], 'parts': s['parts']}
        body = (f'<span class="kicker">{esc(s["cat"])} · service guide</span><h1 class="display">{esc(s["name"])}</h1><p class="lead">{inline(one("purpose"))}</p>'
                f'<p class="aw-badges">{lvl_badges(s["levels"])}' + ''.join(f'<span class="aw-task">{esc(t)}</span>' for t in s['tasks']) + '</p>'
                f'<p class="aw-links aw-quick">{" · ".join(site.svc_links(s["id"], "saa" if "A" in s["levels"] else "sap"))}</p>'
                f'<p class="aw-qcount">Practice questions on this service: ' + ' · '.join(f'<a href="{course_url(c, "quizzes/")}?svc={s["id"]}#quiz-modes">{c["code"]}: {nq[c["key"]]}</a>' for c in COURSES) + '</p>'
                + site.topic_html(topic, u + '#guide', f't:svc/{s["id"]}', 'saa', 'h2')
                + (f'<section id="related"><h2>Related services</h2><ul>{rel}</ul>{extra}</section>' if rel or extra else '') + site.reviewed())
        desc = re.sub(r'[`*]', '', f'{s["name"]} for AWS Solutions Architects: {plain(one("purpose"))} Features, when to use it, security, resilience, pricing, limits and exam traps.')[:300]
        site.frame(None, u, f'{s["name"]}: Solutions Architect service guide · {site.ns["SITE"]}', desc, TAB['AWS Services'], body,
                   [('AWS Solutions Architect', SHARED), ('AWS services', base), (s['name'], u)], side=site.side(None, TAB['AWS Services'], rows, u),
                   toc=[('At a glance', 'guide')] + ([('Related services', 'related')] if rel or extra else []),
                   ld_obj=site.resource(s['name'], desc, u, 'TechArticle', headline=f'{s["name"]} service guide'))
        site.add(u, 'tools/awscert/services.txt', f'{s["name"]} service guide', plain(one('purpose')), ['AWS', s['name'], s['cat']])


def build_compare(site):
    base = SHARED + 'compare/'
    groups = []
    for cx in site.compares:
        if cx['head'][2] not in groups:
            groups.append(cx['head'][2])
    rows = ([('Compare any services', base, None)] + [(f'{g} ({sum(1 for x in site.compares if x["head"][2] == g)})', f'{base}{group_slug(g)}/',
              [(x['head'][1], f'{base}{group_slug(g)}/#{x["head"][0]}') for x in site.compares if x['head'][2] == g]) for g in groups]
            + [('Exam keyword decoder', f'{base}exam-keywords/', None), ('Decision tools', f'{SHARED}tools/', None)])
    side = lambda u: site.side(None, TAB['Compare Services'], rows, u)
    # picker data: the comparable attributes of every service that has them
    ATTR = [('purpose', 'Purpose'), ('use', 'Use case and when to choose'), ('how', 'Architecture'), ('resilience', 'Availability'),
            ('performance', 'Scalability and performance'), ('security', 'Security'), ('pricing', 'Pricing model'), ('limits', 'Limitations'),
            ('avoid', 'When not to choose'), ('tip', 'Exam decision criteria')]
    data = {}
    for s in site.services:
        x = s['x']
        if sum(1 for a, _ in ATTR if a in x) >= 6:
            data[s['id']] = {'n': s['name'], 'c': s['cat'], 'u': site.svc_url(s['id']),
                             'a': {a: [inline(l.removeprefix('- ')) for l in awslib.lines_of(x[a][0][1])] for a, _ in ATTR if a in x}}
    pick = (f'<section class="aw-picker rm-box" id="picker"><h2>Compare any two or three services</h2><p>Pick services to see them side by side. '
            f'{len(data)} services have full comparison data.</p><div class="aw-pickrow">'
            + ''.join(f'<label>Service {n}<select data-pick="{n}"><option value="">{"Choose" if n < 3 else "Optional"}</option>'
                      + ''.join(f'<optgroup label="{e(cat)}">' + ''.join(f'<option value="{sid}">{esc(d["n"])}</option>' for sid, d in sorted(data.items(), key=lambda z: z[1]['n']) if d['c'] == cat) + '</optgroup>' for cat in CATS if any(d['c'] == cat for d in data.values()))
                      + '</select></label>' for n in (1, 2, 3))
            + f'</div><div class="aw-pickout" aria-live="polite"></div>'
            f'<script type="application/json" class="aw-pickdata">{json.dumps({"attrs": ATTR, "svc": data}, ensure_ascii=False).replace("</", "<" + chr(92) + "/")}</script></section>')
    lst = ''.join(f'<section><h2>{esc(g)}</h2><ul class="aw-cmplist">' + ''.join(f'<li><a href="{base}{group_slug(g)}/#{x["head"][0]}">{esc(x["head"][1])}</a></li>' for x in site.compares if x['head'][2] == g) + '</ul></section>' for g in groups)
    body = (f'<h1 class="display">Compare AWS services</h1><p class="lead">{len(site.compares)} side-by-side comparisons of the services the exams ask you to choose between, '
            f'each with a decision table of scenarios. Use the picker for any other pair, the <a href="{base}exam-keywords/">exam keyword decoder</a> to read requirements, '
            f'and the <a href="{SHARED}tools/">decision tools</a> to try choices.</p>{pick}{lst}' + site.reviewed())
    desc = f'{len(site.compares)} AWS service comparisons for Solutions Architect exams, with decision tables, exam traps and an interactive side-by-side picker.'
    site.frame(None, base, f'Compare AWS services: decision tables for architects · {site.ns["SITE"]}', desc, TAB['Compare Services'], body,
               [('AWS Solutions Architect', SHARED), ('Compare services', base)], side=side(base), toc=[('Compare any services', 'picker')] + [(g, '') for g in []],
               ld_obj=site.resource('Compare AWS services', desc, base))
    site.add(base, 'tools/awscert/compare.txt', 'Compare AWS services', desc, ['AWS', 'comparison'])
    for g in groups:
        u = f'{base}{group_slug(g)}/'
        secs = ''
        for x in [x for x in site.compares if x['head'][2] == g]:
            cid, title, _, svcs = x['head']
            xx = x['x']
            one = lambda t: xx[t][0][1] if t in xx else ''
            secs += (f'<section class="py-topic aw-cmp" id="{cid}" data-key="t:cmp/{cid}" data-url="{u}#{cid}" data-title="{e(title)}"><div class="py-thead"><h2>{esc(title)}</h2></div>'
                     f'<div class="aw-svcrow">{site.svc_chips(awslib.split_list(svcs))}</div>' + table_of(one('table'), 'aw-cmptbl')
                     + (points(one('choose'), 'aw-choose', 'How to choose') if one('choose') else '')
                     + (f'<h3>Scenario decision table</h3>{table_of(one("decide"))}' if one('decide') else '')
                     + (f'<details class="py-more aw-more"><summary>Exam traps</summary>{points(one("traps"))}</details>' if one('traps') else '')
                     + f'<div class="py-acts">{pr.ACT_BTNS}</div></section>')
        items = [x for x in site.compares if x['head'][2] == g]
        body = (f'<span class="kicker">Compare services</span><h1 class="display">{esc(g)}: service comparisons</h1>'
                f'<p class="lead">{len(items)} comparisons. Each ends with scenarios that decide between the options.</p>{secs}' + site.reviewed())
        desc = f'{g} AWS service comparisons: ' + ', '.join(x['head'][1] for x in items)
        site.frame(None, u, f'{g} comparisons: AWS Solutions Architect · {site.ns["SITE"]}', desc[:300], TAB['Compare Services'], body,
                   [('AWS Solutions Architect', SHARED), ('Compare services', base), (g, u)], side=side(u), toc=[(x['head'][1], x['head'][0]) for x in items],
                   ld_obj=site.resource(f'{g} comparisons', desc[:300], u, 'TechArticle', headline=f'{g} AWS service comparisons'))
        site.add(u, 'tools/awscert/compare.txt', f'{g} AWS service comparisons', desc, ['AWS', 'comparison', g])
    # exam keyword decoder
    u = f'{base}exam-keywords/'
    secs, match = '', {}
    for x in site.decoder:
        did, req = x['head']
        xx = x['x']
        one = lambda t: xx[t][0][1] if t in xx else ''
        match[did] = {'n': req, 'm': [m.strip().lower() for m in one('match').split(',') if m.strip()] or [req.lower()]}
        ex = awslib.parse_check(one('example')) if one('example') else []
        secs += (f'<section class="py-topic aw-dec" id="{did}" data-key="t:dec/{did}" data-url="{u}#{did}" data-title="{e(req)}"><div class="py-thead"><h2>“{esc(req)}”</h2></div>'
                 f'<p class="py-what"><strong>Meaning:</strong> {inline(one("meaning"))}</p>'
                 f'<p><strong>Services that can fit:</strong> {inline(one("services"))}</p>' + points(one('conditions'), '', 'What decides the choice')
                 + points(one('misleading'), 'py-bad', 'Misleading options')
                 + (check_html(ex, f'dec-{did}') if ex else '') + f'<details class="py-more aw-more"><summary>Architecture reasoning</summary>{pr.paras(one("reasoning"))}</details>'
                 + f'<div class="py-acts">{pr.ACT_BTNS}</div></section>')
    tool = ('<section class="aw-decoder rm-box" id="decode"><h2>Decode a question</h2><p>Paste a practice question. The decoder marks the requirement phrases '
            'it recognises and links to what each one means. It does not answer the question: weigh every requirement together.</p>'
            '<label for="aw-dectext" class="py-vh">Question text</label><textarea id="aw-dectext" rows="5" placeholder="A company needs ... with the least operational overhead ..."></textarea>'
            '<button type="button" class="btn btn-rust" data-decode>Decode</button><div class="aw-decout" aria-live="polite"></div>'
            f'<script type="application/json" class="aw-decdata">{json.dumps(match, ensure_ascii=False)}</script></section>')
    body = (f'<span class="kicker">Exam decision making</span><h1 class="display">Exam keyword decoder</h1><p class="lead">{len(site.decoder)} requirement phrases that decide '
            'AWS exam answers. For each: what it really means, which services can fit, the conditions that change the choice, and the options that look right but are not. '
            'The point is to weigh requirements, not to map one word to one service.</p>' + tool + secs + site.reviewed())
    desc = f'Decode AWS exam requirements such as least operational overhead, most cost-effective and minimal downtime: {len(site.decoder)} phrases with services, conditions and traps.'
    site.frame(None, u, f'AWS exam keyword decoder: reading requirements · {site.ns["SITE"]}', desc, TAB['Compare Services'], body,
               [('AWS Solutions Architect', SHARED), ('Compare services', base), ('Exam keywords', u)], side=side(u),
               toc=[('Decode a question', 'decode')] + [(x['head'][1], x['head'][0]) for x in site.decoder], ld_obj=site.resource('AWS exam keyword decoder', desc, u))
    site.add(u, 'tools/awscert/decoder.txt', 'AWS exam keyword decoder', desc, ['AWS', 'exam keywords'])


def build_patterns(site):
    base = SHARED + 'patterns/'
    rows = [('All patterns', base, None)] + [(p['head'][1], f'{base}{p["head"][0]}/', None) for p in site.patterns]
    cards = ''.join(f'<a class="pr-card aw-pat" href="{base}{p["head"][0]}/" data-svc="{e(" ".join(awslib.split_list(p["head"][3])))}" data-lv="{e(" ".join(awslib.split_list(p["head"][2])))}">'
                    f'<span class="lvl lvl-{2 if "P" not in p["head"][2] else 3}">{" · ".join(LEVEL_NAME[l] for l in awslib.split_list(p["head"][2]))}</span>'
                    f'<strong>{n}. {esc(p["head"][1])}</strong><span>{inline(awslib.lines_of(p["x"]["req"][0][1])[0] if p["x"].get("req") else "")}</span>'
                    f'<small>{", ".join(site.svc[s]["name"] for s in awslib.split_list(p["head"][3])[:5])}</small></a>' for n, p in enumerate(site.patterns, 1))
    body = (f'<h1 class="display">AWS architecture patterns</h1><p class="lead">{len(site.patterns)} practical architectures: the business requirement, a diagram, the request or data flow, '
            'why each service was chosen, an alternative, security, scale, availability, cost, failure scenarios and an exam-style question.</p>'
            '<p class="aw-filtered" data-patfilter hidden></p>' + f'<div class="pr-cards aw-pats">{cards}</div>' + site.reviewed())
    desc = f'{len(site.patterns)} AWS architecture patterns with diagrams, data flow, service choices, alternatives, failure scenarios and exam questions.'
    site.frame(None, base, f'AWS architecture patterns for Solutions Architects · {site.ns["SITE"]}', desc, TAB['Architecture Patterns'], body,
               [('AWS Solutions Architect', SHARED), ('Architecture patterns', base)], side=site.side(None, TAB['Architecture Patterns'], rows, base),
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
        site.frame(None, u, f'{title}: AWS architecture pattern · {site.ns["SITE"]}', desc, TAB['Architecture Patterns'], body,
                   [('AWS Solutions Architect', SHARED), ('Architecture patterns', base), (title, u)], side=site.side(None, TAB['Architecture Patterns'], rows, u), toc=toc,
                   ld_obj=site.resource(title, desc, u, 'TechArticle', headline=title))
        site.add(u, 'tools/awscert/patterns.txt', f'Architecture pattern: {title}', desc, ['AWS', 'architecture'])


def build_labs(site, c):
    k = c['key']
    labs = [x for x in site.labs if x['head'][2] == k]
    base = course_url(c, 'labs/')
    rows = [('All labs', base, None)] + [(x['head'][1], f'{base}{x["head"][0]}/', None) for x in labs]
    def badge(cls):
        return f'<span class="aw-cost aw-cost-{cls}">{COST[cls][0]}</span>'
    cards = ''.join(f'<a class="pr-card" href="{base}{x["head"][0]}/"><span class="lvl lvl-2">{x["head"][3]} min</span><strong>{n}. {esc(x["head"][1])}</strong>'
                    f'<span>{inline(x["x"]["objective"][0][1][:170])}</span><small>{badge(x["head"][4])} <span class="py-prog" data-keys="l:{x["head"][0]}" data-total="1"></span></small></a>'
                    for n, x in enumerate(labs, 1))
    counts = {cls: sum(1 for x in labs if x['head'][4] == cls) for cls in COST}
    safety = ('<div class="aw-safety rm-box" role="note"><h2>Before you start</h2><ul>'
              '<li><strong>Use your own sandbox account</strong>, ideally a separate account in an organization with a budget alert. This site never asks for credentials and never creates anything for you.</li>'
              '<li><strong>Costs are estimates.</strong> Each lab states what it creates and its assumptions. Check the <a href="https://aws.amazon.com/pricing/" rel="noopener" target="_blank">official pricing pages</a> and the '
              '<a href="https://calculator.aws/" rel="noopener" target="_blank">AWS Pricing Calculator</a> for your Region before you begin.</li>'
              '<li><strong>Clean up the same day.</strong> Every lab ends with cleanup steps; NAT gateways, load balancers, databases and endpoints bill by the hour.</li>'
              '<li><strong>Prefer a simulation?</strong> Labs marked “No AWS account needed” are design exercises; chargeable labs give a simulation alternative.</li></ul></div>')
    body = (f'<h1 class="display">Hands-on labs: {c["code"]}</h1><p class="lead">{len(labs)} labs: '
            + ', '.join(f'{n} {COST[cls][0].lower()}' for cls, n in counts.items() if n)
            + '. Each has an objective, a diagram, prerequisites, time, cost assumptions, permissions, steps with AWS CLI examples, '
            'expected results, validation, troubleshooting, cleanup and a knowledge check.</p>' + safety + f'<div class="pr-cards">{cards}</div>' + site.reviewed())
    desc = f'{len(labs)} hands-on AWS labs for {c["code"]} with steps, CLI examples, cost notes, validation and cleanup.'
    site.frame(c, base, f'Hands-on labs: {c["name"]} · {site.ns["SITE"]}', desc, TAB['Hands-on Labs'], body, [(c['name'], course_url(c)), ('Hands-on labs', base)],
               side=site.side(c, TAB['Hands-on Labs'], rows, base), ld_obj=site.resource(f'{c["name"]} labs', desc, base, 'ItemList', numberOfItems=len(labs)))
    site.add(base, 'tools/awscert/labs', f'{c["name"]}: hands-on labs', desc, ['AWS', c['code'], 'labs'])
    for i, x in enumerate(labs):
        slug, title, _, mins, cls, tasks = x['head']
        u = f'{base}{slug}/'
        xx = x['x']
        one = lambda t: xx[t][0][1] if t in xx else ''
        steps = '<ol class="aw-steps">' + ''.join(f'<li>{inline(l.removeprefix("- "))}</li>' for l in awslib.lines_of(one('steps'))) + '</ol>'
        cli = ''.join(code(a or 'bash', b) for a, b in xx.get('cli', []))
        perms = ''.join(code(a or 'json IAM policy', b) for a, b in xx.get('perms', []))
        sec = lambda h, inner, sid: f'<section id="{sid}"><h2>{h}</h2>{inner}</section>'
        body = (f'<span class="kicker">Lab {i + 1} of {len(labs)} · {c["code"]}</span><h1 class="display">{esc(title)}</h1>'
                f'<p class="aw-labmeta"><span class="lvl lvl-2">{mins} minutes</span> {badge(cls)} ' + ''.join(f'<span class="aw-task">{esc(t)}</span>' for t in awslib.split_list(tasks)) + '</p>'
                f'<div class="py-topic aw-lab" id="lab" data-key="l:{slug}" data-url="{u}" data-title="{e(title)}">'
                + sec('Objective', f'<p>{inline(one("objective"))}</p>', 'objective') + sec('Architecture', flow(one('flow')), 'architecture')
                + sec('Prerequisites', points(one('prereq')), 'prereq')
                + sec('Estimated cost and assumptions', f'<p class="aw-costnote"><strong>{COST[cls][0]}.</strong> {COST[cls][1]}</p>' + points(one('cost')), 'cost')
                + (sec('Required permissions', perms, 'permissions') if perms else '') + sec('Steps', steps + cli, 'steps')
                + sec('Expected results', points(one('expect')), 'expected') + sec('Validate', points(one('validate')), 'validate')
                + sec('Troubleshooting', table_of(one('trouble')), 'troubleshooting') + sec('Clean up', points(one('cleanup'), 'aw-cleanup'), 'cleanup')
                + sec('Knowledge check', check_html(awslib.parse_check(one('check')), f'lab-{slug}'), 'check')
                + f'<div class="py-acts"><button type="button" class="py-act" data-act="done" aria-pressed="false" hidden>Mark lab as completed</button></div></div>' + site.reviewed()
                + '<nav class="py-pn" aria-label="Labs">' + (f'<a href="{base}{labs[i - 1]["head"][0]}/"><small>Previous</small>{esc(labs[i - 1]["head"][1])}</a>' if i else '<span></span>')
                + (f'<a class="is-next" href="{base}{labs[i + 1]["head"][0]}/"><small>Next</small>{esc(labs[i + 1]["head"][1])}</a>' if i + 1 < len(labs) else '') + '</nav>')
        toc = [('Objective', 'objective'), ('Architecture', 'architecture'), ('Prerequisites', 'prereq'), ('Cost', 'cost')] + ([('Permissions', 'permissions')] if perms else []) + \
              [('Steps', 'steps'), ('Expected results', 'expected'), ('Validate', 'validate'), ('Troubleshooting', 'troubleshooting'), ('Clean up', 'cleanup'), ('Knowledge check', 'check')]
        desc = re.sub(r'[`*]', '', f'{title}: hands-on AWS lab for {c["code"]}. {plain(one("objective"))}')[:300]
        site.frame(c, u, f'{title} · {c["code"]} lab · {site.ns["SITE"]}', desc, TAB['Hands-on Labs'], body,
                   [(c['name'], course_url(c)), ('Hands-on labs', base), (title, u)], side=site.side(c, TAB['Hands-on Labs'], rows, u), toc=toc,
                   ld_obj=site.resource(title, desc, u, 'HowTo', step=[{'@type': 'HowToStep', 'text': plain(l)} for l in awslib.lines_of(one('steps'))[:20]], totalTime=f'PT{mins}M'))
        site.add(u, 'tools/awscert/labs', f'{c["code"]} lab: {title}', desc, ['AWS', c['code'], 'lab'])


def build_cheats(site):
    base = SHARED + 'cheat-sheets/'
    rows = [('All cheat sheets', base, None)] + [(x['title'], f'{base}{x["id"]}/', None) for x in site.cheats] + [('Architect tools', f'{SHARED}tools/', None)]
    def render(x):
        out = []
        for tag, arg, b in x['parts']:
            if tag == 'group':
                li = ''
                for l in awslib.lines_of(b):
                    if ' || ' in l:
                        a_, b_ = l.split(' || ', 1)
                        li += f'<li><strong>{inline(a_)}</strong><span>{inline(b_)}</span></li>'
                    else:
                        li += f'<li>{inline(l.removeprefix("- "))}</li>'
                out.append(f'<h3>{inline(arg)}</h3><ul class="aw-cgroup">{li}</ul>')
            elif tag == 'table':
                out.append((f'<h3>{inline(arg)}</h3>' if arg else '') + table_of(b))
            elif tag == 'list':
                out.append((f'<h3>{inline(arg)}</h3>' if arg else '') + '<ol class="aw-clist">' + ''.join(f'<li>{inline(l.removeprefix("- "))}</li>' for l in awslib.lines_of(b)) + '</ol>')
            elif tag == 'text':
                out.append((f'<h3>{inline(arg)}</h3>' if arg else '') + pr.paras(b))
            elif tag == 'code':
                out.append(code(arg, b))
        return ''.join(out)
    cards = ''.join(f'<a class="pr-card" href="{base}{x["id"]}/" data-ex="{" ".join(x["exams"])}" data-w="{e(x["title"].lower())}"><span class="lvl lvl-{3 if x["exams"] == ["sap"] else 2}">'
                    f'{" + ".join(BY_KEY[k]["code"] for k in x["exams"])}</span><strong>{esc(x["title"])}</strong></a>' for x in site.cheats)
    body = (f'<h1 class="display">AWS Solutions Architect cheat sheets</h1><p class="lead">{len(site.cheats)} short, printable sheets: service selection, limits, '
            'networking, security, databases, DR, migration, governance, cost and last-day revision. Use Print to save one as a PDF.</p>'
            f'<div class="aw-filter rm-box"><label for="aw-cq"><strong>Find a sheet</strong></label> <input type="search" id="aw-cq" placeholder="e.g. Route 53, KMS, RTO" autocomplete="off"></div>'
            f'<div class="pr-cards aw-sheets">{cards}</div><p><a class="btn btn-line" href="{SHARED}tools/">Interactive architect tools</a></p>' + site.reviewed())
    desc = f'{len(site.cheats)} printable AWS Solutions Architect cheat sheets for SAA-C03 and SAP-C03, including AWS in 30 minutes and last-day revision.'
    site.frame(None, base, f'AWS Solutions Architect cheat sheets · {site.ns["SITE"]}', desc, TAB['Cheat Sheets'], body,
               [('AWS Solutions Architect', SHARED), ('Cheat sheets', base)], side=site.side(None, TAB['Cheat Sheets'], rows, base),
               ld_obj=site.resource('AWS cheat sheets', desc, base, 'ItemList', numberOfItems=len(site.cheats)))
    site.add(base, 'tools/awscert/cheats.txt', 'AWS Solutions Architect cheat sheets', desc, ['AWS', 'cheat sheet'])
    for x in site.cheats:
        u = f'{base}{x["id"]}/'
        ref = site.ref_url(x['ref'], x['exams'][0]) if x['ref'] else None
        if x['ref']:
            assert ref, (x['id'], x['ref'])
        body = (f'<span class="kicker">Cheat sheet · {" and ".join(BY_KEY[k]["code"] for k in x["exams"])}</span><h1 class="display">{esc(x["title"])}</h1>'
                f'<p class="aw-print"><button type="button" class="btn btn-line" data-print>Print or save as PDF</button>'
                + (f' <a href="{ref}">Full lesson</a>' if ref else '') + '</p>'
                f'<div class="py-topic aw-sheet" id="sheet" data-key="t:cheat/{x["id"]}" data-url="{u}" data-title="{e(x["title"])}">{render(x)}<div class="py-acts">{pr.ACT_BTNS}</div></div>' + site.reviewed())
        desc = f'{x["title"]}: printable AWS Solutions Architect cheat sheet for ' + ' and '.join(BY_KEY[k]['code'] for k in x['exams']) + '.'
        site.frame(None, u, f'{x["title"]}: AWS cheat sheet · {site.ns["SITE"]}', desc, TAB['Cheat Sheets'], body,
                   [('AWS Solutions Architect', SHARED), ('Cheat sheets', base), (x['title'], u)], side=site.side(None, TAB['Cheat Sheets'], rows, u),
                   ld_obj=site.resource(x['title'], desc, u, 'TechArticle', headline=x['title']), cls='aw-printable')
        site.add(u, 'tools/awscert/cheats.txt', f'AWS cheat sheet: {x["title"]}', desc, ['AWS', 'cheat sheet'])


TOOLS = [('cidr', 'CIDR and subnet calculator'), ('dr', 'Disaster recovery selector'), ('service', 'AWS service selector'), ('storage', 'S3 storage class selector'),
         ('database', 'Database selector'), ('cost', 'Cost comparison calculator'), ('challenge', 'Architecture decision challenge')]


def challenges(site):
    """Decision challenge questions: each architecture pattern's question and each keyword decoder example."""
    out = []
    for p in site.patterns:
        for q, o, a, x in awslib.parse_check(p['x']['question'][0][1]):
            out.append({'q': inline(q), 'o': [inline(y) for y in o], 'a': a, 'x': inline(x), 'from': 'Pattern: ' + p['head'][1], 'u': f'{SHARED}patterns/{p["head"][0]}/'})
    for d in site.decoder:
        if d['x'].get('example'):
            for q, o, a, x in awslib.parse_check(d['x']['example'][0][1]):
                out.append({'q': inline(q), 'o': [inline(y) for y in o], 'a': a, 'x': inline(x), 'from': f'Exam keyword: “{d["head"][1]}”', 'u': f'{SHARED}compare/exam-keywords/#{d["head"][0]}'})
    return json.dumps(out, ensure_ascii=False).replace('</', '<' + chr(92) + '/')


def build_tools(site):
    u = SHARED + 'tools/'
    rows = [('Compare any services', SHARED + 'compare/', None), ('Exam keyword decoder', SHARED + 'compare/exam-keywords/', None), ('Architect tools', u, [(n, f'{u}#{i}') for i, n in TOOLS])]
    secs = ''.join(f'<section class="aw-tool rm-box" id="{i}" data-tool="{i}"><h2>{n}</h2><div class="aw-toolbody"><noscript>This tool needs JavaScript.</noscript></div></section>' for i, n in TOOLS)
    body = ('<h1 class="display">AWS architect tools</h1><p class="lead">Seven interactive tools that run in your browser: nothing is sent anywhere. '
            'Selectors explain their reasoning and the trade-offs; they are study aids, not a substitute for reading each service\'s documentation. '
            'The cost calculator uses only prices you enter from the official pricing pages: no prices are built in.</p>'
            + secs + f'<script type="application/json" class="aw-chdata">{challenges(site)}</script>' + '<p class="py-doc">Official pricing: <a href="https://aws.amazon.com/pricing/" rel="noopener" target="_blank">AWS pricing</a> · '
            '<a href="https://calculator.aws/" rel="noopener" target="_blank">AWS Pricing Calculator</a> · '
            '<a href="https://docs.aws.amazon.com/vpc/latest/userguide/subnet-sizing.html" rel="noopener" target="_blank">VPC subnet sizing</a></p>' + site.reviewed())
    desc = 'Free AWS architect tools: CIDR subnet calculator, disaster recovery selector, service, storage class and database selectors, cost comparison and a decision challenge.'
    site.frame(None, u, f'AWS architect tools: CIDR, DR, storage and cost · {site.ns["SITE"]}', desc, TAB['Compare Services'], body,
               [('AWS Solutions Architect', SHARED), ('Architect tools', u)], side=site.side(None, TAB['Compare Services'], rows, u), toc=[(n, i) for i, n in TOOLS],
               ld_obj=site.resource('AWS architect tools', desc, u, 'WebApplication', applicationCategory='EducationalApplication', operatingSystem='Any'))
    site.add(u, 'assets/aws.js', 'AWS architect tools', desc, ['AWS', 'CIDR', 'calculator', 'tools'])


def q_public(site, q, exam):
    d = domain_of(site.syl, exam, q['task'])
    ref = q.get('ref')
    out = {'id': q['id'], 't': q['task'], 'd': d['id'], 'dn': d['name'], 's': q['svcs'], 'df': q['diff'], 'ty': q['type'], 'tg': q['tags'],
           'q': inline(q['q']), 'o': [inline(x) for x in q['o']], 'a': q['answer'], 'w': [inline(x) for x in q['wrong']], 'y': inline(q['why'])}
    if q.get('problem'):
        out['pb'] = inline(q['problem'])
    if q.get('req'):
        out['rq'] = [inline(x.removeprefix('- ')) for x in q['req']]
    if q.get('constraints'):
        out['cn'] = [inline(x.removeprefix('- ')) for x in q['constraints']]
    if q.get('arch'):
        out['ar'] = inline(q['arch'])
    if q.get('kw'):
        out['kw'] = [k.strip() for k in q['kw'].split(',') if k.strip()]
    if ref:
        out['rf'] = [site.ref_url(ref, exam), site.ref_title(ref, exam)]
    out['sv'] = [[site.svc[s]['name'], site.svc_url(s)] for s in q['svcs']]
    out['dc'] = [[u if u.startswith('http') else DOCS + u, l] for u, l in q['docs']]
    return out


def explain_html(site, q, exam):
    """One HTML explanation for the quiz centre: why, why not each other option, links."""
    p = q_public(site, q, exam)
    wrong = [i for i in range(len(p['o'])) if i not in p['a']]
    # options may be shuffled on screen, so name each wrong option by its text, not its letter
    x = p['y'] + '<ul class="qx-wrong">' + ''.join(f'<li><strong>Not “{p["o"][i]}”:</strong> {w}</li>' for i, w in zip(wrong, p['w'])) + '</ul>'
    if p.get('ar'):
        x += f'<p><strong>Architecture:</strong> {p["ar"]}</p>'
    links = ([f'<a href="{p["rf"][0]}">{esc(p["rf"][1])}</a>'] if p.get('rf') else []) + [f'<a href="{u}">{esc(n)}</a>' for n, u in p['sv']] + \
            [f'<a href="{e(u)}" rel="noopener" target="_blank">{esc(l)}</a>' for u, l in p['dc']]
    if links:
        x += '<p class="qx-links">Study: ' + ' · '.join(links) + '</p>'
    return x


def bank_records(site):
    """New practice questions as quiz-bank records (quizbank.Q fields), so the quiz centre and course quizzes share them."""
    import quizbank
    out = []
    for c in COURSES:
        k = c['key']
        for q in site.practice[k]:
            d = domain_of(site.syl, k, q['task'])
            lvl = {'saa': {'Easy': 'Beginner', 'Medium': 'Intermediate', 'Hard': 'Advanced'}, 'sap': {'Easy': 'Intermediate', 'Medium': 'Advanced', 'Hard': 'Advanced'}}[k][q['diff']]
            typ = 'multi' if q['type'] == 'multi' else ('scenario' if q.get('problem') else 'design' if 'design' in q['tags'] else 'single')
            stem = (f'<p>{inline(q["problem"])}</p>' if q.get('problem') else '') + inline(q['q'])
            r = quizbank.Q(q['id'], d['name'], lvl, typ, stem, [plain(o) for o in q['o']], q['answer'] if q['type'] == 'multi' else q['answer'][0],
                           explain_html(site, q, k), sub=', '.join(site.svc[s]['name'] for s in q['svcs'][:3]), certs=[c['cert_name']], domain=d['name'])
            r['svc'], r['task'] = q['svcs'], q['task']
            r['updated'] = '2026-12-16'
            out.append(r)
    return out


def export(site):
    """Question data for the browser, fetched when a page needs it."""
    files = {}
    for c in COURSES:
        k = c['key']
        data = json.dumps([q_public(site, q, k) for q in site.practice[k]], ensure_ascii=False, separators=(',', ':'))
        site.ns['write'](f'assets/awscert/{k}-practice.json', data)
        files[f'{k}-practice'] = f'assets/awscert/{k}-practice.json?v={hashlib.md5(data.encode()).hexdigest()[:10]}'
        for n, qs in sorted(site.mocks[k].items()):
            data = json.dumps([q_public(site, q, k) for q in qs], ensure_ascii=False, separators=(',', ':'))
            site.ns['write'](f'assets/awscert/{k}-mock-{n}.json', data)
            files[f'{k}-mock-{n}'] = f'assets/awscert/{k}-mock-{n}.json?v={hashlib.md5(data.encode()).hexdigest()[:10]}'
    return files


def check_mocks(site):
    errs = []
    for c in COURSES:
        k = c['key']
        for n, qs in site.mocks[k].items():
            if len(qs) != c['nq']:
                errs.append(f'{k} mock {n}: {len(qs)} questions, want {c["nq"]}')
            for d in site.syl[k]['domains']:
                have = sum(1 for q in qs if q['task'].split('.')[0] == d['id'])
                want = d['weight'] * c['nq'] / 100
                if abs(have - want) > 1:
                    errs.append(f'{k} mock {n}: domain {d["id"]} has {have}, want about {want:.1f}')
            if sum(1 for q in qs if q['type'] == 'multi') < 5:
                errs.append(f'{k} mock {n}: needs at least 5 multiple-response questions')
    return errs


def build_scenarios(site, c, files):
    k = c['key']
    u = course_url(c, 'scenarios/')
    qs = site.practice[k]
    scen = [q for q in qs if q.get('problem')]
    tags = sorted({t for q in qs for t in q['tags']})
    svcs = sorted({s for q in qs for s in q['svcs']}, key=lambda s: site.svc[s]['name'].lower())
    doms = site.syl[k]['domains']
    sel = lambda name, label, opts: (f'<label>{label}<select data-f="{name}"><option value="">All</option>' + ''.join(f'<option value="{e(v)}">{esc(t)}</option>' for v, t in opts) + '</select></label>')
    filt = ('<div class="aw-sfilter rm-box">' + sel('dom', 'Domain', [(d['id'], f'{d["id"]}. {d["name"]}') for d in doms])
            + sel('svc', 'Service', [(s, site.svc[s]['name']) for s in svcs]) + sel('df', 'Difficulty', [(x, x) for x in awslib.DIFF])
            + sel('tg', 'Focus', [(t, t.capitalize()) for t in tags])
            + '<label>Show<select data-f="kind"><option value="scenario">Business scenarios</option><option value="">All practice questions</option><option value="multi">Multiple response</option></select></label>'
            + '<p class="aw-count" data-count></p></div>')
    body = (f'<h1 class="display">Scenario practice: {c["code"]}</h1><p class="lead">{len(scen)} original business scenarios'
            f' and {len(qs) - len(scen)} shorter practice questions. Each scenario sets out the business problem, the requirements and the constraints. '
            'Choose your answer and submit: then you see why it is right, why each other option is wrong, the architecture, the exam keywords and links to the lesson, '
            'the service guide and the official documentation.</p>'
            + ('<p class="aw-note">Professional scenarios have competing requirements and several workable designs: the best answer meets every requirement with the least effort or cost.</p>' if k == 'sap' else '')
            + filt + f'<div class="aw-scen" data-src="{files[f"{k}-practice"]}" data-exam="{k}"><p class="aw-loading">Loading scenarios…</p></div>'
            + '<p class="qz-disclaimer" role="note"><strong>Unofficial.</strong> Original practice questions written by MiTechShots, not real exam questions.</p>')
    desc = f'{len(scen)} original {c["code"]} scenario questions with business requirements, constraints, answers hidden until you submit and full explanations.'
    site.frame(c, u, f'Scenario practice: {c["name"]} ({c["code"]}) · {site.ns["SITE"]}', desc, TAB['Scenario Practice'], body,
               [(c['name'], course_url(c)), ('Scenario practice', u)], ld_obj=site.resource(f'{c["code"]} scenario practice', desc, u, 'Quiz', educationalLevel=c['short']))
    site.add(u, 'tools/awscert/questions', f'{c["code"]} scenario practice', desc, ['AWS', c['code'], 'practice'])


def build_mocks(site, c, files):
    k = c['key']
    u = course_url(c, 'mock-exams/')
    w = ', '.join(f'domain {d["id"]} {d["weight"]}%' for d in site.syl[k]['domains'])
    mocks = sorted(site.mocks[k])
    cards = ''.join(f'<article class="aw-mockcard rm-box" data-mock="{k}-{n}" data-src="{files[f"{k}-mock-{n}"]}" data-min="{c["minutes"]}"><h3>Full mock exam {n}</h3>'
                    f'<p>{len(site.mocks[k][n])} questions · {c["minutes"]} minutes · {sum(1 for q in site.mocks[k][n] if q["type"] == "multi")} multiple-response</p>'
                    f'<p class="aw-mockbest" data-best>Not taken yet</p><button type="button" class="btn btn-rust" data-start>Start mock {n}</button></article>' for n in mocks)
    body = (f'<h1 class="display">Mock exams: {c["code"]}</h1><p class="lead">Full-length mock exams with the real exam\'s length and timing: '
            f'{c["nq"]} questions in {c["minutes"]} minutes, weighted like the exam ({w}). No question appears in two mocks or in the practice questions.</p>'
            '<div class="aw-mockrules rm-box"><h2>How the mock works</h2><ul><li>A countdown timer; the exam submits itself when time runs out.</li>'
            '<li>Move freely with the question navigator, flag questions for review and see which are answered.</li>'
            '<li>Multiple-response questions say how many to choose, and you can only select that many.</li>'
            '<li>No explanations during the exam. Afterwards: your score, results by domain, time per question, every explanation and revision links.</li>'
            '<li>Your progress is saved in this browser, so you can close the tab and resume.</li></ul>'
            f'<p><strong>About the score:</strong> the result is your raw percentage correct. AWS reports a scaled score from 100 to 1,000 (pass mark {c["pass_mark"]}) '
            f'and the real exam includes {c["nq"] - c["scored"]} unscored questions, so a percentage here does not convert to an AWS score and is not a prediction of passing.</p></div>'
            f'<div class="aw-mocks">{cards}</div><div class="aw-mockapp" hidden></div>'
            f'<section id="mini"><h2>Mini mocks</h2><p>The original 20-question mini mock and timed domain quizzes are on the <a href="{course_url(c, "quizzes/")}#quiz-modes">Quizzes</a> page '
            f'(they draw from the practice questions, never from these full mocks).</p></section>'
            '<p class="qz-disclaimer" role="note"><strong>Unofficial.</strong> Original questions written by MiTechShots, not real exam questions.</p>')
    desc = f'Free full-length {c["code"]} mock exams: {c["nq"]} original questions, {c["minutes"]} minutes, official domain weighting, review screen and domain results.'
    site.frame(c, u, f'{c["code"]} mock exams: full-length, timed · {site.ns["SITE"]}', desc, TAB['Mock Exams'], body,
               [(c['name'], course_url(c)), ('Mock exams', u)], ld_obj=site.resource(f'{c["code"]} mock exams', desc, u, 'Quiz', educationalLevel=c['short']))
    site.add(u, 'tools/awscert/mocks', f'{c["code"]} full-length mock exams', desc, ['AWS', c['code'], 'mock exam'])


def build_progress(site, c, files):
    k = c['key']
    u = course_url(c, 'progress/')
    syl = site.syl[k]
    spec = {'key': k, 'store': c['store'], 'slug': c['slug'], 'cert': c['cert_name'], 'practice': files[f'{k}-practice'],
            'domains': [{'id': d['id'], 'name': d['name'], 'w': d['weight'],
                         'topics': [f't:{s["slug"]}/{t["id"]}' for s in site.lessons[k] if str(s['domain']) == d['id'] for t in s['topics']]} for d in syl['domains']],
            'labs': [x['head'][0] for x in site.labs if x['head'][2] == k],
            'next': [[f't:{s["slug"]}/{t["id"]}', t['title'], f'{site.lesson_url[k + ":" + s["slug"]]}#{t["id"]}']
                     for d in syl['domains'] for s in site.lessons[k] if str(s['domain']) == d['id'] for t in s['topics']],
            'mocks': sorted(site.mocks[k]), 'nq': c['nq'], 'plan': course_url(c, 'study-plan/'), 'quiz': course_url(c, 'quizzes/')}
    body = (f'<h1 class="display">My progress: {c["code"]}</h1><p class="lead">Everything here is worked out in your browser from what you have done on this site. '
            'Nothing is sent anywhere and no account is needed.</p>'
            f'<div class="aw-dash" data-spec="{e(json.dumps(spec, ensure_ascii=False), quote=True)}"><p class="aw-loading">Working out your progress…</p></div>'
            '<section class="rm-box aw-howready"><h2>How readiness is estimated</h2><ul>'
            '<li><strong>Coverage (40%):</strong> lessons you marked as completed in each domain.</li>'
            '<li><strong>Practice (40%):</strong> your first-try accuracy in Scenario practice plus your latest five course quizzes, in each domain.</li>'
            '<li><strong>Mock exams (20%):</strong> your most recent full mock, by domain (until you take one, this part follows your practice accuracy).</li>'
            '<li>Domains are weighted like the exam. It is an internal learning estimate to guide revision: it does not predict an AWS score or a pass.</li></ul></section>')
    desc = f'Your {c["code"]} progress: course completion, domain progress, quiz accuracy, mock results, weak areas, streak and what to revise next.'
    site.frame(c, u, f'My progress: {c["name"]} · {site.ns["SITE"]}', desc, TAB['My Progress'], body, [(c['name'], course_url(c)), ('My progress', u)],
               robots='<meta name="robots" content="noindex">\n')


def overview_panel(site, c):
    """Course dashboard shown at the top of certifications/<slug>/ (build_certs.py places it)."""
    st = stats(site, c)
    k = c['key']
    firsts = [site.lesson_url[f'{k}:{s["slug"]}'] for d in site.syl[k]['domains'] for s in site.lessons[k] if str(s['domain']) == d['id']]
    first = firsts[0] if firsts else course_url(c, 'learn/')
    facts = [('Exam code', c['code']), ('Questions', f'{c["nq"]} ({c["scored"]} scored, {c["nq"] - c["scored"]} unscored)'), ('Time', f'{c["minutes"]} minutes'),
             ('Passing score', f'{c["pass_mark"]} (scaled 100 to 1,000)'), ('Fee', c['fee']), ('Domains', str(st['domains']))]
    nums = [(st['topics'], 'lessons'), (st['practice'], 'practice questions'), (st['mocks'], f'full mock exams ({st["mockq"]} questions)'),
            (st['labs'], 'hands-on labs'), (st['unique'], 'unique questions'), (f'about {st["hours"]} h', 'estimated learning time')]
    spec = {'key': k, 'store': c['store'], 'total': st['topics'], 'first': first,
            'next': [[f't:{s["slug"]}/{t["id"]}', t['title'], f'{site.lesson_url[k + ":" + s["slug"]]}#{t["id"]}']
                     for d in site.syl[k]['domains'] for s in site.lessons[k] if str(s['domain']) == d['id'] for t in s['topics']]}
    return (f'<section class="aw-course rm-box" data-course-panel="{e(json.dumps(spec, ensure_ascii=False), quote=True)}">'
            f'<div class="aw-cfacts">' + ''.join(f'<div><span>{esc(a)}</span><strong>{esc(b)}</strong></div>' for a, b in facts) + '</div>'
            f'<ul class="aw-cnums">' + ''.join(f'<li><strong>{n}</strong><span>{esc(l)}</span></li>' for n, l in nums) + '</ul>'
            f'<div class="aw-cprog"><p><strong>Your progress:</strong> <span data-cp-done>0</span> of {st["topics"]} lessons completed · '
            f'<span data-cp-next>Recommended next lesson: <a href="{first}">start with domain 1</a></span></p>'
            f'<span class="dash-track" aria-hidden="true"><span style="width: 0%"></span></span></div>'
            f'<p class="aw-cbtns"><a class="btn btn-rust" data-cp-start href="{first}">Start learning</a>'
            f'<a class="btn btn-rust" data-cp-continue href="{first}" hidden>Continue learning</a>'
            f'<a class="btn btn-line" href="{course_url(c, "quizzes/")}?mode=diagnostic#quiz-modes">Take diagnostic test</a>'
            f'<a class="btn btn-line" href="{course_url(c, "scenarios/")}">Practice questions</a>'
            f'<a class="btn btn-line" href="{course_url(c, "mock-exams/")}">Take mock exam</a>'
            f'<a class="btn btn-line" href="{SHARED}cheat-sheets/{"associate-last-day" if k == "saa" else "professional-last-day"}/">Quick revision</a>'
            f'<a class="btn btn-line" href="{course_url(c, "progress/")}">Exam readiness</a></p>'
            f'<p class="aw-cguide"><a href="{site.syl[k]["guide"]}" rel="noopener" target="_blank">Official AWS exam guide</a> · '
            f'<a href="{c["official"]}" rel="noopener" target="_blank">Official exam page</a> · Exam details checked {CHECKED}.</p></section>')


def shared_hub(site):
    u = SHARED
    cards = ''.join(f'<a class="pr-card" href="{course_url(c)}"><span class="lvl lvl-{2 if c["key"] == "saa" else 3}">{c["code"]}</span><strong>{esc(c["name"])}</strong>'
                    f'<span>{stats(site, c)["topics"]} lessons · {stats(site, c)["unique"]} questions · {stats(site, c)["mocks"]} full mocks</span></a>' for c in COURSES)
    links = [('AWS services directory', 'services/'), ('Compare services', 'compare/'), ('Exam keyword decoder', 'compare/exam-keywords/'),
             ('Architecture patterns', 'patterns/'), ('Cheat sheets', 'cheat-sheets/'), ('Architect tools', 'tools/')]
    body = ('<h1 class="display">AWS Solutions Architect</h1><p class="lead">Two courses and the material they share. Choose a course, or go straight to the shared reference.</p>'
            f'<div class="pr-cards">{cards}</div><h2>Shared by both courses</h2><ul class="aw-cmplist">' + ''.join(f'<li><a href="{u}{p}">{n}</a></li>' for n, p in links) + '</ul>' + site.reviewed())
    desc = 'AWS Solutions Architect Associate (SAA-C03) and Professional (SAP-C03) preparation: courses, services, comparisons, patterns, cheat sheets and tools.'
    site.frame(None, u, f'AWS Solutions Architect: courses and reference · {site.ns["SITE"]}', desc, TAB['Overview'], body,
               [('AWS Solutions Architect', u)], ld_obj=site.resource('AWS Solutions Architect courses', desc, u, 'ItemList', numberOfItems=2))
    site.add(u, 'tools/build_awscert.py', 'AWS Solutions Architect courses', desc, ['AWS', 'Solutions Architect'])


def build(ns):
    """Returns (pages, search rows). prepare() runs first so build_certs can use the course pages and the question bank."""
    site = ns['AWS_SITE']
    errs = check_mocks(site)
    if errs:
        raise SystemExit('AWS mock errors:\n  ' + '\n  '.join(errs))
    files = site.files
    shared_hub(site)
    build_services(site)
    build_compare(site)
    build_tools(site)
    build_patterns(site)
    build_cheats(site)
    for c in COURSES:
        build_learn(site, c)
        build_labs(site, c)
        build_scenarios(site, c, files)
        build_mocks(site, c, files)
        build_progress(site, c, files)
    return site.pages, site.search


def prepare(ns):
    """Read and check all content and write the question data (before the quiz bank and certification pages are built)."""
    site = Site(ns)
    import certs
    site.legacy = {'saa': certs.SAA_SET['questions'], 'sap': certs.SAP_SET['questions']}
    site.gaps = {}
    site.files = export(site)
    site.STATS = {c['key']: stats(site, c) for c in COURSES}
    site.course_slugs = {c['slug'] for c in COURSES}
    site.cert_pages = lambda ex, P, qcfg, page: cert_pages(site, ex, P, qcfg, page)
    write_assets(site)
    return site


# ====================================================================== course home, study plan and quizzes (parts from build_certs.py)
HASH_MOVES = {'plan': 'study-plan/#plan', 'plan-today': 'study-plan/#plan-today', 'goal': 'study-plan/#goal', 'practice': 'quizzes/#quiz',
              'mock': 'quizzes/#quiz', 'wrong': 'quizzes/#quiz', 'bookmarks': 'quizzes/#quiz', 'quiz': 'quizzes/#quiz'}


def planner_spec(site, c):
    """Everything the personal study planner needs: lessons in exam order with an estimated time, by domain."""
    k = c['key']
    doms = []
    for d in site.syl[k]['domains']:
        items = []
        for s in site.lessons[k]:
            if str(s['domain']) != d['id']:
                continue
            for t in s['topics']:
                mins = 8 + 2 * sum(1 for x in ('deep', 'internals', 'example', 'prod', 'scenario') if t['x'].get(x)) + (3 if t['x'].get('check') else 0)
                items.append([f't:{s["slug"]}/{t["id"]}', plain(t['title']), f'{site.lesson_url[k + ":" + s["slug"]]}#{t["id"]}', mins])
        doms.append({'id': d['id'], 'name': d['name'], 'w': d['weight'], 'items': items})
    return {'key': k, 'slug': c['slug'], 'store': c['store'], 'code': c['code'], 'doms': doms,
            'quiz': course_url(c, 'quizzes/'), 'scen': course_url(c, 'scenarios/'), 'mock': course_url(c, 'mock-exams/'),
            'labs': course_url(c, 'labs/'), 'cheat': f'{SHARED}cheat-sheets/{"associate-last-day" if k == "saa" else "professional-last-day"}/',
            'mocks': sorted(site.mocks[k]), 'minutes': c['minutes']}


def cert_pages(site, ex, P, qcfg, page):
    """Build certifications/<slug>/ (Overview), study-plan/ and quizzes/ from build_certs.py's sections. Returns [(path, src)]."""
    c = next(x for x in COURSES if x['slug'] == ex['slug'])
    k = c['key']
    out = []
    spec = re.search(r"data-cert='([^']*)'", P['ready']).group(1)
    holder = f'<div hidden data-cert-page data-cert=\'{spec}\'></div>'
    # links to sections that moved to the new pages
    moved = lambda h: (h.replace(f'{page}#practice', page + 'quizzes/#quiz').replace(f'{page}#plan', page + 'study-plan/#plan')
                       .replace(f'href="{page}#goal"', f'href="{page}study-plan/#goal"'))
    P = {n: moved(v) for n, v in P.items()}
    redirect = ('<script>(function(){var m=' + json.dumps({h: page + v for h, v in HASH_MOVES.items()}) +
                ',h=location.hash.slice(1).split("-").slice(0,1)[0],t=m[location.hash.slice(1)]||(/^resume-/.test(location.hash.slice(1))?m.practice:0);'
                'if(t)location.replace("/"+t);})();</script>')
    disc = P['disc']
    # ---------------------------------------------------------------- overview
    st = stats(site, c)
    side_rows = [('Course dashboard', page, None), ('Readiness', f'{page}#readiness', None), ('At a glance', f'{page}#glance', None),
                 ('Domains and topic checklist', f'{page}#checklist', None), ('Flashcards', f'{page}#flashcards', None),
                 ('Revision notes', f'{page}#revision', None), ('My notes', f'{page}#notes', None), ('Exam-day checklist', f'{page}#exam-day', None)]
    glance = P['glance'].replace('<section class="cx-sec">', '<section class="cx-sec" id="glance">', 1)
    body = (f'<span class="kicker">Unofficial certification course · {c["code"]}</span><h1 class="display">{esc(c["full"])} ({c["code"]})</h1>'
            f'<p class="lead">{esc(ex["intro"])}</p>' + overview_panel(site, c) + P['ready'] + disc + glance + P['check'] + P['flash'] + P['rev']
            + P['notes'] + P['day'] + P['rel'] + site.reviewed())
    toc = [('Course dashboard', 'aw-course'), ('Readiness', 'readiness'), ('At a glance', 'glance'), ('Domains and topic checklist', 'checklist'),
           ('Flashcards', 'flashcards'), ('Revision notes', 'revision'), ('My notes', 'notes'), ('Exam-day checklist', 'exam-day')]
    body = body.replace('<section class="aw-course rm-box"', '<section class="aw-course rm-box" id="aw-course"', 1)
    desc = (f'Free, unofficial {c["full"]} ({c["code"]}) course: {st["topics"]} lessons on every exam domain, {st["practice"]} practice questions, '
            f'{st["mocks"]} full-length mock exams, labs, study plans and a readiness estimate.')
    site.frame(c, page, f'{c["name"]} ({c["code"]}) free course and study plan · {site.ns["SITE"]}', desc, TAB['Overview'], body,
               [(c['name'], page)], side=site.side(c, TAB['Overview'], side_rows, page, title='This page'), toc=toc,
               ld_obj=site.resource(f'{c["full"]} ({c["code"]}) course', desc, page, 'Course', provider=site.ns['ORG'],
                                    educationalLevel=c['short'], teaches=[d['name'] for d in site.syl[k]['domains']]),
               extra_js=redirect, cls='aw-home')
    out.append((page, 'tools/certs.py'))
    # ---------------------------------------------------------------- study plan
    u = page + 'study-plan/'
    pspec = planner_spec(site, c)
    planner = (f'<section class="aw-planner rm-box" id="planner" data-planner="{e(json.dumps(pspec, ensure_ascii=False), quote=True)}">'
               '<h2>My study plan</h2><p class="aw-loading">Loading the planner…</p>'
               '<noscript><p>The personal planner needs JavaScript. The fixed 15, 30 and 60-day plans below work without it.</p></noscript></section>')
    body = (f'<h1 class="display">Study plan: {c["code"]}</h1><p class="lead">Two ways to plan. <strong>My study plan</strong> builds a day-by-day schedule '
            'from your exam date, the minutes you have each day and your diagnostic and quiz results, with weekly revision, spaced repetition and a recovery plan '
            'if you fall behind. The <strong>fixed plans</strong> further down are the original 15, 30 and 60-day plans: your ticks there are kept.</p>'
            + holder + planner + P['goal'] + P['plan'] + disc + site.reviewed())
    rows = [('My study plan', f'{u}#planner', None), ('Daily goal', f'{u}#goal', None), ('Fixed 15, 30 and 60-day plans', f'{u}#plan', None)]
    desc = f'Free {c["code"]} study planner: 15, 30, 60 and 90-day plans, minutes per day, exam-date countdown, weekly revision and spaced repetition.'
    site.frame(c, u, f'{c["code"]} study plan: 15 to 90 days · {site.ns["SITE"]}', desc, TAB['Study Plan'], body,
               [(c['name'], page), ('Study plan', u)], side=site.side(c, TAB['Study Plan'], rows, u, title='Study plan'),
               toc=[('My study plan', 'planner'), ('Daily goal', 'goal'), ('Fixed plans', 'plan')],
               ld_obj=site.resource(f'{c["code"]} study plan', desc, u, 'LearningResource', learningResourceType='Study plan'))
    site.add(u, 'tools/build_awscert.py', f'{c["code"]} study plan', desc, ['AWS', c['code'], 'study plan'])
    # ---------------------------------------------------------------- quizzes
    u = page + 'quizzes/'
    import build_quizzes
    cfg = dict(qcfg, modes=True, svcNames={s['id']: s['name'] for s in site.services},
               domains=[[d['id'], d['name'], d['weight']] for d in site.syl[k]['domains']], name=c['code'])
    bank = [q for q in site.ns['QBANK'] if c['cert_name'] in q['certs']]
    topics = [(d['name'], sum(1 for q in bank if q['domain'] == d['name'])) for d in site.syl[k]['domains']]
    app = build_quizzes.app_html(cfg, len(bank), topics, site.ns['icon'])
    fixed = re.search(r'<p class="cx-fixed">.*?</p>', P['practice'], re.S)
    body = (f'<h1 class="display">Quizzes: {c["code"]}</h1><p class="lead">{len(bank)} original questions tagged with the {c["code"]} domains, task statements and services. '
            'Pick a mode: a five-question quick quiz, one service, one domain, scenarios, your weak areas, questions you got wrong, your bookmarks, the daily challenge, '
            'a timed quiz, a diagnostic test or the 20-question mini mock. Multiple-response questions say how many answers to choose. '
            'Your progress saves as you go, so you can leave and resume.</p>'
            + holder + app + (fixed.group(0) if fixed else '')
            + f'<p class="aw-note">Full-length timed exams ({c["nq"]} questions, {c["minutes"]} minutes) are on <a href="{course_url(c, "mock-exams/")}">Mock exams</a>.</p>'
            + disc + site.reviewed())
    rows = [('Quiz modes', f'{u}#quiz-modes', None), ('Build your own quiz', f'{u}#quiz', None)]
    desc = f'Free {c["code"]} practice quizzes: {len(bank)} original questions with explanations, by service, domain and scenario, with timed and diagnostic modes.'
    site.frame(c, u, f'{c["code"]} practice quizzes with explanations · {site.ns["SITE"]}', desc, TAB['Quizzes'], body,
               [(c['name'], page), ('Quizzes', u)], side=site.side(c, TAB['Quizzes'], rows, u, title='Quizzes'),
               ld_obj=site.resource(f'{c["code"]} practice quizzes', desc, u, 'Quiz', educationalLevel=c['short']), cls='aw-quizpage')
    site.add(u, 'tools/build_awscert.py', f'{c["code"]} practice quizzes', desc, ['AWS', c['code'], 'quiz'])
    return out


def write_assets(site):
    """aws.css, aws.js and the search index (before any page is framed, so the version hash is known)."""
    ns = site.ns
    css = open(os.path.join(HERE, 'awscert', 'assets', 'aws.css'), encoding='utf-8').read()
    js = open(os.path.join(HERE, 'awscert', 'assets', 'aws.js'), encoding='utf-8').read()
    files = site.files
    index = ([{'t': plain(t['title']), 'k': f'{c["code"]} · {s["short"]}', 'u': f'{site.lesson_url[c["key"] + ":" + s["slug"]]}#{t["id"]}', 'w': ' '.join(t['svcs'])}
              for c in COURSES for s in site.lessons[c['key']] for t in s['topics']]
             + [{'t': s['name'], 'k': 'AWS service · ' + s['cat'], 'u': site.svc_url(s['id']), 'w': s['x']['keywords'][0][1] if s['x'].get('keywords') else ''} for s in site.services]
             + [{'t': x['head'][1], 'k': 'Comparison', 'u': site.ref_url('compare:' + x['head'][0], 'saa'), 'w': ''} for x in site.compares]
             + [{'t': x['head'][1], 'k': 'Architecture pattern', 'u': f'{SHARED}patterns/{x["head"][0]}/', 'w': ''} for x in site.patterns]
             + [{'t': x['head'][1], 'k': f'{BY_KEY[x["head"][2]]["code"]} lab', 'u': course_url(BY_KEY[x['head'][2]], f'labs/{x["head"][0]}/'), 'w': ''} for x in site.labs]
             + [{'t': x['title'], 'k': 'Cheat sheet', 'u': f'{SHARED}cheat-sheets/{x["id"]}/', 'w': ''} for x in site.cheats]
             + [{'t': f'“{x["head"][1]}”', 'k': 'Exam keyword', 'u': f'{SHARED}compare/exam-keywords/#{x["head"][0]}', 'w': ''} for x in site.decoder]
             + [{'t': f'{c["code"]} {n}', 'k': c['name'], 'u': course_url(c, p), 'w': ''} for c in COURSES
                for n, p in (('study plan', 'study-plan/'), ('quizzes', 'quizzes/'), ('scenario practice', 'scenarios/'), ('mock exams', 'mock-exams/'),
                             ('hands-on labs', 'labs/'), ('learn by domain', 'learn/'))])
    idx = json.dumps(index, ensure_ascii=False, separators=(',', ':'))
    site.v = hashlib.md5((css + js + idx + json.dumps(files)).encode('utf-8')).hexdigest()[:10]
    ns['write']('assets/aws-index.json', idx)
    ns['write']('assets/aws.css', css)
    ns['write']('assets/aws.js', js)
    import design_system
    site.tools = design_system.toolbar(f'assets/aws-index.json?v={site.v}', 'Search the AWS Solutions Architect courses', 'Search services, lessons, patterns and labs ( / )')
