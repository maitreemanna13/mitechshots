"""The learning layout for every page that has a breadcrumb: section tabs, toolbar, topic list, "on this page".

build_site.write() sends each page through frame(). A page keeps its own content; this module only adds the shared frame, so the
builders (questions, practice, roadmaps, certifications, quizzes, challenges, courses, tech shots) do not repeat it.
Study guides and the Python reference build the same frame themselves (build_guides.py, build_pyref.py).
"""
import html, re
import design_system as ds

NS = {}              # the build_site globals
COURSE = {}          # filled in by build_courses: prefix, modules, chapters
SKIP = ('index.html', 'python/', 'promote/', 'admin/', 'privacy/', 'my-learning.html', '404.html', 'Reference Docs Index.html')
plain = lambda x: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<(svg|small)\b.*?</\1>|<[^>]+>', '', x, flags=re.S))).strip()
esc = lambda x: html.escape(html.unescape(x), quote=False)

SQL = [('Question bank', 'questions/sql/'), ('SQL exercises', 'practice/sql-exercises/'), ('Fundamentals quiz', 'practice/sql-fundamentals-quiz/'),
       ('SQL quiz', 'quizzes/sql/'), ('SQL guide', 'SQL%20Interview%20Questions%20Reference.html')]
PRACTICE = [('All practice', 'practice/'), ('SQL exercises', 'practice/sql-exercises/'), ('Python exercises', 'practice/python/exercises/'),
            ('Cluster sizing', 'practice/spark-cluster-sizing/'), ('Quiz centre', 'quizzes/'), ('Daily challenge', 'challenges/')]
DAILY = [('Daily challenge', 'challenges/'), ('Daily Tech Shots', 'daily-tech-shots/'), ('Quiz centre', 'quizzes/')]

# ---------------------------------------------------------------- Python practice: one home, one tab row, one way back
PY_HOME = 'practice/python/'
PY_PAGES = re.compile(r'practice/python/|python/practice/|quizzes/python/')   # every page that gets the Python practice tabs
PY_GUIDES = [('Python', 'Python%20Reference.html'), ('Python for Data Engineers', 'Python%20for%20Data%20Engineers%20Reference.html')]

def _python():
    import build_practice
    short = {'python-fundamentals': 'Fundamentals', 'python-oop-advanced': 'OOP and advanced', 'python-for-data-engineers': 'For data engineers', 'numpy-pandas': 'NumPy and pandas'}
    return ([('Overview', PY_HOME), ('Question bank', 'python/practice/'), ('Exercises', 'practice/python/exercises/')]
            + [(short.get(z['slug'], esc(z['title'])), build_practice.quiz_url(z)) for z in NS['PYTHON_SETS']] + [('Quiz', 'quizzes/python/')])

python_tabs = _python

def python_back():
    """'Back to the ... guide' above the Python practice tabs. It goes to the guide page the reader came from (remembered for the visit),
    or to the Python guide when there is none."""
    name, href = PY_GUIDES[0]
    return ('<p class="pf-back"><a href="' + href + '" id="pf-back"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M19 12H5"/><path d="M11 6l-6 6 6 6"/></svg>'
            f'<span>Back to the {name} guide</span></a></p>'
            '<script>(function () { var K = "mt_py_guide", a = document.getElementById("pf-back"), u, s;'
            ' try { u = new URL(document.referrer); } catch (e) {}'
            ' if (u && u.origin === location.origin && /^\\/(Python(%20| )(for(%20| )Data(%20| )Engineers(%20| ))?Reference(\\.html)?|python\\/(?!practice\\/)[^\\/]+\\/)$/.test(u.pathname))'
            ' try { sessionStorage.setItem(K, u.pathname + u.hash); } catch (e) {}'
            ' try { s = sessionStorage.getItem(K); } catch (e) {}'
            ' if (!s) return; a.href = s;'
            ' a.lastChild.textContent = "Back to the " + (/^\\/Python(%20| )Reference/.test(s) ? "Python" : "Python for Data Engineers") + " guide";'
            ' })();</script>')

def _certs():
    import build_practice
    return ([('All exams', 'certifications/')] + [(esc(e['short']), f'certifications/{e["slug"]}/') for e in NS['CERT_EXAMS']]
            + [(esc(z['title']).split(':')[0] + ' practice', build_practice.quiz_url(z)) for z in NS['ASSOC_CERT_SETS']])

def _quizzes():
    import quizbank
    return [('Quiz centre', 'quizzes/')] + [(esc(t['name']), f'quizzes/{t["slug"]}/') for t in quizbank.TECHS] + [('Mixed', 'quizzes/mixed/')]

