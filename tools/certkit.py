"""Shared engine for the certification courses (AWS Solutions Architect and Databricks Data Engineer).

A course family (build_awscert.AWS, build_dbxcert.DBX) is a Family object: its content folder (formats in tools/awslib.py),
its courses, tabs, labels and page wording. This module builds what both families have in common:
  certifications/<slug>/learn/ ...         Learn by Domain: domain overview, syllabus coverage matrix, lesson pages
  certifications/<slug>/labs/ ...          Hands-on labs
  certifications/<slug>/scenarios/         Scenario practice (questions load as JSON when the page opens)
  certifications/<slug>/mock-exams/        Mini mocks and full-length mock exams
  certifications/<slug>/progress/          My Progress
  certifications/<slug>/ study-plan/ quizzes/   course home, planner and quizzes (with build_certs.py's sections)
  <shared>/services/ compare/ cheat-sheets/     the family's shared directory, comparisons, keyword decoder and cheat sheets
Family-only pages (AWS patterns and tools; Databricks SQL and PySpark reference and tools) live in the family's module.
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
LEVEL_NAME = {'A': 'Associate', 'P': 'Professional'}


class Family:
    """One course family. Required: key, name, brand, src (awslib.Src), srcdir, checked, modified, shared, docs, courses, tabs,
    cost, cats, lang, cli_lang, cli_note, track, store, css, js, index, data_dir, builder, T (page wording), levels.
    Optional hooks: svc_extra(site, sid) -> [links], cert_extra(site, c) -> html."""
    def __init__(self, **kw):
        self.svc_extra = lambda site, sid: []
        self.mock_multi = 0
        self.cmp_attrs = []
        self.svc_path = 'services/'
        self.decoder_path = 'compare/exam-keywords/'
        self.__dict__.update(kw)
        self.by_key = {c['key']: c for c in self.courses}
        self.tab = {t[0]: i for i, t in enumerate(self.tabs)}
        for c in self.courses:
            c['F'] = self
            c['code_sfx'] = '' if c['code'] in c['full'] else f' ({c["code"]})'      # no "Data Engineer Associate (Data Engineer Associate)"
            c['label'] = c['name'] + ('' if c['code'] in c['name'] else f' ({c["code"]})')


def plain(x):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', inline(x)))).strip()


def course_url(c, path=''):
    return f'certifications/{c["slug"]}/{path}'


def tab_url(c, i):
    F = c['F']
    label, where, path = F.tabs[i]
    return course_url(c, path) if where == 'c' else F.shared + path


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


def code(arg, body, F):
    lang, _, title = (arg or 'text').partition(' ')
    name = F.lang.get(lang, lang)
    return pr.code_block(body, name if not title else f'{name} · {title}', note=F.cli_note if lang == F.cli_lang else '')


def table_block(arg, body, cls=''):
    """%input / %output: a caption and a table."""
    return f'<figure class="aw-io {cls}"><figcaption>{inline(arg)}</figcaption>{table_of(body)}</figure>'


def exercise(arg, body, F, n):
    """%exercise: an editable answer box with the solution hidden until asked for."""
    lang, kind, prompt = awslib.cells(arg)
    bits = (body + '\n').split('\n---\n')
    starter, solution, why = bits[0].strip('\n'), bits[1].strip('\n') if len(bits) > 1 else '', bits[2].strip() if len(bits) > 2 else ''
    assert solution, ('exercise without a solution', prompt)
    rows = max(3, min(14, starter.count('\n') + 2))
    return (f'<div class="aw-ex"><p><span class="aw-exkind">{esc(kind)}</span> {inline(prompt)}</p>'
            f'<label class="py-vh" for="ex-{n}">Your answer</label><textarea id="ex-{n}" class="aw-exedit" rows="{rows}" spellcheck="false" autocapitalize="off">{esc(starter)}</textarea>'
            f'<details class="aw-exsol"><summary>Show solution</summary>{code(lang, solution, F)}' + (f'<p>{inline(why)}</p>' if why else '') + '</details></div>')


def code_parts(parts, F):
    """Code, input and output blocks in order. A %code sql followed straight away by %code python (or the reverse) is shown side by side."""
    out, i = [], 0
    while i < len(parts):
        tag, arg, b = parts[i]
        if tag == 'code':
            nxt = parts[i + 1] if i + 1 < len(parts) else None
            l1 = (arg or 'text').split(' ')[0]
            if nxt and nxt[0] == 'code' and {l1, (nxt[1] or 'text').split(' ')[0]} == {'sql', 'python'}:
                out.append('<div class="aw-pair">' + code(arg, b, F) + code(nxt[1], nxt[2], F) + '</div>')
                i += 2
                continue
            out.append(code(arg, b, F))
        elif tag == 'input':
            out.append(table_block(arg or 'Sample input', b, 'aw-in'))
        elif tag == 'output':
            out.append(table_block(arg or 'Expected output', b, 'aw-out'))
        elif tag == 'flow':
            out.append(flow(b))
        elif tag == 'table':
            out.append(table_of(b))
        elif tag == 'exercise':
            out.append(exercise(arg, b, F, hashlib.md5((arg + b).encode()).hexdigest()[:8]))
        i += 1
    return out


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
    def __init__(self, ns, F):
        self.ns, self.F = ns, F
        src = F.src
        self.syl = awslib.syllabus(src)
        self.services = awslib.services(src, F.svc_file)
        self.svc = {s['id']: s for s in self.services}
        self.lessons = {c['key']: awslib.lessons(c['key'], src) for c in F.courses}
        self.compares = awslib.compares(src)
        self.decoder = awslib.decoder(src)
        self.patterns = awslib.patterns(src)
        self.labs = awslib.labs(src)
        self.cheats = awslib.cheats(src)
        self.practice = {c['key']: [q for q in awslib.questions('questions/*.txt', 'practice', src) if q['exam'] == c['key']] for c in F.courses}
        self.mocks = {c['key']: {} for c in F.courses}
        for q in awslib.questions('mocks/*.txt', 'mock', src):
            n = int(re.search(r'(\d+)\.txt$', q['file']).group(1))
            self.mocks[q['exam']].setdefault(n, []).append(q)
        self.pages, self.search = [], []
        self.lesson_url = {}            # 'saa:page#topic' and 'saa:page' -> url
        for c in F.courses:
            for s in self.lessons[c['key']]:
                u = course_url(c, f'learn/{s["slug"]}/')
                self.lesson_url[f'{c["key"]}:{s["slug"]}'] = u
                for t in s['topics']:
                    self.lesson_url[f'{c["key"]}:{s["slug"]}#{t["id"]}'] = f'{u}#{t["id"]}'
        for name, load in getattr(F, 'extra_data', {}).items():     # family content (Databricks: the SQL & PySpark reference)
            setattr(self, name, load())
        self.check()

    # ------------------------------------------------------------------ checks
    def check(self):
        F = self.F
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
        for c in F.courses:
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
        for c in F.courses:
            for q in self.practice[c['key']] + [q for qs in self.mocks[c['key']].values() for q in qs]:
                k = re.sub(r'\W+', ' ', (q.get('problem', '') + ' ' + q['q']).lower()).strip()     # scenario text + stem: shared stems are fine
                if k in seen:
                    errs.append(f'{q["id"]}: same question as {seen[k]}')
                seen[k] = q['id']
        if errs:
            raise SystemExit(f'{F.brand} course errors:\n  ' + '\n  '.join(errs))

    def ref_url(self, ref, exam):
        """'page#topic' (lesson of this exam), 'saa:page#topic', 'svc:id', 'pattern:slug', 'compare:id', 'lab:slug', 'cheat:id',
        'decoder:id', 'code:id' (family extra pages, see F.extra_refs), 'page:site/path/#anchor' (any page of the site) -> url"""
        F = self.F
        kind, _, rest = ref.partition(':')
        if kind in F.by_key:
            return self.lesson_url.get(ref)
        if kind == 'page':
            return rest if self.page_ok(rest) else None
        if kind in getattr(F, 'extra_refs', {}):
            return F.extra_refs[kind](self, rest)
        if kind == 'svc':
            return self.svc_url(rest) if rest in self.svc else None
        if kind == 'pattern':
            return f'{F.shared}patterns/{rest}/' if any(p['head'][0] == rest for p in self.patterns) else None
        if kind == 'compare':
            x = next((x for x in self.compares if x['head'][0] == rest), None)
            return f'{F.shared}compare/{group_slug(x["head"][2])}/#{rest}' if x else None
        if kind == 'lab':
            x = next((x for x in self.labs if x['head'][0] == rest), None)
            return course_url(F.by_key[x['head'][2]], f'labs/{rest}/') if x else None
        if kind == 'cheat':
            return f'{F.shared}cheat-sheets/{rest}/' if any(x['id'] == rest for x in self.cheats) else None
        if kind == 'decoder':
            return f'{F.shared}{F.decoder_path}#{rest}' if any(x['head'][0] == rest for x in self.decoder) else None
        if '#' not in ref and f'{exam}:{ref}' not in self.lesson_url:      # a bare topic id: find its lesson
            hits = [k for k in self.lesson_url if k.startswith(exam + ':') and k.endswith('#' + ref)]
            return self.lesson_url[hits[0]] if len(hits) == 1 else None
        return self.lesson_url.get(f'{exam}:{ref}')

    def page_ok(self, ref):
        """A link to another page of the site: the file must exist and, with an anchor, the section must be known."""
        f, _, a = ref.partition('#')
        path = f.replace('%20', ' ')
        sections = self.ns.get('_sections', {})
        if a and (path, a) in sections:
            return True
        disk = os.path.join(HERE, '..', path) if not path.endswith('/') and path else os.path.join(HERE, '..', path, 'index.html')
        if not a:
            return os.path.exists(disk) or path in self.ns.get('_planned', set())
        return os.path.exists(disk) and re.search(r'id="%s"' % re.escape(a), open(disk, encoding='utf-8').read()) is not None

    def topic_ref(self, ref, exam):
        """'roles-temp' -> 'iam-access#roles-temp' (bare topic ids are allowed in content)"""
        if ':' in ref or '#' in ref or f'{exam}:{ref}' in self.lesson_url:
            return ref
        hit = next(k for k in self.lesson_url if k.startswith(exam + ':') and k.endswith('#' + ref))
        return hit.split(':', 1)[1]

    def ref_title(self, ref, exam):
        F = self.F
        ref = self.topic_ref(ref, exam) if not ref.partition(':')[0] in ('svc', 'pattern', 'compare', 'lab', 'decoder', 'cheat', 'page') + tuple(F.by_key) + tuple(getattr(F, 'extra_refs', {})) else ref
        kind, _, rest = ref.partition(':')
        if kind == 'page':
            return rest
        if kind in getattr(F, 'extra_refs', {}):
            return F.extra_titles[kind](self, rest)
        if kind == 'svc':
            return self.svc[rest]['name']
        if kind in ('pattern', 'compare', 'lab', 'decoder'):
            src = {'pattern': self.patterns, 'compare': self.compares, 'lab': self.labs, 'decoder': self.decoder}[kind]
            return next(x['head'][1] for x in src if x['head'][0] == rest)
        if kind == 'cheat':
            return next(x['title'] for x in self.cheats if x['id'] == rest)
        ex, r = (kind, rest) if kind in F.by_key else (exam, ref)
        page, _, tid = r.partition('#')
        s = next(s for s in self.lessons[ex] if s['slug'] == page)
        return next(t['title'] for t in s['topics'] if t['id'] == tid) if tid else s['title']

    # ------------------------------------------------------------------ services
    def has_guide(self, s):
        return bool(s['x'].get('what'))

    def svc_url(self, sid):
        F = self.F
        s = self.svc[sid]
        if self.has_guide(s):
            return f'{F.shared}{F.svc_path}{sid}/'
        card = s['x'].get('card')
        return card[0][1].replace(' ', '%20') if card else f'{F.shared}{F.svc_path}#{sid}'

    def svc_links(self, sid, exam=None):
        """Full guide · practice quiz · cheat sheet · family extras (AWS patterns, Databricks code and scenarios) · official docs."""
        F, T = self.F, self.F.T
        s = self.svc[sid]
        out = []
        if self.has_guide(s):
            out.append(f'<a href="{F.shared}{F.svc_path}{sid}/">{T["svc_guide"]}</a>')
        for _, card in s['x'].get('card', []):
            out.append(f'<a href="{card.replace(" ", "%20")}">{T["full_ref"]}</a>')
        c = F.by_key[exam or F.courses[0]['key']]
        out.append(f'<a href="{course_url(c, "quizzes/")}?svc={sid}#quiz-modes">{T["svc_quiz"]}</a>')
        sheets = [x for x in self.cheats if sid in re.findall(r'svc:([\w-]+)', x['ref'])]
        if sheets:
            out.append(f'<a href="{F.shared}cheat-sheets/{sheets[0]["id"]}/">Cheat sheet</a>')
        out += F.svc_extra(self, sid)
        for u, label in [awslib.cells(l) for l in awslib.lines_of(s['x']['doc'][0][1])][:1]:
            out.append(f'<a href="{e(u if u.startswith("http") else F.docs + u)}" rel="noopener" target="_blank">Official documentation</a>')
        return out

    def svc_chips(self, ids, exam=None):
        return ''.join(f'<a class="aw-svc" href="{self.svc_url(i)}">{esc(self.svc[i]["name"])}</a>' for i in ids)

    # ------------------------------------------------------------------ topic rendering (lessons and service guides)
    def topic_html(self, t, url, key, exam, title_tag='h2'):
        F, T = self.F, self.F.T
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
        main += code_parts([p for p in t['parts'] if p[0] in ('flow', 'table', 'code', 'input', 'output')], F)
        exs = code_parts([p for p in t['parts'] if p[0] == 'exercise'], F)
        if one('limits') and F.limits_main:
            main.append(points(one('limits'), 'aw-limits', 'Important limitations'))
        if one('keywords'):
            main.append('<p class="aw-kw"><strong>Exam keywords:</strong> ' + ''.join(f'<span class="py-chip">{esc(k.strip())}</span>' for k in one('keywords').split(',') if k.strip()) + '</p>')
        if 'features' in x or 'deep' in x or one('internals'):
            body = (points(one('features'), '', 'Key features') if 'features' in x else '')
            body += ''.join((f'<h4>{inline(a)}</h4>' if a else '') + pr.paras(b) for a, b in x.get('deep', []))
            body += (f'<h4>How it works internally</h4>{pr.paras(one("internals"))}' if one('internals') else '')
            more.append(('Deep dive', body))
        if one('example'):
            more.append((T['example'], pr.paras(one('example'))))
        prod = ''.join(points(one(k), '', h) for k, h in (('security', 'Security'), ('resilience', 'Availability and resilience'),
                                                           ('performance', 'Performance'), ('pricing', 'Pricing model'), ('limits', 'Limits and quotas'),
                                                           ('best', 'Best practices')) if k in x and not (k == 'limits' and F.limits_main))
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
            more.append((T['scenario'], ''.join(f'<p><strong>{inline(q)}</strong></p><p>{inline(a)}</p>' for q, a in qs)))
        details = ''.join(f'<details class="py-more aw-more"><summary>{h}</summary>{b}</details>' for h, b in more)
        if exs:
            details += '<div class="aw-exs"><h3>Try it</h3>' + ''.join(exs) + '</div>'
        chk = check_html(awslib.parse_check(one('check')), key.replace(':', '-').replace('/', '-')) if 'check' in x else ''
        sees = [awslib.cells(l) for a, b in x.get('see', []) for l in awslib.lines_of(b)]
        see = ''
        if sees:
            see = '<p class="aw-see"><strong>See also:</strong> ' + ' · '.join(f'<a href="{self.ref_url(r, exam) or "#"}">{inline(lbl)}</a>' for r, lbl in sees) + '</p>'
            for r, _ in sees:
                assert self.ref_url(r, exam), (url, 'unknown see', r)
        svcs = ''
        if t.get('svcs'):
            svcs = f'<div class="aw-svcrow"><strong>{T["svcs_label"]}</strong> ' + self.svc_chips(t['svcs'], exam) + '</div>'
        docs = [awslib.cells(l) for a, b in x.get('doc', []) for l in awslib.lines_of(b)]
        doc = ('<p class="py-doc">Official documentation: ' + ' · '.join(f'<a href="{e(u if u.startswith("http") else F.docs + u)}" target="_blank" rel="noopener">{inline(l)}</a>' for u, l in docs) + '</p>') if docs else ''
        tasks = ''.join(f'<span class="aw-task" title="{T["task_title"]} {e(k)}">{esc(k)}</span>' for k in t.get('tasks', []))
        return (f'<section class="py-topic aw-topic" id="{t["id"]}" data-key="{e(key)}" data-url="{e(url)}" data-title="{e(plain(t["title"]))}">'
                f'<div class="py-thead"><{title_tag}>{inline(t["title"])}</{title_tag}>{tasks}</div>{"".join(main)}{details}{chk}{svcs}{see}{doc}'
                f'<div class="py-acts">{pr.ACT_BTNS}</div></section>')

    # ------------------------------------------------------------------ frame
    def frame(self, c, path, title, desc, tab, body, crumbs, side='', toc=None, ld_obj=None, store=None, extra_js='', cls='', robots=''):
        ns, F = self.ns, self.F
        head, header, footer, ld, breadcrumb_ld = ns['head'], ns['header'], ns['footer'], ns['ld'], ns['breadcrumb_ld']
        BASE_URL = ns['BASE_URL']
        all_crumbs = [('Home', ''), ('Certifications', 'certifications/')] + crumbs
        crumb_html = ('<nav class="crumbs" aria-label="Breadcrumb">' + '<span aria-hidden="true">/</span>'.join(
            (f'<a href="{u or "index.html"}">{esc(n)}</a>' if i < len(all_crumbs) - 1 else f'<span aria-current="page">{esc(n)}</span>') for i, (n, u) in enumerate(all_crumbs)) + '</nav>')
        mtp = json.dumps({'kind': 'guide', 'url': path, 'title': title.split(' · ')[0], 'track': F.track}, ensure_ascii=False).replace('</', '<\\/')
        v = self.v
        extra = (f'{robots}<link rel="stylesheet" href="assets/pyref.css?v={v}">\n<link rel="stylesheet" href="assets/sparkref.css?v={v}">\n'
                 + ''.join(f'<link rel="stylesheet" href="{x}?v={v}">\n' for x in F.css))
        h = head(title, desc, extra, page=path, ld_html='')
        h = h.replace('</head>', (ld(ld_obj) if ld_obj else '') + ld(breadcrumb_ld(all_crumbs)) + '</head>', 1)
        toc_html = (f'<aside class="py-toc" aria-label="On this page"><h2>On this page</h2><ul>' + ''.join(f'<li><a href="{path}#{i}">{inline(t)}</a></li>' for t, i in toc) + '</ul></aside>') if toc else ''
        grid = 'py-grid' + (' has-side' if side else '') + (' has-toc' if toc else '')
        tabs = self.tabs_html(c, tab)
        doc = f'''{h}
<body class="py-page sp-page aw-page {F.body_cls}{cls}" data-track="{c["track"] if c else F.track}" data-course="{c["key"] if c else ""}">
{header()}
<main id="main" class="py">
  <div class="container">
    {crumb_html}
    {tabs}
    {self.tools}
    <div class="{grid}">{side}<div class="py-body">
{body}
    </div>{toc_html}</div>
    {F.T["unofficial"]}
  </div>
</main>
<script>window.MT_PAGE = {mtp}; window.MT_PYREF = {{ v: "{v}", key: "{store or (c["store"] if c else F.store)}", name: "{F.brand}", items: ".py-topic, .py-q" }};
window.MT_AWS = {json.dumps(dict({"course": c["key"] if c else "", "shared": F.shared, "courses": {k["key"]: {"slug": k["slug"], "code": k["code"], "short": k["short"], "store": k["store"]} for k in F.courses}}, **F.js_cfg))};</script>
{extra_js}
{footer()}'''
        doc = doc.replace('<head>\n', '<head>\n<base href="/">\n', 1).replace('href="#main"', f'href="{path}#main"')
        doc = doc.replace('</body>', f'<script src="assets/pyref.js?v={v}" defer></script>\n<script src="assets/sparkref.js?v={v}" defer></script>\n'
                                     + ''.join(f'<script src="{x}?v={v}" defer></script>\n' for x in F.js) + '</body>')
        doc = re.sub(r'href="([^"]* Reference\.html)', lambda m: 'href="' + m.group(1).replace(' ', '%20'), doc)
        ns['write'](path + 'index.html', doc)

    def tabs_html(self, c, current):
        F = self.F
        cc = c or F.courses[0]
        lis = ''.join(f'<li><a href="{tab_url(cc, i)}" data-tab="{i}"{" data-ctab" if F.tabs[i][1] == "c" else ""}{" aria-current=page" if i == current else ""}>{n}</a></li>'
                      for i, (n, _, _) in enumerate(F.tabs))
        switch = ''
        if c is None:      # shared page: choose which course the tab bar opens
            switch = ('<div class="aw-switch" role="group" aria-label="Course">' + ''.join(
                f'<button type="button" class="qc-pill" data-course="{k["key"]}" aria-pressed="{"true" if k is F.courses[0] else "false"}">{k["code"]}</button>' for k in F.courses) + '</div>')
        name = cc['label'] if c else F.T['courses']
        return f'<nav class="py-tabs sp-tabs aw-tabs" aria-label="{e(name)} sections">{switch}<ul>{lis}</ul></nav>'

    def side(self, c, tab, rows, current, title=None):
        """rows: [(label, url, sub-rows or None)]"""
        F = self.F
        out = []
        for label, u, sub in rows:
            here = u == current
            s = ''
            if here and sub:
                s = '<ul>' + ''.join(f'<li><a href="{su}">{inline(sl)}</a></li>' for sl, su in sub) + '</ul>'
            out.append(f'<li{" class=is-here" if here else ""}><a href="{u}"{" aria-current=page" if here else ""}>{inline(label)}</a>{s}</li>')
        cc = c or F.courses[0]
        other = ''.join(f'<li><a href="{tab_url(cc, i)}"{" data-ctab" if F.tabs[i][1] == "c" else ""} data-tab="{i}">{n}</a></li>' for i, (n, _, _) in enumerate(F.tabs) if i != tab)
        return (f'<nav class="py-side" id="py-side" aria-label="Topics"><button type="button" class="py-sideclose" aria-label="Close the topic list">×</button>'
                f'<h2>{esc(title or F.tabs[tab][0])}</h2><ol class="sp-side">{"".join(out)}</ol><h2>Other tabs</h2><ol class="sp-other">{other}</ol></nav>')

    def resource(self, title, desc, path, kind='LearningResource', **more):
        ns = self.ns
        return dict({'@context': 'https://schema.org', '@type': kind, 'name': title, 'description': desc, 'url': ns['BASE_URL'] + path, 'inLanguage': 'en',
                     'isAccessibleForFree': True, 'author': ns['ORG'], 'publisher': ns['ORG'], 'dateModified': self.F.modified}, **more)

    def add(self, path, src, title, desc, topics):
        self.pages.append((path, src))
        self.search.append(dict(title=title, desc=desc[:400], topics=topics, url=path, track=self.F.name, key=self.F.track, q=1))

    def reviewed(self):
        return f'<p class="aw-reviewed">Last reviewed {self.F.checked} against the official {self.F.brand} documentation and exam guides.</p>'


NOT_COVERED = '<em>Not yet covered</em>'


def group_slug(g):
    return re.sub(r'[^a-z0-9]+', '-', g.lower()).strip('-')


def domain_of(syl, exam, task):
    """'1.2' or '1.2.3' -> domain dict"""
    return next(d for d in syl[exam]['domains'] if d['id'] == task.split('.')[0])


# ====================================================================== page builders
def stats(site, c):
    F, T = site.F, site.F.T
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
    F, T = site.F, site.F.T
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
            units = [(t['id'], t['title'])] if not c.get('skills') else [(sid, txt) for sid, txt in t['skills']]
            for uid, txt in units:
                ls, pq, mq, lb = roll(uid, 'lesson'), roll(uid, 'practice'), roll(uid, 'mock'), roll(uid, 'lab')
                if not ls:
                    gaps.append(uid)
                links = ' · '.join(f'<a href="{u}">{inline(n)}</a>' for n, u in ls[:4]) + (f' <small>+{len(ls) - 4} more</small>' if len(ls) > 4 else '')
                short = txt if not c.get('skills') else re.sub(r' \(for example.*$', '', txt)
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
    unit = T['unit'] if not c.get('skills') else 'skill'
    body = (f'<h1 class="display">Learn by domain: {esc(c["code"])}</h1>'
            f'<p class="lead">Lessons follow the official {c["code"]} outline: {len(syl[k]["domains"])} domains, '
            f'{sum(len(d["tasks"]) for d in syl[k]["domains"])} {T["unit"]}s'
            + (f' and {sum(len(t["skills"]) for d in syl[k]["domains"] for t in d["tasks"])} skills' if c.get('skills') else '') +
            f'. Each topic gives the main idea in a minute or two; open the expandable parts for depth, production detail and exam tips.</p>'
            + (f'<p class="aw-note">Professional lessons assume the Associate material. Where a topic builds on it, the lesson links to the '
               f'<a href="{course_url(F.courses[0], "learn/")}">Associate lesson</a> instead of repeating it.</p>' if c.get('prof') else '')
            + dom_html +
            f'<section id="coverage"><h2>Syllabus coverage matrix</h2><p>Every official {unit} with the lessons that teach it and how many practice questions, '
            f'mock exam questions and labs test it. Source: <a href="{syl[k]["guide"]}" rel="noopener" target="_blank">official exam guide</a>, checked {F.checked}.</p>'
            f'<div class="py-tbl aw-matrix" tabindex="0"><table><thead><tr><th>{unit.capitalize()}</th><th>Lessons</th><th>Practice</th><th>Mock</th><th>Labs</th></tr></thead>'
            f'<tbody>{"".join(matrix)}</tbody></table></div></section>' + site.reviewed())
    toc = [(f'Domain {d["id"]}: {d["name"]}', f'd{d["id"]}') for d in syl[k]['domains']] + [('Syllabus coverage matrix', 'coverage')]
    desc = f'Learn the {c["code"]} exam by domain: original lessons for every official {T["unit"]}, with a syllabus coverage matrix.'
    site.frame(c, base, f'Learn by domain: {c["label"]} · {site.ns["SITE"]}', desc, F.tab['Learn by Domain'], body,
               [(c['name'], course_url(c)), ('Learn by domain', base)], side=site.side(c, F.tab['Learn by Domain'], rows, base), toc=toc,
               ld_obj=site.resource(f'{c["name"]}: learn by domain', desc, base, 'Course', provider=site.ns['ORG']))
    site.add(base, f'{F.srcdir}/syllabus.txt', f'{c["name"]}: learn by domain', desc, [F.brand, c['code']])
    # lesson pages
    order = [s for d in syl[k]['domains'] for s in by_dom[d['id']]]
    for i, s in enumerate(order):
        u = site.lesson_url[f'{k}:{s["slug"]}']
        d = next(x for x in syl[k]['domains'] if x['id'] == str(s['domain']))
        assert all(site.ref_url(l[0], k) for l in s['links']), (s['file'], 'unknown #link', [l[0] for l in s['links'] if not site.ref_url(l[0], k)])
        links = ''.join(f'<li><a href="{site.ref_url(l[0], k)}">{inline(l[1])}</a></li>' for l in s['links'])
        rev = (f'<section class="py-rev" aria-labelledby="revise"><h2 id="revise">Revise in two minutes</h2><ul>{"".join(f"<li>{inline(x)}</li>" for x in s["revise"])}</ul></section>' if s['revise'] else '')
        tasks = sorted({x for t in s['topics'] for x in t['tasks']}, key=lambda z: [int(p) for p in z.split('.')])
        pn = (f'<nav class="py-pn" aria-label="Lessons">' + (f'<a href="{site.lesson_url[k + ":" + order[i - 1]["slug"]]}"><small>Previous</small>{esc(order[i - 1]["title"])}</a>' if i else '<span></span>')
              + (f'<a class="is-next" href="{site.lesson_url[k + ":" + order[i + 1]["slug"]]}"><small>Next</small>{esc(order[i + 1]["title"])}</a>' if i + 1 < len(order)
                 else f'<a class="is-next" href="{course_url(c, "scenarios/")}"><small>Next</small>Scenario practice</a>') + '</nav>')
        body = (f'<span class="kicker">Domain {d["id"]} · {esc(d["name"])} · {d["weight"]}%</span><h1 class="display">{esc(s["title"])}</h1><p class="lead">{inline(s["intro"])}</p>'
                f'<p class="aw-tasksline">{T["tasks_label"]} ' + ''.join(f'<span class="aw-task">{x}</span>' for x in tasks) + '</p>'
                f'<div class="py-jump"><span class="py-prog" data-prefix="t:{s["slug"]}/" data-total="{len(s["topics"])}">{len(s["topics"])} topics</span>'
                f'<button type="button" class="py-act sp-openall" hidden>Expand all</button></div>'
                + (f'<ul class="sp-links">{links}</ul>' if links else '') + rev
                + ''.join(site.topic_html(t, f'{u}#{t["id"]}', f't:{s["slug"]}/{t["id"]}', k) for t in s['topics'])
                + f'<p class="aw-quizme"><a class="btn btn-line" href="{course_url(c, "quizzes/")}?dom={d["id"]}#quiz-modes">Practise this domain</a> <a class="btn btn-line" href="{course_url(c, "scenarios/")}?dom={d["id"]}">Scenarios for this domain</a></p>'
                + site.reviewed() + pn)
        toc = ([('Revise in two minutes', 'revise')] if s['revise'] else []) + [(t['title'], t['id']) for t in s['topics']]
        desc = re.sub(r'[`*]', '', f'{plain(s["intro"])} {c["code"]} lesson: {len(s["topics"])} topics.')[:300]
        site.frame(c, u, f'{s["title"]} · {c["code"]} · {site.ns["SITE"]}', desc, F.tab['Learn by Domain'], body,
                   [(c['name'], course_url(c)), ('Learn by domain', base), (s['short'], u)], side=site.side(c, F.tab['Learn by Domain'], rows, u), toc=toc,
                   ld_obj=site.resource(s['title'], desc, u, 'TechArticle', headline=s['title'], teaches=[plain(t['title']) for t in s['topics']]))
        site.add(u, f'{F.srcdir}/{s["file"]}', f'{c["code"]}: {s["title"]}', ', '.join(plain(t['title']) for t in s['topics']), [F.brand, c['code'], d['name']])



def lvl_badges(levels):
    return ''.join(f'<span class="aw-lv aw-lv-{l}">{LEVEL_NAME[l]}</span>' for l in levels)


def build_services(site):
    F, T = site.F, site.F.T
    base = F.shared + F.svc_path
    by_cat = {cat: [s for s in site.services if s['cat'] == cat] for cat in F.cats}
    unknown = {s['cat'] for s in site.services} - set(F.cats)
    assert not unknown, unknown
    guides = [s for s in site.services if site.has_guide(s)]
    rows = [('Service directory', base, [(cat, f'{base}#{group_slug(cat)}') for cat in F.cats if by_cat[cat]])] + \
           [(s['name'], f'{base}{s["id"]}/', None) for s in sorted(guides, key=lambda s: s['name'].lower())]
    def card(s):
        x = s['x']
        one = lambda t: x[t][0][1] if t in x else ''
        kw = ''.join(f'<span class="py-chip">{esc(k.strip())}</span>' for k in one('keywords').split(',')[:6] if k.strip())
        rel = ', '.join(f'<a href="{site.svc_url(r)}">{esc(site.svc[r]["name"])}</a>' for r in awslib.split_list(one('related')))
        tasks = ''.join(f'<span class="aw-task">{esc(t)}</span>' for t in s['tasks'])
        extra = F.card_extra(site, s) if hasattr(F, 'card_extra') else ''
        feats = ''.join(f'<li>{inline(l)}</li>' for l in awslib.lines_of(one('features'))[:3])
        links = ' · '.join(site.svc_links(s['id'], F.courses[0]['key'] if 'A' in s['levels'] else F.courses[1]['key']))
        words = ' '.join([s['name'], s['cat'], one('keywords'), one('purpose')]).lower()
        return (f'<article class="aw-card" id="{s["id"]}" data-cat="{e(s["cat"])}" data-lv="{" ".join(s["levels"])}" data-w="{e(words)}">'
                f'<h3>{esc(s["name"])}</h3><p class="aw-purpose">{inline(one("purpose"))}</p><p class="aw-badges">{lvl_badges(s["levels"])}{tasks}</p>'
                + (f'<ul class="aw-feats">{feats}</ul>' if feats else '') + (f'<p class="aw-kw">{kw}</p>' if kw else '')
                + (f'<p class="aw-tip"><strong>Quick revision:</strong> {inline(one("tip"))}</p>' if one('tip') else '')
                + extra + (f'<p class="aw-rel"><strong>Related:</strong> {rel}</p>' if rel else '') + f'<p class="aw-links">{links}</p></article>')
    secs = ''.join(f'<section class="aw-cat" id="{group_slug(cat)}"><h2>{esc(cat)} <small>{len(by_cat[cat])}</small></h2><div class="aw-cards">'
                   + ''.join(card(s) for s in sorted(by_cat[cat], key=lambda s: s['name'].lower())) + '</div></section>' for cat in F.cats if by_cat[cat])
    filt = (f'<div class="aw-filter rm-box"><label for="aw-q"><strong>{T["svc_find"]}</strong></label> <input type="search" id="aw-q" placeholder="{T["svc_find_ph"]}" autocomplete="off">'
            '<div class="qc-pills" role="group" aria-label="Exam"><button type="button" class="qc-pill" data-lv="" aria-pressed="true">All</button>'
            '<button type="button" class="qc-pill" data-lv="A" aria-pressed="false">Associate</button><button type="button" class="qc-pill" data-lv="P" aria-pressed="false">Professional</button></div>'
            '<p class="aw-count" data-count></p></div>')
    n_card = sum(1 for s in site.services if s['x'].get('card'))
    body = (f'<h1 class="display">{T["svc_h1"]}</h1><p class="lead">' + T['svc_lead'].format(n=len(site.services), cats=sum(1 for c in F.cats if by_cat[c]), guides=len(guides), cards=n_card)
            + f'</p>{filt}<div class="aw-dir">{secs}</div>' + site.reviewed())
    desc = T['svc_desc'].format(n=len(site.services))
    site.frame(None, base, f'{T["svc_title"]} · {site.ns["SITE"]}', desc, F.tab[T['svc_tab']], body,
               [(F.name, F.shared), (T['svc_crumb'], base)], side=site.side(None, F.tab[T['svc_tab']], rows, base),
               toc=[(c, group_slug(c)) for c in F.cats if by_cat[c]], ld_obj=site.resource(T['svc_h1'], desc, base, 'ItemList', numberOfItems=len(site.services)))
    site.add(base, f'{F.srcdir}/{F.svc_file}.txt', T['svc_h1'], desc, [F.brand, T['svc_topic']])
    for s in guides:
        u = f'{base}{s["id"]}/'
        x = s['x']
        one = lambda t: x[t][0][1] if t in x else ''
        cmp_ = [cx for cx in site.compares if s['id'] in awslib.split_list(cx['head'][3])]
        pats = [p for p in site.patterns if s['id'] in awslib.split_list(p['head'][3])]
        labs = [lb for lb in site.labs if s['id'] in re.findall(r'svc:([\w-]+)', ' '.join(b for _, _, b in lb['parts'])) or s['id'] in lb['head'][1].lower()]
        nq = {c['key']: sum(1 for q in site.practice[c['key']] if s['id'] in q['svcs']) for c in F.courses}
        rel = ''.join(f'<li><a href="{site.svc_url(r)}">{esc(site.svc[r]["name"])}</a>: {inline(site.svc[r]["x"]["purpose"][0][1])}</li>' for r in awslib.split_list(one('related')))
        extra = ''
        if cmp_:
            extra += '<h3>Compare</h3><ul>' + ''.join(f'<li><a href="{site.ref_url("compare:" + cx["head"][0], F.courses[0]["key"])}">{esc(cx["head"][1])}</a></li>' for cx in cmp_) + '</ul>'
        if pats:
            extra += '<h3>Architecture patterns that use it</h3><ul>' + ''.join(f'<li><a href="{F.shared}patterns/{p["head"][0]}/">{esc(p["head"][1])}</a></li>' for p in pats) + '</ul>'
        topic = {'id': 'guide', 'title': f'{s["name"]} at a glance', 'tasks': s['tasks'], 'svcs': [], 'parts': s['parts']}
        body = (f'<span class="kicker">{esc(s["cat"])} · {T["svc_kicker"]}</span><h1 class="display">{esc(s["name"])}</h1><p class="lead">{inline(one("purpose"))}</p>'
                f'<p class="aw-badges">{lvl_badges(s["levels"])}' + ''.join(f'<span class="aw-task">{esc(t)}</span>' for t in s['tasks']) + '</p>'
                f'<p class="aw-links aw-quick">{" · ".join(site.svc_links(s["id"], F.courses[0]["key"] if "A" in s["levels"] else F.courses[1]["key"]))}</p>'
                f'<p class="aw-qcount">{T["svc_qcount"]} ' + ' · '.join(f'<a href="{course_url(c, "quizzes/")}?svc={s["id"]}#quiz-modes">{c["code"]}: {nq[c["key"]]}</a>' for c in F.courses) + '</p>'
                + site.topic_html(topic, u + '#guide', f't:svc/{s["id"]}', F.courses[0]['key'], 'h2')
                + (f'<section id="related"><h2>{T["svc_related"]}</h2><ul>{rel}</ul>{extra}</section>' if rel or extra else '') + site.reviewed())
        desc = re.sub(r'[`*]', '', T['svc_page_desc'].format(name=s['name'], purpose=plain(one('purpose'))))[:300]
        site.frame(None, u, f'{s["name"]}: {T["svc_page_title"]} · {site.ns["SITE"]}', desc, F.tab[T['svc_tab']], body,
                   [(F.name, F.shared), (T['svc_crumb'], base), (s['name'], u)], side=site.side(None, F.tab[T['svc_tab']], rows, u),
                   toc=[('At a glance', 'guide')] + ([(T['svc_related'], 'related')] if rel or extra else []),
                   ld_obj=site.resource(s['name'], desc, u, 'TechArticle', headline=f'{s["name"]} {T["svc_kicker"]}'))
        site.add(u, f'{F.srcdir}/{F.svc_file}.txt', f'{s["name"]} {T["svc_kicker"]}', plain(one('purpose')), [F.brand, s['name'], s['cat']])


def dec_links(site, xx):
    """Decoder entry: related links and official documentation (optional %see and %doc)."""
    F = site.F
    out = ''
    sees = [awslib.cells(l) for a, b in xx.get('see', []) for l in awslib.lines_of(b)]
    if sees:
        for r, _ in sees:
            assert site.ref_url(r, F.courses[0]['key']) or site.ref_url(r, F.courses[1]['key']), ('decoder see', r)
        out += '<p class="aw-see"><strong>See also:</strong> ' + ' · '.join(f'<a href="{site.ref_url(r, F.courses[0]["key"]) or site.ref_url(r, F.courses[1]["key"])}">{inline(l)}</a>' for r, l in sees) + '</p>'
    docs = [awslib.cells(l) for a, b in xx.get('doc', []) for l in awslib.lines_of(b)]
    if docs:
        out += '<p class="py-doc">Official documentation: ' + ' · '.join(f'<a href="{e(u if u.startswith("http") else F.docs + u)}" target="_blank" rel="noopener">{inline(l)}</a>' for u, l in docs) + '</p>'
    return out


def build_compare(site):
    F, T = site.F, site.F.T
    base = F.shared + 'compare/'
    groups = []
    for cx in site.compares:
        if cx['head'][2] not in groups:
            groups.append(cx['head'][2])
    rows = ([(T['rows0'], base, None)] + [(f'{g} ({sum(1 for x in site.compares if x["head"][2] == g)})', f'{base}{group_slug(g)}/',
              [(x['head'][1], f'{base}{group_slug(g)}/#{x["head"][0]}') for x in site.compares if x['head'][2] == g]) for g in groups]
            + [(T['dec_name'], f'{F.shared}{F.decoder_path}', None), ('Decision tools', f'{F.shared}tools/', None)])
    side = lambda u: site.side(None, F.tab[T['cmp_tab']], rows, u)
    # picker data: the comparable attributes of every service that has them
    ATTR = F.cmp_attrs
    data = {}
    for s in site.services:
        x = s['x']
        if sum(1 for a, _ in ATTR if a in x) >= 6:
            data[s['id']] = {'n': s['name'], 'c': s['cat'], 'u': site.svc_url(s['id']),
                             'a': {a: [inline(l.removeprefix('- ')) for l in awslib.lines_of(x[a][0][1])] for a, _ in ATTR if a in x}}
    pick = (f'<section class="aw-picker rm-box" id="picker"><h2>{T["pick_h2"]}</h2><p>{T["pick_p"].format(n=len(data))}</p><div class="aw-pickrow">'
            + ''.join(f'<label>{T["pick_label"]} {n}<select data-pick="{n}"><option value="">{"Choose" if n < 3 else "Optional"}</option>'
                      + ''.join(f'<optgroup label="{e(cat)}">' + ''.join(f'<option value="{sid}">{esc(d["n"])}</option>' for sid, d in sorted(data.items(), key=lambda z: z[1]['n']) if d['c'] == cat) + '</optgroup>' for cat in F.cats if any(d['c'] == cat for d in data.values()))
                      + '</select></label>' for n in (1, 2, 3))
            + f'</div><div class="aw-pickout" aria-live="polite"></div>'
            f'<script type="application/json" class="aw-pickdata">{json.dumps({"attrs": ATTR, "svc": data}, ensure_ascii=False).replace("</", "<" + chr(92) + "/")}</script></section>')
    lst = ''.join(f'<section><h2>{esc(g)}</h2><ul class="aw-cmplist">' + ''.join(f'<li><a href="{base}{group_slug(g)}/#{x["head"][0]}">{esc(x["head"][1])}</a></li>' for x in site.compares if x['head'][2] == g) + '</ul></section>' for g in groups)
    if not data:
        pick = ''
    body = (f'<h1 class="display">{T["cmp_h1"]}</h1><p class="lead">' + T['cmp_lead'].format(n=len(site.compares), dec=f'{F.shared}{F.decoder_path}', tools=f'{F.shared}tools/')
            + f'</p>{pick}{lst}' + site.reviewed())
    desc = T['cmp_desc'].format(n=len(site.compares))
    site.frame(None, base, f'{T["cmp_title"]} · {site.ns["SITE"]}', desc, F.tab[T['cmp_tab']], body,
               [(F.name, F.shared), (T['cmp_crumb'], base)], side=side(base), toc=([(T['rows0'], 'picker')] if pick else []) + [(g, '') for g in []],
               ld_obj=site.resource(T['cmp_h1'], desc, base))
    site.add(base, f'{F.srcdir}/compare.txt', T['cmp_h1'], desc, [F.brand, 'comparison'])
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
        body = (f'<span class="kicker">{T["cmp_crumb"].capitalize()}</span><h1 class="display">{esc(g)}: {T["cmp_group"]}</h1>'
                f'<p class="lead">{len(items)} comparisons. Each ends with scenarios that decide between the options.</p>{secs}' + site.reviewed())
        desc = f'{g} {T["cmp_group_desc"]}: ' + ', '.join(x['head'][1] for x in items)
        site.frame(None, u, f'{g} comparisons: {F.name} · {site.ns["SITE"]}', desc[:300], F.tab[T['cmp_tab']], body,
                   [(F.name, F.shared), (T['cmp_crumb'], base), (g, u)], side=side(u), toc=[(x['head'][1], x['head'][0]) for x in items],
                   ld_obj=site.resource(f'{g} comparisons', desc[:300], u, 'TechArticle', headline=f'{g} {T["cmp_group_desc"]}'))
        site.add(u, f'{F.srcdir}/compare.txt', f'{g} {T["cmp_group_desc"]}', desc, [F.brand, 'comparison', g])
    # exam keyword decoder
    u = f'{F.shared}{F.decoder_path}'
    secs, match = '', {}
    for x in site.decoder:
        did, req = x['head']
        xx = x['x']
        one = lambda t: xx[t][0][1] if t in xx else ''
        match[did] = {'n': req, 'm': [m.strip().lower() for m in one('match').split(',') if m.strip()] or [req.lower()]}
        ex = awslib.parse_check(one('example')) if one('example') else []
        secs += (f'<section class="py-topic aw-dec" id="{did}" data-key="t:dec/{did}" data-url="{u}#{did}" data-title="{e(req)}"><div class="py-thead"><h2>“{esc(req)}”</h2></div>'
                 f'<p class="py-what"><strong>Meaning:</strong> {inline(one("meaning"))}</p>'
                 f'<p><strong>{T["dec_fit"]}</strong> {inline(one("services"))}</p>' + points(one('conditions'), '', 'What decides the choice')
                 + points(one('misleading'), 'py-bad', T['dec_bad'])
                 + (check_html(ex, f'dec-{did}') if ex else '') + f'<details class="py-more aw-more"><summary>{T["dec_reason"]}</summary>{pr.paras(one("reasoning"))}</details>'
                 + dec_links(site, xx)
                 + f'<div class="py-acts">{pr.ACT_BTNS}</div></section>')
    tool = ('<section class="aw-decoder rm-box" id="decode"><h2>Decode a question</h2><p>Paste a practice question. The decoder marks the requirement phrases '
            'it recognises and links to what each one means. It does not answer the question: weigh every requirement together.</p>'
            f'<label for="aw-dectext" class="py-vh">Question text</label><textarea id="aw-dectext" rows="5" placeholder="{T["dec_ph"]}"></textarea>'
            '<button type="button" class="btn btn-rust" data-decode>Decode</button><div class="aw-decout" aria-live="polite"></div>'
            f'<script type="application/json" class="aw-decdata">{json.dumps(match, ensure_ascii=False)}</script></section>')
    body = (f'<span class="kicker">Exam decision making</span><h1 class="display">{T["dec_name"]}</h1><p class="lead">' + T['dec_lead'].format(n=len(site.decoder))
            + '</p>' + tool + secs + site.reviewed())
    desc = T['dec_desc'].format(n=len(site.decoder))
    site.frame(None, u, f'{T["dec_title"]} · {site.ns["SITE"]}', desc, F.tab[T['cmp_tab']], body,
               [(F.name, F.shared), (T['cmp_crumb'], base), (T['dec_crumb'], u)], side=side(u),
               toc=[('Decode a question', 'decode')] + [(x['head'][1], x['head'][0]) for x in site.decoder], ld_obj=site.resource(T['dec_ld'], desc, u))
    site.add(u, f'{F.srcdir}/decoder.txt', T['dec_ld'], desc, [F.brand, 'exam keywords'])


LAB_LEVELS = {'Beginner': 1, 'Intermediate': 2, 'Advanced': 3}


def lab_notebook(F, title, xx):
    """A lab's SQL and Python blocks as a Databricks notebook in source format (.py), or '' when it has none.
    Markdown cells carry the objective and steps; shell/CLI blocks stay as markdown code because they run on your own machine."""
    cells = []
    md = lambda text: '\n'.join('# MAGIC ' + l if l else '# MAGIC' for l in ['%md'] + text.split('\n'))
    obj = xx['objective'][0][1] if xx.get('objective') else ''
    steps = xx['steps'][0][1] if xx.get('steps') else ''
    cells.append(md(f'# {title}\n\n{plain(obj)}\n\n## Steps\n\n' + '\n'.join('- ' + l.removeprefix('- ').strip() for l in awslib.lines_of(steps) if l.strip())))
    runnable = 0
    for arg, body in xx.get('cli', []):
        lang, _, cap = (arg or '').partition(' ')
        head = md(f'### {cap}') if cap else ''
        if lang == 'sql':
            cells.append((head + '\n\n# COMMAND ----------\n\n' if head else '') + '\n'.join('# MAGIC ' + l if l else '# MAGIC' for l in ['%sql'] + body.split('\n')))
            runnable += 1
        elif lang == 'python':
            chunk = []
            parts = [head] if head else []
            for l in body.split('\n'):
                if l.startswith('%'):
                    if any(x.strip() for x in chunk):
                        parts.append('\n'.join(chunk).strip('\n'))
                    chunk = []
                    parts.append('# MAGIC ' + l)
                else:
                    chunk.append(l)
            if any(x.strip() for x in chunk):
                parts.append('\n'.join(chunk).strip('\n'))
            cells.append('\n\n# COMMAND ----------\n\n'.join(parts))
            runnable += 1
        else:
            cells.append(md(f'### {cap or "Run on your own machine"}\n\n```\n{body}\n```'))
    if not runnable:
        return ''
    if xx.get('cleanup'):
        cells.append(md('## Clean up\n\n' + '\n'.join('- ' + l.removeprefix('- ').strip() for l in awslib.lines_of(xx['cleanup'][0][1]) if l.strip())))
    return '# Databricks notebook source\n' + '\n\n# COMMAND ----------\n\n'.join(cells) + '\n'


def build_labs(site, c):
    F, T = site.F, site.F.T
    k = c['key']
    labs = [x for x in site.labs if x['head'][2] == k]
    base = course_url(c, 'labs/')
    rows = [('All labs', base, None)] + [(x['head'][1], f'{base}{x["head"][0]}/', None) for x in labs]
    def badge(cls):
        return f'<span class="aw-cost aw-cost-{cls}">{F.cost[cls][0]}</span>'
    cards = ''.join(f'<a class="pr-card" href="{base}{x["head"][0]}/"><span class="lvl lvl-2">{x["head"][3]} min</span><strong>{n}. {esc(x["head"][1])}</strong>'
                    f'<span>{inline(x["x"]["objective"][0][1][:170])}</span><small>{badge(x["head"][4])} <span class="py-prog" data-keys="l:{x["head"][0]}" data-total="1"></span></small></a>'
                    for n, x in enumerate(labs, 1))
    counts = {cls: sum(1 for x in labs if x['head'][4] == cls) for cls in F.cost}
    safety = T['lab_safety']
    body = (f'<h1 class="display">Hands-on labs: {c["code"]}</h1><p class="lead">{len(labs)} labs: '
            + ', '.join(f'{n} {F.cost[cls][0].lower()}' for cls, n in counts.items() if n)
            + T['lab_lead'] + '</p>' + safety + f'<div class="pr-cards">{cards}</div>' + site.reviewed())
    desc = T['lab_desc'].format(n=len(labs), code=c['code'])
    site.frame(c, base, f'Hands-on labs: {c["name"]} · {site.ns["SITE"]}', desc, F.tab['Hands-on Labs'], body, [(c['name'], course_url(c)), ('Hands-on labs', base)],
               side=site.side(c, F.tab['Hands-on Labs'], rows, base), ld_obj=site.resource(f'{c["name"]} labs', desc, base, 'ItemList', numberOfItems=len(labs)))
    site.add(base, f'{F.srcdir}/labs', f'{c["name"]}: hands-on labs', desc, [F.brand, c['code'], 'labs'])
    for i, x in enumerate(labs):
        slug, title, _, mins, cls, tasks = x['head']
        u = f'{base}{slug}/'
        xx = x['x']
        one = lambda t: xx[t][0][1] if t in xx else ''
        steps = '<ol class="aw-steps">' + ''.join(f'<li>{inline(l.removeprefix("- "))}</li>' for l in awslib.lines_of(one('steps'))) + '</ol>'
        cli = ''.join(code(a or F.cli_lang, b, F) for a, b in xx.get('cli', []))
        perms = ''.join(code(a or T['perms_lang'], b, F) for a, b in xx.get('perms', []))
        sec = lambda h, inner, sid: f'<section id="{sid}"><h2>{h}</h2>{inner}</section>'
        level = one('level').strip()
        lvl = f'<span class="lvl lvl-{LAB_LEVELS.get(level, 2)}">{esc(level)}</span> ' if level else ''
        nb = lab_notebook(F, title, xx) if getattr(F, 'lab_notebooks', False) else ''
        if nb:
            site.ns['write'](f'{u}{slug}.py', nb)
        nb_link = (f'<p class="aw-nb"><a href="{u}{slug}.py" download>Download this lab as a notebook</a> (Databricks source format, .py): '
                   'import it with Workspace → Import → File. It holds the SQL and Python from the steps below; read each cell before you run it.</p>') if nb else ''
        body = (f'<span class="kicker">Lab {i + 1} of {len(labs)} · {c["code"]}</span><h1 class="display">{esc(title)}</h1>'
                f'<p class="aw-labmeta">{lvl}<span class="lvl lvl-2">{mins} minutes</span> {badge(cls)} ' + ''.join(f'<span class="aw-task">{esc(t)}</span>' for t in awslib.split_list(tasks)) + '</p>'
                f'<div class="py-topic aw-lab" id="lab" data-key="l:{slug}" data-url="{u}" data-title="{e(title)}">'
                + sec('Objective', f'<p>{inline(one("objective"))}</p>', 'objective') + sec('Architecture', flow(one('flow')), 'architecture')
                + sec('Prerequisites', points(one('prereq')), 'prereq')
                + (sec('Sample dataset', points(one('data')), 'data') if one('data') else '')
                + sec('Estimated cost and assumptions', f'<p class="aw-costnote"><strong>{F.cost[cls][0]}.</strong> {F.cost[cls][1]}</p>' + points(one('cost')), 'cost')
                + (sec('Required permissions', perms, 'permissions') if perms else '') + sec('Steps', nb_link + steps + cli, 'steps')
                + sec('Expected results', points(one('expect')), 'expected') + sec('Validate', points(one('validate')), 'validate')
                + sec('Troubleshooting', table_of(one('trouble')), 'troubleshooting') + sec('Clean up', points(one('cleanup'), 'aw-cleanup'), 'cleanup')
                + sec('Knowledge check', check_html(awslib.parse_check(one('check')), f'lab-{slug}'), 'check')
                + f'<div class="py-acts"><button type="button" class="py-act" data-act="done" aria-pressed="false" hidden>Mark lab as completed</button></div></div>' + site.reviewed()
                + '<nav class="py-pn" aria-label="Labs">' + (f'<a href="{base}{labs[i - 1]["head"][0]}/"><small>Previous</small>{esc(labs[i - 1]["head"][1])}</a>' if i else '<span></span>')
                + (f'<a class="is-next" href="{base}{labs[i + 1]["head"][0]}/"><small>Next</small>{esc(labs[i + 1]["head"][1])}</a>' if i + 1 < len(labs) else '') + '</nav>')
        toc = [('Objective', 'objective'), ('Architecture', 'architecture'), ('Prerequisites', 'prereq')] + ([('Sample dataset', 'data')] if one('data') else []) + [('Cost', 'cost')] + ([('Permissions', 'permissions')] if perms else []) + \
              [('Steps', 'steps'), ('Expected results', 'expected'), ('Validate', 'validate'), ('Troubleshooting', 'troubleshooting'), ('Clean up', 'cleanup'), ('Knowledge check', 'check')]
        desc = re.sub(r'[`*]', '', f'{title}: hands-on {F.brand} lab for {c["code"]}. {plain(one("objective"))}')[:300]
        site.frame(c, u, f'{title} · {c["code"]} lab · {site.ns["SITE"]}', desc, F.tab['Hands-on Labs'], body,
                   [(c['name'], course_url(c)), ('Hands-on labs', base), (title, u)], side=site.side(c, F.tab['Hands-on Labs'], rows, u), toc=toc,
                   ld_obj=site.resource(title, desc, u, 'HowTo', step=[{'@type': 'HowToStep', 'text': plain(l)} for l in awslib.lines_of(one('steps'))[:20]], totalTime=f'PT{mins}M'))
        site.add(u, f'{F.srcdir}/labs', f'{c["code"]} lab: {title}', desc, [F.brand, c['code'], 'lab'])


def build_cheats(site):
    F, T = site.F, site.F.T
    base = F.shared + 'cheat-sheets/'
    rows = [('All cheat sheets', base, None)] + [(x['title'], f'{base}{x["id"]}/', None) for x in site.cheats] + [(T['tools_name'], f'{F.shared}tools/', None)]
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
                out.append(code(arg, b, F))
        return ''.join(out)
    cards = ''.join(f'<a class="pr-card" href="{base}{x["id"]}/" data-ex="{" ".join(x["exams"])}" data-w="{e(x["title"].lower())}"><span class="lvl lvl-{3 if x["exams"] == [F.courses[1]["key"]] else 2}">'
                    f'{" + ".join(F.by_key[k]["code"] for k in x["exams"])}</span><strong>{esc(x["title"])}</strong></a>' for x in site.cheats)
    body = (f'<h1 class="display">{F.name} cheat sheets</h1><p class="lead">{len(site.cheats)} ' + T['ch_lead'] + '</p>'
            f'<div class="aw-filter rm-box"><label for="aw-cq"><strong>Find a sheet</strong></label> <input type="search" id="aw-cq" placeholder="{T["ch_ph"]}" autocomplete="off"></div>'
            f'<div class="pr-cards aw-sheets">{cards}</div><p><a class="btn btn-line" href="{F.shared}tools/">{T["tools_btn"]}</a></p>' + site.reviewed())
    desc = T['ch_desc'].format(n=len(site.cheats))
    site.frame(None, base, f'{F.name} cheat sheets · {site.ns["SITE"]}', desc, F.tab['Cheat Sheets'], body,
               [(F.name, F.shared), ('Cheat sheets', base)], side=site.side(None, F.tab['Cheat Sheets'], rows, base),
               ld_obj=site.resource(f'{F.brand} cheat sheets', desc, base, 'ItemList', numberOfItems=len(site.cheats)))
    site.add(base, f'{F.srcdir}/cheats.txt', f'{F.name} cheat sheets', desc, [F.brand, 'cheat sheet'])
    for x in site.cheats:
        u = f'{base}{x["id"]}/'
        ref = site.ref_url(x['ref'], x['exams'][0]) if x['ref'] else None
        if x['ref']:
            assert ref, (x['id'], x['ref'])
        body = (f'<span class="kicker">Cheat sheet · {" and ".join(F.by_key[k]["code"] for k in x["exams"])}</span><h1 class="display">{esc(x["title"])}</h1>'
                f'<p class="aw-print"><button type="button" class="btn btn-line" data-print>Print or save as PDF</button>'
                + (f' <a href="{ref}">Full lesson</a>' if ref else '') + '</p>'
                f'<div class="py-topic aw-sheet" id="sheet" data-key="t:cheat/{x["id"]}" data-url="{u}" data-title="{e(x["title"])}">{render(x)}<div class="py-acts">{pr.ACT_BTNS}</div></div>' + site.reviewed())
        desc = f'{x["title"]}: printable {F.name} cheat sheet for ' + ' and '.join(F.by_key[k]['code'] for k in x['exams']) + '.'
        site.frame(None, u, f'{x["title"]}: {F.brand} cheat sheet · {site.ns["SITE"]}', desc, F.tab['Cheat Sheets'], body,
                   [(F.name, F.shared), ('Cheat sheets', base), (x['title'], u)], side=site.side(None, F.tab['Cheat Sheets'], rows, u),
                   ld_obj=site.resource(x['title'], desc, u, 'TechArticle', headline=x['title']), cls='aw-printable')
        site.add(u, f'{F.srcdir}/cheats.txt', f'{F.brand} cheat sheet: {x["title"]}', desc, [F.brand, 'cheat sheet'])


def q_public(site, q, exam):
    F, T = site.F, site.F.T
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
    if q.get('tip'):
        out['tp'] = inline(q['tip'])
    if q.get('kw'):
        out['kw'] = [k.strip() for k in q['kw'].split(',') if k.strip()]
    if ref:
        out['rf'] = [site.ref_url(ref, exam), site.ref_title(ref, exam)]
    out['sv'] = [[site.svc[s]['name'], site.svc_url(s)] for s in q['svcs']]
    out['dc'] = [[u if u.startswith('http') else F.docs + u, l] for u, l in q['docs']]
    if q.get('code'):
        out['cd'] = q['code']
    return out


def explain_html(site, q, exam):
    """One HTML explanation for the quiz centre: why, why not each other option, links."""
    F, T = site.F, site.F.T
    p = q_public(site, q, exam)
    wrong = [i for i in range(len(p['o'])) if i not in p['a']]
    # options may be shuffled on screen, so name each wrong option by its text, not its letter
    x = p['y'] + '<ul class="qx-wrong">' + ''.join(f'<li><strong>Not “{p["o"][i]}”:</strong> {w}</li>' for i, w in zip(wrong, p['w'])) + '</ul>'
    if p.get('ar'):
        x += f'<p><strong>{T["arch_label"]}</strong> {p["ar"]}</p>'
    links = ([f'<a href="{p["rf"][0]}">{esc(p["rf"][1])}</a>'] if p.get('rf') else []) + [f'<a href="{u}">{esc(n)}</a>' for n, u in p['sv']] + \
            [f'<a href="{e(u)}" rel="noopener" target="_blank">{esc(l)}</a>' for u, l in p['dc']]
    if links:
        x += '<p class="qx-links">Study: ' + ' · '.join(links) + '</p>'
    return x


def bank_records(site):
    """New practice questions as quiz-bank records (quizbank.Q fields), so the quiz centre and course quizzes share them."""
    F, T = site.F, site.F.T
    import quizbank
    out = []
    for c in F.courses:
        k = c['key']
        for q in site.practice[k]:
            d = domain_of(site.syl, k, q['task'])
            lvl = F.levels[k][q['diff']]
            typ = 'multi' if q['type'] == 'multi' else ('scenario' if q.get('problem') else 'design' if 'design' in q['tags'] else 'single')
            stem = (f'<p>{inline(q["problem"])}</p>' if q.get('problem') else '') + inline(q['q'])
            r = quizbank.Q(q['id'], d['name'], lvl, typ, stem, [plain(o) for o in q['o']], q['answer'] if q['type'] == 'multi' else q['answer'][0],
                           explain_html(site, q, k), code=q['code']['body'] if q.get('code') else '', sub=', '.join(site.svc[s]['name'] for s in q['svcs'][:3]), certs=[c['cert_name']], domain=d['name'])
            r['svc'], r['task'] = q['svcs'], q['task']
            r['updated'] = F.modified_iso
            out.append(r)
    return out


def export(site):
    """Question data for the browser, fetched when a page needs it."""
    F, T = site.F, site.F.T
    files = {}
    for c in F.courses:
        k = c['key']
        data = json.dumps([q_public(site, q, k) for q in site.practice[k]], ensure_ascii=False, separators=(',', ':'))
        site.ns['write'](f'{F.data_dir}{k}-practice.json', data)
        files[f'{k}-practice'] = f'{F.data_dir}{k}-practice.json?v={hashlib.md5(data.encode()).hexdigest()[:10]}'
        for n, qs in sorted(site.mocks[k].items()):
            data = json.dumps([q_public(site, q, k) for q in qs], ensure_ascii=False, separators=(',', ':'))
            site.ns['write'](f'{F.data_dir}{k}-mock-{n}.json', data)
            files[f'{k}-mock-{n}'] = f'{F.data_dir}{k}-mock-{n}.json?v={hashlib.md5(data.encode()).hexdigest()[:10]}'
    return files


def check_mocks(site):
    F, T = site.F, site.F.T
    errs = []
    for c in F.courses:
        k = c['key']
        for n, qs in site.mocks[k].items():
            if len(qs) != c['nq']:
                errs.append(f'{k} mock {n}: {len(qs)} questions, want {c["nq"]}')
            for d in site.syl[k]['domains']:
                have = sum(1 for q in qs if q['task'].split('.')[0] == d['id'])
                want = d['weight'] * c['nq'] / 100
                if abs(have - want) > 1:
                    errs.append(f'{k} mock {n}: domain {d["id"]} has {have}, want about {want:.1f}')
            if sum(1 for q in qs if q['type'] == 'multi') < F.mock_multi:
                errs.append(f'{k} mock {n}: needs at least {F.mock_multi} multiple-response questions')
            if not F.mock_multi and any(q['type'] == 'multi' for q in qs):
                errs.append(f'{k} mock {n}: the real exam has single-answer questions only')
    return errs


def build_scenarios(site, c, files):
    F, T = site.F, site.F.T
    k = c['key']
    u = course_url(c, 'scenarios/')
    qs = site.practice[k]
    scen = [q for q in qs if q.get('problem')]
    tags = sorted({t for q in qs for t in q['tags']})
    svcs = sorted({s for q in qs for s in q['svcs']}, key=lambda s: site.svc[s]['name'].lower())
    doms = site.syl[k]['domains']
    sel = lambda name, label, opts: (f'<label>{label}<select data-f="{name}"><option value="">All</option>' + ''.join(f'<option value="{e(v)}">{esc(t)}</option>' for v, t in opts) + '</select></label>')
    filt = ('<div class="aw-sfilter rm-box">' + sel('dom', 'Domain', [(d['id'], f'{d["id"]}. {d["name"]}') for d in doms])
            + sel('svc', T['svc_word'], [(s, site.svc[s]['name']) for s in svcs]) + sel('df', 'Difficulty', [(x, x) for x in awslib.DIFF])
            + sel('tg', 'Focus', [(t, t.capitalize()) for t in tags])
            + '<label>Show<select data-f="kind"><option value="scenario">Business scenarios</option><option value="">All practice questions</option><option value="multi">Multiple response</option></select></label>'
            + '<p class="aw-count" data-count></p></div>')
    body = (f'<h1 class="display">Scenario practice: {c["code"]}</h1><p class="lead">{len(scen)} original business scenarios'
            f' and {len(qs) - len(scen)} shorter practice questions. Each scenario sets out the business problem, the requirements and the constraints. '
            + T['scen_lead'] + '</p>'
            + ('<p class="aw-note">Professional scenarios have competing requirements and several workable designs: the best answer meets every requirement with the least effort or cost.</p>' if c.get('prof') else '')
            + filt + f'<div class="aw-scen" data-src="{files[f"{k}-practice"]}" data-exam="{k}"><p class="aw-loading">Loading scenarios…</p></div>'
            + '<p class="qz-disclaimer" role="note"><strong>Unofficial.</strong> Original practice questions written by MiTechShots, not real exam questions.</p>')
    desc = f'{len(scen)} original {c["code"]} scenario questions with business requirements, constraints, answers hidden until you submit and full explanations.'
    site.frame(c, u, f'Scenario practice: {c["label"]} · {site.ns["SITE"]}', desc, F.tab['Scenario Practice'], body,
               [(c['name'], course_url(c)), ('Scenario practice', u)], ld_obj=site.resource(f'{c["code"]} scenario practice', desc, u, 'Quiz', educationalLevel=c['short']))
    site.add(u, f'{F.srcdir}/questions', f'{c["code"]} scenario practice', desc, [F.brand, c['code'], 'practice'])


def build_mocks(site, c, files):
    F, T = site.F, site.F.T
    k = c['key']
    u = course_url(c, 'mock-exams/')
    w = ', '.join(f'domain {d["id"]} {d["weight"]}%' for d in site.syl[k]['domains'])
    mocks = sorted(site.mocks[k])
    cards = ''.join(f'<article class="aw-mockcard rm-box" data-mock="{k}-{n}" data-src="{files[f"{k}-mock-{n}"]}" data-min="{c["minutes"]}"><h3>Full mock exam {n}</h3>'
                    f'<p>{len(site.mocks[k][n])} questions · {c["minutes"]} minutes' + (f' · {sum(1 for q in site.mocks[k][n] if q["type"] == "multi")} multiple-response' if F.mock_multi else '') + '</p>'
                    f'<p class="aw-mockbest" data-best>Not taken yet</p><button type="button" class="btn btn-rust" data-start>Start mock {n}</button></article>' for n in mocks)
    body = (f'<h1 class="display">Mock exams: {c["code"]}</h1><p class="lead">' + c['mock_lead'].format(w=w) + '</p>'
            '<div class="aw-mockrules rm-box"><h2>How the mock works</h2><ul><li>A countdown timer; the exam submits itself when time runs out.</li>'
            '<li>Move freely with the question navigator, flag questions for review and see which are answered.</li>'
            + ('<li>Multiple-response questions say how many to choose, and you can only select that many.</li>' if F.mock_multi else '')
            + '<li>No explanations during the exam. Afterwards: your score, results by domain, time per question, every explanation and revision links.</li>'
            '<li>Your progress is saved in this browser, so you can close the tab and resume.</li></ul>'
            f'<p><strong>About the score:</strong> {c["score_note"]}</p></div>'
            f'<div class="aw-mocks">{cards}</div><div class="aw-mockapp" hidden></div>'
            f'<section id="mini"><h2>Mini mocks</h2><p>The original 20-question mini mock and timed domain quizzes are on the <a href="{course_url(c, "quizzes/")}#quiz-modes">Quizzes</a> page '
            f'(they draw from the practice questions, never from these full mocks).</p></section>'
            '<p class="qz-disclaimer" role="note"><strong>Unofficial.</strong> Original questions written by MiTechShots, not real exam questions.</p>')
    desc = f'Free full-length {c["code"]} mock exams: {c["nq"]} original questions, {c["minutes"]} minutes, official domain weighting, review screen and domain results.'
    site.frame(c, u, f'{c["code"]} mock exams: full-length, timed · {site.ns["SITE"]}', desc, F.tab['Mock Exams'], body,
               [(c['name'], course_url(c)), ('Mock exams', u)], ld_obj=site.resource(f'{c["code"]} mock exams', desc, u, 'Quiz', educationalLevel=c['short']))
    site.add(u, f'{F.srcdir}/mocks', f'{c["code"]} full-length mock exams', desc, [F.brand, c['code'], 'mock exam'])


def build_progress(site, c, files):
    F, T = site.F, site.F.T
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
            f'<li>Domains are weighted like the exam. It is an internal learning estimate to guide revision: it does not predict an {F.brand} score or a pass.</li></ul></section>')
    desc = f'Your {c["code"]} progress: course completion, domain progress, quiz accuracy, mock results, weak areas, streak and what to revise next.'
    site.frame(c, u, f'My progress: {c["name"]} · {site.ns["SITE"]}', desc, F.tab['My Progress'], body, [(c['name'], course_url(c)), ('My progress', u)],
               robots='<meta name="robots" content="noindex">\n')


def overview_panel(site, c):
    """Course dashboard shown at the top of certifications/<slug>/ (build_certs.py places it)."""
    F, T = site.F, site.F.T
    st = stats(site, c)
    k = c['key']
    firsts = [site.lesson_url[f'{k}:{s["slug"]}'] for d in site.syl[k]['domains'] for s in site.lessons[k] if str(s['domain']) == d['id']]
    first = firsts[0] if firsts else course_url(c, 'learn/')
    facts = c['facts'] + [('Domains', str(st['domains']))]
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
            f'<a class="btn btn-line" href="{F.shared}cheat-sheets/{F.last_day[k]}/">Quick revision</a>'
            f'<a class="btn btn-line" href="{course_url(c, "progress/")}">Exam readiness</a></p>'
            f'<p class="aw-cguide"><a href="{site.syl[k]["guide"]}" rel="noopener" target="_blank">Official {F.brand} exam guide</a> · '
            f'<a href="{c["official"]}" rel="noopener" target="_blank">Official exam page</a> · Exam details checked {F.checked}.</p></section>')


def prepare(ns, F, legacy):
    """Read and check all content and write the question data (before the quiz bank and certification pages are built)."""
    site = Site(ns, F)
    site.legacy = legacy
    site.gaps = {}
    site.files = export(site)
    site.STATS = {c['key']: stats(site, c) for c in F.courses}
    site.course_slugs = {c['slug'] for c in F.courses}
    site.cert_pages = lambda ex, P, qcfg, page: cert_pages(site, ex, P, qcfg, page)
    write_assets(site)
    return site


def build_common(site):
    """Pages every family has. The family module adds its own (hub, patterns or code reference, tools)."""
    F = site.F
    errs = check_mocks(site)
    if errs:
        raise SystemExit(f'{F.brand} mock errors:\n  ' + '\n  '.join(errs))
    files = site.files
    build_services(site)
    build_compare(site)
    build_cheats(site)
    for c in F.courses:
        build_learn(site, c)
        build_labs(site, c)
        build_scenarios(site, c, files)
        build_mocks(site, c, files)
        build_progress(site, c, files)


# ====================================================================== course home, study plan and quizzes (parts from build_certs.py)
HASH_MOVES = {'plan': 'study-plan/#plan', 'plan-today': 'study-plan/#plan-today', 'goal': 'study-plan/#goal', 'practice': 'quizzes/#quiz',
              'mock': 'quizzes/#quiz', 'wrong': 'quizzes/#quiz', 'bookmarks': 'quizzes/#quiz', 'quiz': 'quizzes/#quiz'}


def planner_spec(site, c):
    """Everything the personal study planner needs: lessons in exam order with an estimated time, by domain."""
    F, T = site.F, site.F.T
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
            'labs': course_url(c, 'labs/'), 'cheat': f'{F.shared}cheat-sheets/{F.last_day[k]}/',
            'mocks': sorted(site.mocks[k]), 'minutes': c['minutes'], 'accel': bool(c.get('accel'))}


def cert_pages(site, ex, P, qcfg, page):
    """Build certifications/<slug>/ (Overview), study-plan/ and quizzes/ from build_certs.py's sections. Returns [(path, src)]."""
    F, T = site.F, site.F.T
    c = next(x for x in F.courses if x['slug'] == ex['slug'])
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
    body = (f'<span class="kicker">Unofficial certification course · {c["code"]}</span><h1 class="display">{esc(c["full"])}' + c['code_sfx'] + '</h1>'
            f'<p class="lead">{esc(ex["intro"])}</p>' + overview_panel(site, c) + (F.cert_extra(site, c) if hasattr(F, 'cert_extra') else '') + P['ready'] + disc + glance + P['check'] + P['flash'] + P['rev']
            + P['notes'] + P['day'] + P['rel'] + site.reviewed())
    toc = [('Course dashboard', 'aw-course'), ('Readiness', 'readiness'), ('At a glance', 'glance'), ('Domains and topic checklist', 'checklist'),
           ('Flashcards', 'flashcards'), ('Revision notes', 'revision'), ('My notes', 'notes'), ('Exam-day checklist', 'exam-day')]
    body = body.replace('<section class="aw-course rm-box"', '<section class="aw-course rm-box" id="aw-course"', 1)
    desc = (f'Free, unofficial {c["full"]}{c["code_sfx"]} course: {st["topics"]} lessons on every exam domain, {st["practice"]} practice questions, '
            f'{st["mocks"]} full-length mock exams, labs, study plans and a readiness estimate.')
    site.frame(c, page, f'{c["label"]} free course and study plan · {site.ns["SITE"]}', desc, F.tab['Overview'], body,
               [(c['name'], page)], side=site.side(c, F.tab['Overview'], side_rows, page, title='This page'), toc=toc,
               ld_obj=site.resource(f'{c["full"]}{c["code_sfx"]} course', desc, page, 'Course', provider=site.ns['ORG'],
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
    site.frame(c, u, f'{c["code"]} study plan: 15 to 90 days · {site.ns["SITE"]}', desc, F.tab['Study Plan'], body,
               [(c['name'], page), ('Study plan', u)], side=site.side(c, F.tab['Study Plan'], rows, u, title='Study plan'),
               toc=[('My study plan', 'planner'), ('Daily goal', 'goal'), ('Fixed plans', 'plan')],
               ld_obj=site.resource(f'{c["code"]} study plan', desc, u, 'LearningResource', learningResourceType='Study plan'))
    site.add(u, F.builder, f'{c["code"]} study plan', desc, [F.brand, c['code'], 'study plan'])
    # ---------------------------------------------------------------- quizzes
    u = page + 'quizzes/'
    import build_quizzes
    cfg = dict(qcfg, modes=True, svcNames={s['id']: s['name'] for s in site.services}, **getattr(F, 'quiz_cfg', {}),
               domains=[[d['id'], d['name'], d['weight']] for d in site.syl[k]['domains']], name=c['code'])
    bank = [q for q in site.ns['QBANK'] if c['cert_name'] in q['certs']]
    topics = [(d['name'], sum(1 for q in bank if q['domain'] == d['name'])) for d in site.syl[k]['domains']]
    app = build_quizzes.app_html(cfg, len(bank), topics, site.ns['icon'])
    fixed = re.search(r'<p class="cx-fixed">.*?</p>', P['practice'], re.S)
    body = (f'<h1 class="display">Quizzes: {c["code"]}</h1><p class="lead">{len(bank)} original questions tagged with the {c["code"]} domains, task statements and services. '
            'Pick a mode: a five-question quick quiz, one service, one domain, scenarios, your weak areas, questions you got wrong, your bookmarks, the daily challenge, '
            'a timed quiz, a diagnostic test or the 20-question mini mock. ' + T['quiz_multi']
            + 'Your progress saves as you go, so you can leave and resume.</p>'
            + holder + app + (fixed.group(0) if fixed else '')
            + f'<p class="aw-note">Full-length timed exams ({c["nq"]} questions, {c["minutes"]} minutes) are on <a href="{course_url(c, "mock-exams/")}">Mock exams</a>.</p>'
            + disc + site.reviewed())
    rows = [('Quiz modes', f'{u}#quiz-modes', None), ('Build your own quiz', f'{u}#quiz', None)]
    desc = f'Free {c["code"]} practice quizzes: {len(bank)} original questions with explanations, by service, domain and scenario, with timed and diagnostic modes.'
    site.frame(c, u, f'{c["code"]} practice quizzes with explanations · {site.ns["SITE"]}', desc, F.tab['Quizzes'], body,
               [(c['name'], page), ('Quizzes', u)], side=site.side(c, F.tab['Quizzes'], rows, u, title='Quizzes'),
               ld_obj=site.resource(f'{c["code"]} practice quizzes', desc, u, 'Quiz', educationalLevel=c['short']), cls='aw-quizpage')
    site.add(u, F.builder, f'{c["code"]} practice quizzes', desc, [F.brand, c['code'], 'quiz'])
    return out


def write_assets(site):
    """The family's css and js and the search index (before any page is framed, so the version hash is known).
    F.assets: [(source file under tools/, served path)]; the shared engine aws.css/aws.js is always first."""
    F, T = site.F, site.F.T
    ns = site.ns
    srcs = [(a, open(os.path.join(HERE, a), encoding='utf-8').read()) for a, _ in F.assets]
    files = site.files
    index = ([{'t': plain(t['title']), 'k': f'{c["code"]} · {s["short"]}', 'u': f'{site.lesson_url[c["key"] + ":" + s["slug"]]}#{t["id"]}', 'w': ' '.join(t['svcs'])}
              for c in F.courses for s in site.lessons[c['key']] for t in s['topics']]
             + [{'t': s['name'], 'k': T['svc_kind'] + ' · ' + s['cat'], 'u': site.svc_url(s['id']), 'w': s['x']['keywords'][0][1] if s['x'].get('keywords') else ''} for s in site.services]
             + [{'t': x['head'][1], 'k': 'Comparison', 'u': site.ref_url('compare:' + x['head'][0], F.courses[0]['key']), 'w': ''} for x in site.compares]
             + [{'t': x['head'][1], 'k': 'Architecture pattern', 'u': f'{F.shared}patterns/{x["head"][0]}/', 'w': ''} for x in site.patterns]
             + F.index_extra(site)
             + [{'t': x['head'][1], 'k': f'{F.by_key[x["head"][2]]["code"]} lab', 'u': course_url(F.by_key[x['head'][2]], f'labs/{x["head"][0]}/'), 'w': ''} for x in site.labs]
             + [{'t': x['title'], 'k': 'Cheat sheet', 'u': f'{F.shared}cheat-sheets/{x["id"]}/', 'w': ''} for x in site.cheats]
             + [{'t': f'“{x["head"][1]}”', 'k': T['dec_kind'], 'u': f'{F.shared}{F.decoder_path}#{x["head"][0]}', 'w': ''} for x in site.decoder]
             + [{'t': f'{c["code"]} {n}', 'k': c['name'], 'u': course_url(c, p), 'w': ''} for c in F.courses
                for n, p in (('study plan', 'study-plan/'), ('quizzes', 'quizzes/'), ('scenario practice', 'scenarios/'), ('mock exams', 'mock-exams/'),
                             ('hands-on labs', 'labs/'), ('learn by domain', 'learn/'))])
    idx = json.dumps(index, ensure_ascii=False, separators=(',', ':'))
    site.v = hashlib.md5((''.join(t for _, t in srcs) + idx + json.dumps(files)).encode('utf-8')).hexdigest()[:10]
    ns['write'](F.index, idx)
    for (_, served), (_, text) in zip(F.assets, srcs):
        ns['write'](served, text)
    import design_system
    site.tools = design_system.toolbar(f'{F.index}?v={site.v}', T['search_title'], T['search_ph'])