def _course():
    c = COURSE['prefix']
    return [('Course overview', c), ('Learning paths', c + 'learning-paths/'), ('Practice questions', c + 'practice/'), ('Projects', c + 'projects/'), ('My progress', c + 'progress/')]

def tabs_for(page):
    for start, items in (('questions/sql/', SQL), ('practice/sql', SQL), ('practice/python/', _python), ('quizzes/python/', _python), ('practice/certification/', _certs), ('practice/', PRACTICE),
                         ('certifications/', _certs), ('quizzes/', _quizzes), ('challenges/', DAILY), ('daily-tech-shots/', DAILY),
                         (COURSE.get('prefix', '\0'), _course)):
        if page.startswith(start):
            return items() if callable(items) else items
    return []

def current(page, items):
    """Index of the tab this page belongs to: the longest address the page starts with."""
    best = max((len(u), -i) for i, (_, u) in enumerate(items + [('', '')]) if page.startswith(u))
    return -best[1] if best[0] else -1

# ---------------------------------------------------------------- topic list on the left
def _grouped(rows):
    """[(group, title, address)] -> [(group, [(title, address)])] in order of first appearance"""
    out = {}
    for g, t, u in rows:
        out.setdefault(g, []).append((t, u))
    return list(out.items())

def side_for(page):
    """(heading, [(group, [(title, address)])]) or None. Pages that list the same things in the text get no side list."""
    import build_practice
    if re.fullmatch(r'questions/sql/[^/]+/', page):
        return 'SQL questions', _grouped((q['topic'], plain(q['q']), f'questions/sql/{q["slug"]}/') for q in NS['SQL_QUESTIONS'])
    if re.fullmatch(r'practice/sql-exercises/[^/]+/', page):
        return 'SQL exercises', _grouped((e['topic'], plain(e['title']), build_practice.ex_url(e)) for e in NS['SQL_EXERCISES'])
    if re.fullmatch(r'practice/python/exercises/[^/]+/', page):
        return 'Python exercises', _grouped((e['topic'], plain(e['title']), build_practice.pyex_url(e)) for e in NS['PY_EXERCISES'])
    if COURSE and page.startswith(COURSE['prefix']):
        rest = page[len(COURSE['prefix']):].strip('/').split('/')
        if rest[0] in COURSE['chapters']:
            if len(rest) == 2:
                title, url, rows = COURSE['chapters'][rest[0]]
                return title, [('Chapters', rows)]
            return 'Modules', COURSE['modules']
    return None

def side_html(page, heading, groups):
    total, n, out = sum(len(r) for _, r in groups), 0, ''
    for g, rows in groups:
        items = ''
        for t, u in rows:
            n += 1
            items += f'<li><a href="{u}"{" aria-current=page" if u == page else ""}><span>{n}</span> {esc(t)}</a></li>'
        out += f'<h2>{esc(g)}</h2><ol>{items}</ol>'
    return side_box(heading, out)

def side_box(heading, inner):
    return ('<nav class="py-side" id="py-side" aria-label="' + html.escape(html.unescape(heading)) + '"><button type="button" class="py-sideclose" aria-label="Close the topic list">×</button>'
            f'<p class="pf-sh">{esc(heading)}</p>{inner}</nav>')

def course_side():
    """Course page: the modules, each with its chapters, so that the filter also finds a chapter."""
    c, n, out = COURSE['prefix'], 0, ''
    for sec, rows in COURSE['outline']:
        out += f'<h2>{esc(sec)}</h2><ol>'
        for mid, t, chs, *where in rows:                            # where: the module's address, if not an anchor here
            n += 1
            subs = ''.join(f'<li>{f"""<a href="{u}">{esc(x)}</a>""" if u else f"<span>{esc(x)}</span>"}</li>' for x, u in chs)
            href = where[0] if where else f'{c}#{mid}'
            out += (f'<li data-ch="{mid}"><a href="{href}"><span>{n}</span> {esc(t)}</a><button type="button" class="sd-more" aria-expanded="false" '
                    f'aria-label="Chapters of {html.escape(html.unescape(t))}" hidden></button><ul>{subs}</ul></li>')
        out += '</ol>'
    return side_box('Modules', '<input type="search" class="sd-filter" placeholder="Filter modules and chapters" aria-label="Filter the modules and chapters" hidden>'
                    '<p class="sd-none" role="status" hidden>No matching module</p>' + out)

# ---------------------------------------------------------------- "on this page"
def headings(page, body):
    """Gives every h2 an id and returns (body, [(title, address)])."""
    seen, rows, out, pos = set(re.findall(r' id="([^"]+)"', body)), [], [], 0
    for m in re.finditer(r'(<section[^>]*? id="([^"]+)"[^>]*>\s*)?<h2([^>]*)>(.*?)</h2>', body, re.S):
        own = re.search(r' id="([^"]+)"', m.group(3))
        hid, title = (own.group(1) if own else m.group(2)), plain(m.group(4))
        out.append(body[pos:m.start()])
        if hid:
            out.append(m.group(0))
        else:
            base = hid = re.sub(r'[^a-z0-9]+', '-', title.lower()).strip('-')[:50] or 'section'
            k = 2
            while hid in seen:
                hid, k = f'{base}-{k}', k + 1
            seen.add(hid)
            out.append(f'{m.group(1) or ""}<h2 id="{hid}"{m.group(3)}>{m.group(4)}</h2>')
        pos = m.end()
        if title:
            rows.append((esc(title), f'{page}#{hid}'))
    return ''.join(out) + body[pos:], rows

TOC = re.compile(r'questions/sql/[^/]+/|roadmaps/[^/]+/|certifications/[^/]+/|courses/.+/|practice/spark-cluster-sizing/')

def frame(name, doc):
    """The finished page with the shared frame, or the page as it is when it has no breadcrumb."""
    if not name.endswith('.html') or name.startswith(SKIP):
        return doc
    m = re.search(r'<main id="main"( class="([^"]*)")?>\s*<div class="container([^"]*)">\s*<nav class="crumbs"[^>]*>(.*?)</nav>', doc, re.S)
    if not m or 'py' in (m.group(2) or '').split():              # no breadcrumb, or it has the frame already
        return doc
    page = name[:-len('index.html')] if name.endswith('/index.html') else name
    end = doc.index('</main>', m.end())
    close = doc.rindex('</div>', 0, end)
    body, after = doc[m.end():close], doc[close:]
    h1 = re.search(r'<h1[^>]*>(.*?)</h1>', body, re.S)
    path = [(n, u) for u, n in re.findall(r'<a href="([^"]*)"[^>]*>(.*?)</a>', m.group(4), re.S) if u != page]
    path.append((esc(plain(h1.group(1))) if h1 else '', page))
    tabs = tabs_for(page)
    landing = COURSE and page == COURSE['prefix']
    side = course_side() if landing else None
    if not side:
        s = side_for(page)
        side = side_html(page, *s) if s else ''
    toc, box = '', ''
    if TOC.fullmatch(page):
        body, rows = headings(page, body)
        if len(rows) >= 3:
            toc = '<aside class="py-toc" aria-label="On this page"><h2>On this page</h2><ul>' + ''.join(f'<li><a href="{u}">{t}</a></li>' for t, u in rows) + '</ul></aside>'
            box = '' if 'class="cr-map"' in body else ds.toc_box(rows)   # course chapters show their sections as cards instead
    if box:                                                        # under the title block: before the first h2 or its box
        first = re.search(r'<(?:section|div|details)\b[^>]*>\s*(?:<div[^>]*>\s*)*(?:<span class="kicker">[^<]*</span>\s*)?<h2|<h2', body)
        body = body[:first.start()] + box + '\n' + body[first.start():]
    extra = m.group(3)
    width = ' pf-read' if 'qa-wrap' in extra and 'pr-wrap' not in extra else ''
    family = re.match(r'[^/]+/(?:(?:sql|python|data-architecture)[^/]*/)?', page)
    bar = ds.toolbar(near=family.group(0) if family else '', topics=bool(side))
    grid = 'py-grid' + (' has-side' if side else '') + (' has-toc' if toc else '')
    new = (f'<main id="main" class="{((m.group(2) or "") + " py pf").strip()}">\n  <div class="container">\n    {ds.crumbs(path)}\n    '
           f'{python_back() if PY_PAGES.match(page) else ""}{ds.tabs(tabs, "Section pages", current(page, tabs)) if tabs else ""}\n    {bar}\n    <div class="{grid}">{side}<div class="pf-body{width}">\n{body}\n    </div>{toc}</div>\n  ')
    doc = doc[:m.start()] + new + after
    def body_tag(b):
        return b.group(0).replace(' class="', ' class="py-page ', 1) if ' class="' in b.group(0) else b.group(0)[:-1] + ' class="py-page">'
    return re.sub(r'<body\b[^>]*>', body_tag, doc, count=1)
