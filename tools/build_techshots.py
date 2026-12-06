"""Daily Tech Shot pages: the data file, the archive (daily-tech-shots/), one page per day and one per original post.

Content and schedule live in tools/techshots.py. Every scheduled day up to HORIZON_DAYS ahead is written at build time;
the browser shows the newest entry whose publish time (Asia/Kolkata) has passed, so new days appear on their own without
a rebuild. Pages that are not yet published at build time are left out of the sitemap, the archive and every list.
"""
import datetime
import hashlib
import html
import json
import os
import re

import quizbank
import share
import techshots as TS

HUB = TS.HUB
# one name per technology for the filters (quiz bank slugs, insight and challenge topics)
TECH = {'sql': 'SQL', 'python': 'Python', 'pyspark': 'Spark', 'databricks': 'Databricks', 'aws': 'AWS',
        'kafka': 'Kafka & streaming', 'airflow': 'Airflow & orchestration', 'data-architecture': 'Data architecture',
        'generative-ai': 'Generative AI',
        'Apache Spark': 'Spark', 'PySpark': 'Spark', 'Streaming': 'Kafka & streaming', 'Kafka': 'Kafka & streaming',
        'Orchestration': 'Airflow & orchestration', 'Data Architecture': 'Data architecture', 'System Design': 'Data architecture',
        'Open table formats': 'Lakehouse & table formats'}
LEVEL = {'Easy': 'Beginner', 'Medium': 'Intermediate', 'Hard': 'Advanced'}
TYPE = {'question': 'Question of the Day', 'insight': 'Insight', 'post': 'Article', 'challenge': 'Challenge'}


def tech_name(t):
    return TECH.get(t, t)


def now_ist():
    """Current time in the publishing time zone. MT_NOW=YYYY-MM-DDTHH:MM overrides it, for testing scheduled publishing."""
    o = os.environ.get('MT_NOW')
    if o:
        return datetime.datetime.fromisoformat(o)
    h, m = map(int, TS.TZ_OFFSET[1:].split(':'))
    sign = -1 if TS.TZ_OFFSET[0] == '-' else 1
    return (datetime.datetime.now(datetime.timezone.utc) + sign * datetime.timedelta(hours=h, minutes=m)).replace(tzinfo=None)


def long_date(d):
    d = datetime.date.fromisoformat(d)
    return f'{d:%A}, {d.day} {d:%B %Y}'


def short_date(d):
    d = datetime.date.fromisoformat(d)
    return f'{d.day} {d:%b %Y}'


def plain(h):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h or ''))).strip()


def clip(s, n):
    return s if len(s) <= n else s[:n - 1].rsplit(' ', 1)[0] + '…'


def build(ns, qbank, sections, guide_titles, challenges, ch_url):
    head, header, footer, ld, breadcrumb_ld = ns['head'], ns['header'], ns['footer'], ns['ld'], ns['breadcrumb_ld']
    SITE, BASE_URL, write, url, icon, ROOT = ns['SITE'], ns['BASE_URL'], ns['write'], ns['url'], ns['icon'], ns['ROOT']
    esc = html.escape
    now = now_ist()
    stamp = now.strftime('%Y-%m-%d %H:%M')
    today = now.date()
    bank = {q['id']: q for q in qbank}
    notes = dict(TS.QUESTIONS)
    insights = {i['id']: i for i in TS.INSIGHTS}
    chal = {c['slug']: c for c in challenges}
    plan = TS.days(today, qbank, challenges)

    # ------------------------------------------------------------------ checks
    errs = [f'unknown question {q}' for q in notes if q not in bank]
    for i in TS.INSIGHTS:
        f, a = i['link'].split('#', 1)
        if (f, a) not in sections:
            errs.append(f'insight {i["id"]}: no section {i["link"]}')
    for slug, p in TS.POSTS.items():
        for _, link in p['refs']:
            f, _, a = link.partition('#')
            if (a and (f, a) not in sections) or f not in guide_titles:
                errs.append(f'post {slug}: unknown link {link}')
    for e in TS.SCHEDULE:
        if 'q' in e and e['q'] not in bank:
            errs.append(f'schedule {e["date"]}: unknown question {e["q"]}')
    for e in plan:
        k = e['insight']
        if not (k in insights or (k.startswith('post:') and k[5:] in TS.POSTS) or (k.startswith('challenge:') and k[10:] in chal)):
            errs.append(f'{e["date"]}: unknown insight {k}')
    if errs:
        raise SystemExit('Tech Shot errors:\n  ' + '\n  '.join(errs))

    def is_pub(e):
        return f'{e["date"]} {e["time"]}' <= stamp

    # ------------------------------------------------------------------ reading time of a guide section
    _guide_text = {}

    def section_minutes(f, a):
        if f not in _guide_text:
            with open(os.path.join(ROOT, f), encoding='utf-8') as fh:
                _guide_text[f] = fh.read()
        t = _guide_text[f]
        m = re.search(r'<h([23]) id="' + re.escape(a) + r'"', t)
        if not m:
            return 3
        rest = t[m.start():]
        nxt = re.search(r'<h2 id=', rest[10:]) if m.group(1) == '2' else re.search(r'<h[23] id=', rest[10:])
        chunk = rest[:nxt.start() + 10] if nxt else rest[:20000]
        return max(1, round(len(plain(re.sub(r'<(style|script)[^>]*>.*?</\1>', ' ', chunk, flags=re.S)).split()) / 200))

    def og(page):
        return f'{share.OG_DIR}/{share.key_for(page)}.png'

    post_first = {}
    for e in plan:
        if e['insight'].startswith('post:'):
            post_first.setdefault(e['insight'][5:], e['date'])

    def post_minutes(p):
        return max(1, round(len(plain(p['body']).split()) / 200))

    def insight(k):
        if k in insights:
            i = insights[k]
            f, a = i['link'].split('#', 1)
            return {'type': 'insight', 'id': k, 'title': i['title'], 'tech': tech_name(i['tech']), 'desc': i['desc'],
                    'u': f'{url(f)}#{a}', 'img': og(url(f)), 'min': section_minutes(f, a), 'lv': '',
                    'from': html.unescape(guide_titles.get(f, f))}
        if k.startswith('post:'):
            s = k[5:]
            p = TS.POSTS[s]
            return {'type': 'post', 'id': s, 'title': p['title'], 'tech': tech_name(p['tech']), 'desc': p['desc'],
                    'u': f'{HUB}{s}/', 'img': og(f'{HUB}{s}/'), 'min': post_minutes(p), 'lv': p['level'], 'from': 'Tech Shot article'}
        c = chal[k[10:]]
        return {'type': 'challenge', 'id': c['slug'], 'title': c['title'], 'tech': tech_name(c['topic']),
                'desc': clip(plain(c['prompt']), 170), 'u': ch_url(c), 'img': og(ch_url(c)), 'min': 3,
                'lv': LEVEL.get(c['level'], c['level']), 'from': 'Production challenge'}

    def question(qid):
        p = quizbank.public(bank[qid], guide_titles, sections)
        return {'id': p['id'], 'tk': p['tech'], 'tech': tech_name(p['tech']), 'topic': p['topic'], 'level': p['level'], 'type': p['type'],
                'q': p['q'], 'o': p['o'], 'a': p['a'], 'x': p['x'], 'code': p['code'], 'mono': p['mono'], 'art': p['art'],
                'secs': p['secs'], 'pn': notes.get(qid, '')}

    entries = []
    for e in plan:
        entries.append({'d': e['date'], 't': e['time'], 'st': e['status'], 'u': f'{HUB}{e["date"]}/', 'img': og(f'{HUB}{e["date"]}/'),
                        'q': question(e['q']), 'i': insight(e['insight'])})
    live = [x for x in entries if x['st'] != 'archived']
    pub = [x for x, e in zip(entries, plan) if is_pub(e) and x['st'] != 'archived']
    pub_dates = {x['d'] for x in pub}
    cur = pub[-1] if pub else None

    # a small index (for the home page, the carousel and the archive) and one file per day with the full question
    def summary(x):
        q = x['q']
        return dict({k: x[k] for k in ('d', 't', 'st', 'u', 'img', 'i')},
                    q={'id': q['id'], 'tk': q['tk'], 'tech': q['tech'], 'topic': q['topic'], 'level': q['level'], 'q': clip(plain(q['q']), 220)})
    raw = json.dumps({'tz': TS.TZ, 'hub': HUB, 'items': [summary(x) for x in live]}, ensure_ascii=False, separators=(',', ':'))
    day_files = {x['d']: json.dumps(x, ensure_ascii=False, separators=(',', ':')) for x in live}
    ver = hashlib.md5((raw + ''.join(day_files.values())).encode('utf-8')).hexdigest()[:10]
    write('assets/techshots.json', raw)
    os.makedirs(os.path.join(ROOT, 'assets', 'techshots'), exist_ok=True)
    for d, txt in day_files.items():
        write(f'assets/techshots/{d}.json', txt)
    for f in os.listdir(os.path.join(ROOT, 'assets', 'techshots')):
        if f.endswith('.json') and f[:-5] not in day_files:
            os.remove(os.path.join(ROOT, 'assets', 'techshots', f))
    data_src = f'assets/techshots.json?v={ver}'

    # ------------------------------------------------------------------ shared static renderers (site JS renders the same markup)
    def secs_label(s):
        return 'About 1 minute' if s <= 75 else f'About {round(s / 60)} minutes'

    def q_card(x, label, nojs=True):
        q = x['q']
        multi = q['type'] == 'multi'
        opts = ''.join(f'<label class="qc-opt{" qc-mono" if q["mono"] else ""}"><input type="{"checkbox" if multi else "radio"}" '
                       f'name="ts-o-{x["d"]}" value="{i}"><span>{esc(o)}</span></label>' for i, o in enumerate(q['o']))
        answer = '; '.join(esc(q['o'][a]) for a in q['a'])
        reveal = (f'<details class="ts-nojs"><summary>Show the answer</summary><p><strong>Answer:</strong> {answer}</p>{q["x"]}'
                  + (f'<p><strong>In production:</strong> {esc(q["pn"])}</p>' if q['pn'] else '') + '</details>') if nojs else ''
        return (f'<article class="ts-card ts-q" data-d="{x["d"]}" aria-labelledby="ts-qt-{x["d"]}">'
                f'<p class="ts-kick"><span class="ts-label">Question of the Day</span><span class="ts-when">{esc(label)}</span></p>'
                f'<p class="ts-chips"><span class="chip">{esc(q["tech"])}</span><span class="chip ts-lv">{q["level"]}</span>'
                f'<span class="chip">{quizbank.TYPES.get(q["type"], q["type"])}</span><span class="chip">{secs_label(q["secs"])}</span></p>'
                f'<h3 class="ts-qtext" id="ts-qt-{x["d"]}">{q["q"]}</h3>'
                + (f'<pre class="qc-code"><code>{esc(q["code"])}</code></pre>' if q['code'] else '')
                + ('<p class="qc-hint">Select all that apply.</p>' if multi else '')
                + f'<fieldset class="qc-opts" aria-labelledby="ts-qt-{x["d"]}">{opts}</fieldset>'
                f'<div class="ts-actions"><button type="button" class="btn btn-rust" data-ts="submit" disabled>Submit answer</button></div>'
                f'<div class="ts-out"></div>{reveal}</article>')

    def i_card(x, label):
        i = x['i']
        lv = f'<span class="chip">{i["lv"]}</span>' if i['lv'] else ''
        return (f'<article class="ts-card ts-i" data-d="{x["d"]}">'
                f'<a class="ts-img" href="{i["u"]}" tabindex="-1" aria-hidden="true"><img src="{i["img"]}" alt="" width="1200" height="630" loading="lazy"></a>'
                f'<p class="ts-kick"><span class="ts-label">{"Today&#39;s Technical Insight" if label == "Today" else "Technical Insight"}</span><span class="ts-when">{esc(label)}</span></p>'
                f'<p class="ts-chips"><span class="chip">{esc(i["tech"])}</span><span class="chip">{i["min"]} min read</span>{lv}'
                f'<span class="chip">{TYPE[i["type"]]}</span></p>'
                f'<h3 class="ts-ititle"><a href="{i["u"]}" data-ts="read">{esc(i["title"])}</a></h3>'
                f'<p class="ts-desc">{esc(i["desc"])}</p><p class="ts-from">{esc(i["from"])} · <time datetime="{x["d"]}">{long_date(x["d"])}</time></p>'
                f'<div class="ts-iact"><a class="btn btn-rust" href="{i["u"]}" data-ts="read">Read full article <span aria-hidden="true">→</span></a></div>'
                f'<div class="ts-share"></div></article>')

    def slide(x):
        return (f'<a class="ts-slide" href="{x["u"]}" data-d="{x["d"]}"><small><time datetime="{x["d"]}">{short_date(x["d"])}</time></small>'
                f'<span class="ts-sq"><span class="chip">{esc(x["q"]["tech"])}</span><strong>{esc(clip(plain(x["q"]["q"]), 90))}</strong></span>'
                f'<span class="ts-si">Insight: {esc(x["i"]["title"])}</span><span class="ts-st">Not answered yet</span></a>')

    def items(x):
        q, i = x['q'], x['i']
        mo = x['d'][:7]
        yield (x['d'], 0, f'<li class="ts-item" data-type="question" data-tech="{esc(q["tech"])}" data-lv="{q["level"]}" data-mo="{mo}">'
               f'<a href="{x["u"]}"><span class="ts-item-top"><span class="ts-type ts-type-question">{TYPE["question"]}</span>'
               f'<time datetime="{x["d"]}">{short_date(x["d"])}</time></span><strong>{esc(clip(plain(q["q"]), 140))}</strong>'
               f'<span class="ts-item-meta">{esc(q["tech"])} · {q["level"]} · {esc(q["topic"])}</span></a></li>')
        yield (x['d'], 1, f'<li class="ts-item" data-type="{i["type"]}" data-tech="{esc(i["tech"])}" data-lv="{i["lv"]}" data-mo="{mo}">'
               f'<a href="{i["u"]}"><span class="ts-item-top"><span class="ts-type ts-type-{i["type"]}">{TYPE[i["type"]]}</span>'
               f'<time datetime="{x["d"]}">{short_date(x["d"])}</time></span><strong>{esc(i["title"])}</strong>'
               f'<span class="ts-item-meta">{esc(i["tech"])}{" · " + i["lv"] if i["lv"] else ""} · {i["min"]} min read</span></a></li>')

    def finish(doc, page):
        doc = doc.replace('<head>\n', '<head>\n<base href="/">\n', 1)
        return doc.replace('href="#main"', f'href="{page}#main"')

    def crumbs_html(items_):
        return ('<nav class="crumbs" aria-label="Breadcrumb">' + '<span aria-hidden="true">/</span>'.join(
            f'<a href="{u or "index.html"}">{esc(n)}</a>' for n, u in items_) + '</nav>')

    def js_data(obj):
        return json.dumps(obj, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')

    pages, scheduled = [], []
    # Pages for days still to come are written now (so their share cards exist) but stay out of search results until
    # the build after their publication time; the daily rebuild (.github/workflows/daily-build.yml) makes that happen.
    NOINDEX = '<meta name="robots" content="noindex">\n'

    def related(links):
        """Plain-HTML related links for crawlers and readers: [(href, title, note)], first occurrence of each href kept."""
        seen, lis = set(), []
        for href, t, note in links:
            if href and href not in seen:
                seen.add(href)
                lis.append(f'<li><a href="{href}">{esc(t)}</a>' + (f'<small>{esc(note)}</small>' if note else '') + '</li>')
        return (f'<section class="ts-refs"><h2>Keep learning</h2><ul class="ch-links">{"".join(lis)}</ul></section>'
                if lis else '')

    # ------------------------------------------------------------------ one page per day
    for k, (x, e) in enumerate(zip(entries, plan)):
        if x['st'] == 'archived' and not is_pub(e):
            continue
        page = x['u']
        q = x['q']
        prev = next((y for y in reversed(entries[:k]) if y['d'] in pub_dates), None)
        nxt = next((y for y in entries[k + 1:] if y['d'] in pub_dates), None)
        nav = ('<nav class="ts-daynav" aria-label="Other days">'
               + (f'<a href="{prev["u"]}" rel="prev">← {short_date(prev["d"])}</a>' if prev else '<span></span>')
               + f'<a href="{HUB}">All Tech Shots</a>'
               + (f'<a href="{nxt["u"]}" rel="next">{short_date(nxt["d"])} →</a>' if nxt else '<span></span>') + '</nav>')
        title = f'{q["tech"]} question of the day: {q["topic"]}'
        same = [y for y in reversed(entries[:k]) if y['d'] in pub_dates and y['q']['tk'] == q['tk']][:3]
        more = related(
            ([(q['art']['u'], q['art']['t'], 'Study guide: the section this question comes from')] if q['art'] else [])
            + [(x['i']['u'], x['i']['title'], f'Today\'s insight · {x["i"]["from"]}')]
            + [(y['u'], f'{y["q"]["tech"]} question: {y["q"]["topic"]}', f'Daily Tech Shot · {short_date(y["d"])}') for y in same]
            + [(HUB, 'All Daily Tech Shots', 'Search every question and insight by technology, level and month')])
        body = f"""
<main id="main" class="ts-page">
  <div class="container">
    {crumbs_html([('Home', ''), ('Daily Tech Shots', HUB), (short_date(x['d']), page)])}
    <span class="kicker">Daily Tech Shot · {long_date(x['d'])}</span>
    <h1 class="display">{esc(title)}</h1>
    <p class="ts-lede">One question and one insight for {long_date(x['d'])}. Answer first, then read the explanation and what it means in production.</p>
    <p class="ts-meta">By {SITE} · <time datetime="{x['d']}">{long_date(x['d'])}</time> · {q['level']}</p>
    <p class="ts-sched" hidden></p>
    <div class="ts-grid" id="ts-day" data-d="{x['d']}">{q_card(x, short_date(x['d']))}{i_card(x, short_date(x['d']))}</div>
    {more}
    {nav}
  </div>
</main>"""
        # unique per day: several days share generic question text ("What does this print?")
        lead = f'{q["tech"]} question for {short_date(x["d"])} on {q["topic"]}: '
        desc = lead + clip(plain(q['q']), max(40, 158 - len(lead)))
        ld_obj = {'@context': 'https://schema.org', '@type': 'LearningResource', 'name': title, 'description': desc,
                  'url': BASE_URL + page, 'learningResourceType': 'Quiz', 'educationalLevel': q['level'], 'about': q['tech'],
                  'datePublished': x['d'], 'isAccessibleForFree': True, 'inLanguage': 'en', 'publisher': ns['ORG'],
                  'image': BASE_URL + og(page)}
        live_now = x['d'] in pub_dates
        doc = head(f'{q["tech"]} question: {q["topic"]} ({short_date(x["d"])}) · {SITE}', desc, page=page,
                   extra='' if live_now else NOINDEX, share=True,
                   ld_html=ld(ld_obj) + ld(breadcrumb_ld([('Home', ''), ('Daily Tech Shots', HUB), (short_date(x['d']), page)]))) + \
            f'\n<body data-track="interview">\n{header()}{body}\n<script>window.MT_TSD = {js_data(x)};</script>\n{footer()}'
        write(page + 'index.html', finish(doc, page))
        (pages if x['d'] in pub_dates else scheduled).append((page, 'tools/techshots.py'))

    # ------------------------------------------------------------------ one page per original post
    by_slug = {}
    for x in entries:
        if x['i']['type'] == 'post':
            by_slug.setdefault(x['i']['id'], x)
    for slug, p in TS.POSTS.items():
        if slug not in post_first:
            continue
        page = f'{HUB}{slug}/'
        d = post_first[slug]
        x = by_slug[slug]
        refs = ''.join(
            f'<li><a href="{url(link.split("#")[0])}{"#" + link.split("#", 1)[1] if "#" in link else ""}">{esc(t)}</a>'
            f'<small>{esc(html.unescape(guide_titles.get(link.split("#")[0], "")))}</small></li>' for t, link in p['refs'])
        mins = post_minutes(p)
        others = [(f'{HUB}{o}/', TS.POSTS[o]['title'], f'Tech Shot article · {tech_name(TS.POSTS[o]["tech"])}')
                  for o in sorted((o for o in post_first if o != slug and post_first[o] in pub_dates),
                                  key=lambda o: (TS.POSTS[o]['tech'] != p['tech'], post_first[o]))][:3]
        more = related(others + [(HUB, 'All Daily Tech Shots', 'Search every question and insight by technology, level and month')])
        body = f"""
<main id="main" class="ts-page ts-post">
  <div class="container">
    {crumbs_html([('Home', ''), ('Daily Tech Shots', HUB), (p['title'], page)])}
    <span class="kicker">Tech Shot · {esc(tech_name(p['tech']))}</span>
    <h1 class="display">{esc(p['title'])}</h1>
    <p class="ts-lede">{esc(p['desc'])}</p>
    <p class="ts-meta">By {SITE} · <time datetime="{d}">{long_date(d)}</time> · {mins} min read · {p['level']}</p>
    <article class="ts-body">{p['body']}</article>
    <section class="ts-refs"><h2>Go deeper</h2><ul class="ch-links">{refs}</ul></section>
    <p class="ts-also">Published as the insight of the <a href="{x['u']}">Daily Tech Shot for {short_date(d)}</a>, with a question to test yourself.</p>
    {more}
  </div>
</main>"""
        ld_obj = {'@context': 'https://schema.org', '@type': 'TechArticle', 'headline': p['title'], 'description': p['desc'],
                  'url': BASE_URL + page, 'datePublished': d, 'author': ns['ORG'], 'publisher': ns['ORG'],
                  'isAccessibleForFree': True, 'inLanguage': 'en', 'proficiencyLevel': p['level'],
                  'image': BASE_URL + og(page)}
        doc = head(f'{p["title"]} · {SITE}', p['desc'], page=page, share=True,
                   extra=('' if d in pub_dates else NOINDEX) + '<meta property="article:published_time" content="' + d + '">\n',
                   ld_html=ld(ld_obj) + ld(breadcrumb_ld([('Home', ''), ('Daily Tech Shots', HUB), (p['title'], page)]))) + \
            f'\n<body data-track="interview">\n{header()}{body}\n{footer()}'
        write(page + 'index.html', finish(doc, page))
        (pages if d in pub_dates else scheduled).append((page, 'tools/techshots.py'))

    # ------------------------------------------------------------------ archive
    rows = sorted((r for x in reversed(pub) for r in items(x)), key=lambda r: (r[0], -r[1]), reverse=True)
    techs = sorted({x['q']['tech'] for x in live} | {x['i']['tech'] for x in live})
    months = sorted({x['d'][:7] for x in pub}, reverse=True)
    opt = lambda v, t: f'<option value="{esc(v)}">{esc(t)}</option>'
    body = f"""
<main id="main" class="ts-page ts-hub">
  <div class="container">
    {crumbs_html([('Home', ''), ('Daily Tech Shots', HUB)])}
    <span class="kicker">Daily Tech Shot</span>
    <h1 class="display">Every Daily Tech Shot</h1>
    <p class="ts-lede">One question and one technical insight every day at {TS.PUBLISH_TIME} India time. Search and filter every past Tech Shot, then answer the ones you missed.</p>
    <div id="ts-arch" data-src="{data_src}">
      <form class="ts-filters" role="search" aria-label="Filter Tech Shots" onsubmit="return false">
        <label class="ts-f-search"><span>Search</span><input type="search" id="ts-f-q" placeholder="Joins, skew, Kafka lag…" autocomplete="off"></label>
        <label><span>Technology</span><select id="ts-f-tech">{opt('', 'All technologies')}{''.join(opt(t, t) for t in techs)}</select></label>
        <label><span>Type</span><select id="ts-f-type">{opt('', 'All types')}{''.join(opt(k, v) for k, v in TYPE.items())}</select></label>
        <label><span>Difficulty</span><select id="ts-f-lv">{opt('', 'Any difficulty')}{''.join(opt(l, l) for l in quizbank.LEVELS)}</select></label>
        <label><span>Month</span><select id="ts-f-mo">{opt('', 'Any date')}{''.join(opt(m, datetime.date.fromisoformat(m + '-01').strftime('%B %Y')) for m in months)}</select></label>
      </form>
      <p class="ts-count" id="ts-count" aria-live="polite">{len(rows)} Tech Shots</p>
      <ul class="ts-list" id="ts-list">{''.join(r[2] for r in rows)}</ul>
      <p class="ts-empty" id="ts-empty" hidden>No Tech Shots match these filters. <button type="button" class="text-link" data-ts="reset">Clear the filters</button></p>
      <p class="ts-morewrap"><button type="button" class="btn btn-line" id="ts-more" hidden>Load more</button></p>
    </div>
  </div>
</main>"""
    desc = ('A free daily question and technical insight for data engineers: SQL, Spark, Databricks, AWS, Kafka, Airflow, '
            'architecture and generative AI. Browse and search every past Tech Shot.')
    ld_obj = {'@context': 'https://schema.org', '@type': 'CollectionPage', 'name': 'Daily Tech Shots', 'description': desc,
              'url': BASE_URL + HUB, 'isAccessibleForFree': True, 'inLanguage': 'en', 'publisher': ns['ORG']}
    doc = head(f'Daily Tech Shots: a data engineering question and insight every day · {SITE}', desc, page=HUB,
               ld_html=ld(ld_obj) + ld(breadcrumb_ld([('Home', ''), ('Daily Tech Shots', HUB)]))) + \
        f'\n<body data-track="interview">\n{header()}{body}\n{footer()}'
    write(HUB + 'index.html', finish(doc, HUB))
    pages.insert(0, (HUB, 'tools/techshots.py'))

    # ------------------------------------------------------------------ home page section
    earlier = list(reversed(pub[:-1]))[:14]
    if cur:
        label = 'Today' if cur['d'] == today.isoformat() else 'From ' + short_date(cur['d'])
        cards = q_card(cur, label, nojs=False) + i_card(cur, label)
    else:
        cards = (f'<p class="ts-none">The first Daily Tech Shot is published at {TS.PUBLISH_TIME} India time. '
                 f'Meanwhile, try the <a href="challenges/">daily challenge</a> or the <a href="quizzes/">Quiz centre</a>.</p>')
    home = f"""
  <section class="section ts-home" id="daily-tech-shot" aria-labelledby="ts-h">
    <div class="container">
      <div class="section-head ts-head"><div><span class="kicker">Daily Tech Shot</span><h2 class="display" id="ts-h">Your Daily Tech Shot.</h2></div>
        <p>One question. One insight. A little better every day.<br><time class="ts-today" datetime="{today.isoformat()}">{long_date(today.isoformat())}</time></p></div>
      <div class="ts-grid" id="ts-home" data-src="{data_src}" data-d="{cur['d'] if cur else ''}">{cards}</div>
      <div class="slider ts-missed"{'' if earlier else ' hidden'}>
        <div class="slider-head ts-mhead"><h3 class="ts-mh">Missed a Tech Shot?</h3>
          <div class="rm-arrows"><button type="button" class="rm-prev" aria-label="Previous Tech Shots" disabled>←</button><button type="button" class="rm-next" aria-label="Next Tech Shots">→</button></div></div>
        <div class="slide-row ts-row" tabindex="0" aria-label="Earlier Tech Shots, newest first, scroll sideways">{''.join(slide(x) for x in earlier)}</div>
      </div>
      <p class="ts-all"><a class="text-link" href="{HUB}">View all Tech Shots</a><span class="ts-first"{' hidden' if earlier else ''}>Earlier Tech Shots appear here from tomorrow.</span></p>
    </div>
  </section>"""
    recent = [(post_first[s], TS.POSTS[s]['title'], f'{HUB}{s}/', tech_name(TS.POSTS[s]['tech']), TS.POSTS[s]['level'],
               post_minutes(TS.POSTS[s]), TS.POSTS[s]['desc']) for s in post_first if post_first[s] in pub_dates]
    print(f'tech shots: {len(pub)} published, {len(live) - len(pub)} scheduled up to {plan[-1]["date"]}; '
          f'now {stamp} {TS.TZ}; current {cur["d"] if cur else "none"}')
    return pages, scheduled, home, recent


TECHSHOT_JS = r'''
/* Daily Tech Shot (build_techshots.py): today's question and insight, the "missed" carousel, the archive and day pages */
(function () {
  var P = window.MT_P;
  var home = document.getElementById('ts-home'), arch = document.getElementById('ts-arch'), day = document.getElementById('ts-day');
  if (!home && !arch && !day) return;
  var TZ = 'Asia/Kolkata', BASE = 'https://mitechshots.com/';
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function plain(h) { var d = document.createElement('div'); d.innerHTML = h; return (d.textContent || '').replace(/\s+/g, ' ').trim(); }
  function clip(s, n) { return s.length <= n ? s : s.slice(0, n - 1).replace(/\s+\S*$/, '') + '…'; }
  // "YYYY-MM-DD HH:MM" in the publishing time zone (Intl does the conversion, daylight saving included)
  function nowStamp() {
    var o = /[?&]ts_now=([0-9T:-]+)/.exec(location.search);
    if (o) return o[1].replace('T', ' ');
    try {
      var p = {};
      new Intl.DateTimeFormat('en-CA', { timeZone: TZ, year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit', hourCycle: 'h23' })
        .formatToParts(new Date()).forEach(function (x) { p[x.type] = x.value; });
      return p.year + '-' + p.month + '-' + p.day + ' ' + p.hour + ':' + p.minute;
    } catch (e) { var d = new Date(Date.now() + 330 * 60000); return d.toISOString().slice(0, 16).replace('T', ' '); }
  }
  var NOW = nowStamp(), TODAY = NOW.slice(0, 10);
  function isPub(x) { return x.st !== 'archived' && (x.d + ' ' + x.t) <= NOW; }
  var MON = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
  var DAYS = ['Sunday', 'Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'];
  function dt(d) { var a = d.split('-'); return new Date(Date.UTC(+a[0], +a[1] - 1, +a[2])); }
  function longDate(d) { var x = dt(d); return DAYS[x.getUTCDay()] + ', ' + x.getUTCDate() + ' ' + MON[x.getUTCMonth()] + ' ' + x.getUTCFullYear(); }
  function shortDate(d) { var x = dt(d); return x.getUTCDate() + ' ' + MON[x.getUTCMonth()].slice(0, 3) + ' ' + x.getUTCFullYear(); }
  function addDays(d, n) { var x = dt(d); x.setUTCDate(x.getUTCDate() + n); return x.toISOString().slice(0, 10); }
  function count(path) {
    var tries = 0;
    (function go() {
      if (window.goatcounter && window.goatcounter.count) { try { window.goatcounter.count({ path: path, title: path, event: true }); } catch (e) {} }
      else if (tries++ < 20) setTimeout(go, 500);
    })();
  }
  function slug(s) { return String(s).toLowerCase().replace(/&/g, 'and').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, ''); }
  var TYPES = { question: 'Question of the Day', insight: 'Insight', post: 'Article', challenge: 'Challenge' };
  var QTYPES = { single: 'Single choice', multi: 'Multiple answers', tf: 'True or false', code: 'Code output', sql: 'SQL interpretation', scenario: 'Production scenario', design: 'Architecture decision' };
  function secsLabel(s) { return s <= 75 ? 'About 1 minute' : 'About ' + Math.round(s / 60) + ' minutes'; }
  function same(a, b) { return a.length === b.length && a.every(function (v) { return b.indexOf(v) > -1; }); }
  function qc() { return P ? P.qc() : { tsd: {}, bm: {} }; }
  function tsd() { return qc().tsd || {}; }

  // ---- your Tech Shot record: answered days, streak (consecutive days up to today), accuracy
  function stats() {
    var r = tsd(), days = Object.keys(r), ok = 0, streak = 0, d = r[TODAY] ? TODAY : addDays(TODAY, -1);
    days.forEach(function (k) { ok += r[k].ok ? 1 : 0; });
    while (r[d]) { streak++; d = addDays(d, -1); }
    return { n: days.length, ok: ok, streak: streak, pct: days.length ? Math.round(100 * ok / days.length) : 0 };
  }

  // ---- share info for the share bar (share.py): the question page never shows the answer in its preview
  function qInfo(x) {
    return { url: BASE + x.u, title: x.q.tech + ' question of the day: ' + x.q.topic, desc: clip(plain(x.q.q), 150),
             img: x.img,
             kind: 'dailyq', label: 'Question of the Day', tech: x.q.tech, tags: '#' + slug(x.q.tech).replace(/-/g, '') + ' #DataEngineering #TechShot #MiTechShots',
             hook: 'Can you answer this ' + x.q.tech + ' question? ' + clip(plain(x.q.q), 160), cta: 'Answer it for free on MiTechShots.' };
  }
  function iInfo(x) {
    var u = x.i.u.split('#');
    return { url: BASE + u[0], hash: u[1] ? '#' + u[1] : '', title: x.i.title, desc: x.i.desc, img: x.i.img, kind: 'post', label: 'Tech Shot',
             tech: x.i.tech, tags: '#' + slug(x.i.tech).replace(/-/g, '') + ' #DataEngineering #TechShot #MiTechShots',
             hook: "Today's Tech Shot: " + x.i.title + '.', cta: 'Read it for free on MiTechShots.' };
  }

  // ---- question card
  function qCard(x, label) {
    var q = x.q, multi = q.type === 'multi';
    var opts = q.o.map(function (o, i) {
      return '<label class="qc-opt' + (q.mono ? ' qc-mono' : '') + '"><input type="' + (multi ? 'checkbox' : 'radio') + '" name="ts-o-' + x.d + '" value="' + i + '"><span>' + esc(o) + '</span></label>';
    }).join('');
    return '<article class="ts-card ts-q" data-d="' + x.d + '" aria-labelledby="ts-qt-' + x.d + '">' +
      '<p class="ts-kick"><span class="ts-label">Question of the Day</span><span class="ts-when">' + esc(label) + '</span></p>' +
      '<p class="ts-chips"><span class="chip">' + esc(q.tech) + '</span><span class="chip ts-lv">' + q.level + '</span><span class="chip">' + (QTYPES[q.type] || q.type) + '</span><span class="chip">' + secsLabel(q.secs) + '</span></p>' +
      '<h3 class="ts-qtext" id="ts-qt-' + x.d + '">' + q.q + '</h3>' +
      (q.code ? '<pre class="qc-code"><code>' + esc(q.code) + '</code></pre>' : '') +
      (multi ? '<p class="qc-hint">Select all that apply.</p>' : '') +
      '<fieldset class="qc-opts" aria-labelledby="ts-qt-' + x.d + '">' + opts + '</fieldset>' +
      '<div class="ts-actions"><button type="button" class="btn btn-rust" data-ts="submit" disabled>Submit answer</button></div><div class="ts-out"></div></article>';
  }
  function iCard(x, label) {
    var i = x.i;
    return '<article class="ts-card ts-i" data-d="' + x.d + '">' +
      '<a class="ts-img" href="' + i.u + '" tabindex="-1" aria-hidden="true"><img src="' + i.img + '" alt="" width="1200" height="630" loading="lazy"></a>' +
      '<p class="ts-kick"><span class="ts-label">' + (label === 'Today' ? 'Today&#39;s Technical Insight' : 'Technical Insight') + '</span><span class="ts-when">' + esc(label) + '</span></p>' +
      '<p class="ts-chips"><span class="chip">' + esc(i.tech) + '</span><span class="chip">' + i.min + ' min read</span>' + (i.lv ? '<span class="chip">' + i.lv + '</span>' : '') +
      '<span class="chip">' + TYPES[i.type] + '</span></p>' +
      '<h3 class="ts-ititle"><a href="' + i.u + '" data-ts="read">' + esc(i.title) + '</a></h3>' +
      '<p class="ts-desc">' + esc(i.desc) + '</p><p class="ts-from">' + esc(i.from) + ' · <time datetime="' + x.d + '">' + longDate(x.d) + '</time></p>' +
      '<div class="ts-iact"><a class="btn btn-rust" href="' + i.u + '" data-ts="read">Read full article <span aria-hidden="true">→</span></a></div>' +
      '<div class="ts-share"></div></article>';
  }

  // the answered state: result, correct answer, explanation, production note, related guide, bookmark, feedback, share
  function showResult(card, x, rec, fresh) {
    var q = x.q, ok = !!rec.ok, mine = rec.a || [];
    Array.prototype.forEach.call(card.querySelectorAll('.qc-opt'), function (l) {
      var inp = l.querySelector('input'), v = +inp.value;
      inp.disabled = true; inp.checked = mine.indexOf(v) > -1;
      if (q.a.indexOf(v) > -1) l.classList.add('is-right'); else if (mine.indexOf(v) > -1) l.classList.add('is-wrong');
    });
    card.querySelector('.ts-actions').hidden = true;
    var bm = !!qc().bm[q.id];
    var s = stats();
    var out = card.querySelector('.ts-out');
    out.innerHTML =
      '<div class="qc-fb ' + (ok ? 'is-right' : 'is-wrong') + '" role="status" tabindex="-1"><strong>' + (ok ? 'Correct.' : 'Not quite.') + '</strong> ' +
      'The answer: ' + q.a.map(function (a) { return esc(q.o[a]); }).join('; ') + '.</div>' +
      '<div class="ts-x"><p class="ts-lbl">Why</p>' + q.x + '</div>' +
      (q.pn ? '<div class="ts-pnote"><p class="ts-lbl">In production</p><p>' + esc(q.pn) + '</p></div>' : '') +
      (q.art ? '<p class="ts-rel"><a href="' + q.art.u + '" data-ts="related">Related guide: ' + esc(q.art.t) + ' <span aria-hidden="true">→</span></a></p>' : '') +
      '<div class="ts-tools"><button type="button" class="ts-tool" data-ts="bm" aria-pressed="' + bm + '">' + (bm ? '★ Bookmarked' : '☆ Bookmark') + '</button>' +
      '<span class="ts-fbk" role="group" aria-label="Was this question useful?"></span>' +
      (day ? '' : '<a class="ts-tool" href="' + x.u + '">Question page</a>') + '</div>' +
      '<div class="ts-qshare"></div>' +
      '<p class="ts-you">Your Tech Shots: <strong>' + s.n + '</strong> answered · <strong>' + s.streak + '</strong>-day streak · <strong>' + s.pct + '%</strong> correct. ' +
      '<a href="my-learning.html#quizzes">See your progress</a></p>';
    if (window.MTShare) {
      var b = window.MTShare.bar(qInfo(x)); b.classList.add('ts-sbar'); out.querySelector('.ts-qshare').appendChild(b);
      // shared vote counts, under the same id as this day's page (feedback API, see share.py)
      if (window.MTShare.feedback) out.querySelector('.ts-fbk').appendChild(window.MTShare.feedback(qInfo(x), 'daily-tech-shots-' + x.d, { heading: false, label: 'Useful?', compact: true }));
    }
    if (fresh) {
      var f = out.querySelector('.qc-fb'); if (f) f.focus({ preventScroll: true });
      // day pages: the MiResumeBuilder banner (resume_promo.py) appears with the result, as on quizzes
      if (day) { try { document.dispatchEvent(new CustomEvent('mt:quiz-result', { detail: { el: out } })); } catch (e) {} }
    }
  }
  function bindQ(card, x) {
    var q = x.q, btn = card.querySelector('[data-ts=submit]'), t0 = Date.now();
    var rec = tsd()[x.d];
    if (rec && rec.q === q.id) { showResult(card, x, rec, false); }
    card.addEventListener('change', function () { btn.disabled = !card.querySelector('.qc-opts input:checked'); });
    card.addEventListener('click', function (e) {
      var b = e.target.closest('[data-ts]'); if (!b) return;
      var k = b.getAttribute('data-ts'), tk = slug(q.tech);
      if (k === 'submit') {
        var mine = Array.prototype.map.call(card.querySelectorAll('.qc-opts input:checked'), function (i) { return +i.value; });
        if (!mine.length) return;
        var ok = same(mine, q.a), r = { q: q.id, ok: ok ? 1 : 0, a: mine, ts: Date.now() };
        if (P) P.qcUpdate(function (s) {
          s.tsd = s.tsd || {}; s.tsd[x.d] = r;
          var top = {}, techs = {}; top[q.topic] = [ok ? 1 : 0, 1]; techs[q.tk] = [ok ? 1 : 0, 1];
          s.h.push({ ctx: 'techshot', name: 'Daily Tech Shot', ts: r.ts, n: 1, ok: ok ? 1 : 0, sec: Math.round((Date.now() - t0) / 1000), mode: 'practice', top: top, techs: techs });
          if (s.h.length > 200) s.h = s.h.slice(-200);
          if (ok) delete s.wrong[q.id]; else s.wrong[q.id] = Date.now();
        });
        count('techshot/attempt/' + tk + '/' + q.id); count('techshot/' + (ok ? 'correct' : 'wrong') + '/' + tk + '/' + q.id);
        try { if (window.MTA) window.MTA.track('quiz_done', 'daily-tech-shots-' + x.d); } catch (e) {}
        showResult(card, x, r, true);
        paintSlides();
      } else if (k === 'bm') {
        if (P) P.qcUpdate(function (s) { if (s.bm[q.id]) delete s.bm[q.id]; else s.bm[q.id] = Date.now(); });
        var on = !!qc().bm[q.id]; b.setAttribute('aria-pressed', String(on)); b.textContent = on ? '★ Bookmarked' : '☆ Bookmark';
        if (on) count('techshot/bookmark/' + tk + '/' + q.id);
        try { if (window.MTA) window.MTA.track(on ? 'bookmark' : 'unbookmark', 'daily-tech-shots-' + x.d); } catch (e) {}
      } else if (k === 'related') count('techshot/related-click/' + tk + '/' + q.id);
    });
  }
  function bindI(card, x) {
    if (window.MTShare) { var b = window.MTShare.bar(iInfo(x), { label: false }); b.classList.add('ts-sbar'); card.querySelector('.ts-share').appendChild(b); }
    card.addEventListener('click', function (e) {
      if (e.target.closest('[data-ts=read]')) count('techshot/insight-click/' + x.i.type + '/' + x.i.id);
    });
  }
  function mount(grid, x, label) {
    grid.innerHTML = qCard(x, label) + iCard(x, label);
    bindQ(grid.querySelector('.ts-q'), x); bindI(grid.querySelector('.ts-i'), x);
    grid.setAttribute('data-d', x.d);
  }

  // ---- carousel of earlier days
  function slide(x) {
    return '<a class="ts-slide" href="' + x.u + '" data-d="' + x.d + '"><small><time datetime="' + x.d + '">' + shortDate(x.d) + '</time></small>' +
      '<span class="ts-sq"><span class="chip">' + esc(x.q.tech) + '</span><strong>' + esc(clip(x.q.q, 90)) + '</strong></span>' +
      '<span class="ts-si">Insight: ' + esc(x.i.title) + '</span><span class="ts-st">Not answered yet</span></a>';
  }
  function paintSlides() {
    var r = tsd();
    Array.prototype.forEach.call(document.querySelectorAll('.ts-slide'), function (a) {
      var rec = r[a.getAttribute('data-d')], st = a.querySelector('.ts-st');
      a.classList.toggle('is-done', !!rec);
      st.textContent = rec ? (rec.ok ? '✓ Answered correctly' : '✓ Answered') : 'Not answered yet';
    });
  }

  function load(src, cb) {
    fetch(src, { credentials: 'same-origin' }).then(function (r) { return r.json(); }).then(cb).catch(function () {});
  }

  // ---- home page
  if (home) {
    load(home.getAttribute('data-src'), function (D) {
      var list = D.items.filter(isPub), cur = list[list.length - 1];
      var el = document.querySelector('.ts-today');
      if (el) { el.textContent = longDate(TODAY); el.setAttribute('datetime', TODAY); }
      if (!cur) {
        home.innerHTML = '<p class="ts-none">The first Daily Tech Shot is published at 06:00 India time. Meanwhile, try the <a href="challenges/">daily challenge</a> or the <a href="quizzes/">Quiz centre</a>.</p>';
        return;
      }
      var v =(/[?&]v=([^&]+)/.exec(home.getAttribute('data-src')) || [])[1] || '';
      load('assets/techshots/' + cur.d + '.json?v=' + v, function (full) {
        mount(home, full, cur.d === TODAY ? 'Today' : 'From ' + shortDate(cur.d));
        count('techshot/view/' + slug(full.q.tech) + '/' + full.q.id);
      });
      var earlier = list.slice(0, -1).reverse().slice(0, 14), wrap = document.querySelector('.ts-missed');
      if (wrap) {
        var row = wrap.querySelector('.ts-row');
        row.innerHTML = earlier.map(slide).join('');
        wrap.hidden = !earlier.length;
        var first = document.querySelector('.ts-first'); if (first) first.hidden = !!earlier.length;
        row.dispatchEvent(new Event('scroll'));
        row.addEventListener('click', function (e) { var a = e.target.closest('.ts-slide'); if (a) count('techshot/carousel-click/' + a.getAttribute('data-d')); });
        paintSlides();
      }
    });
  }

  // ---- day page
  if (day && window.MT_TSD) {
    var X = window.MT_TSD, sched = document.querySelector('.ts-sched');
    if (!isPub(X)) {
      sched.hidden = false;
      sched.textContent = 'Scheduled: this Tech Shot is published on ' + longDate(X.d) + ' at ' + X.t + ' India time.';
    }
    mount(day, X, shortDate(X.d));
    count('techshot/view/' + slug(X.q.tech) + '/' + X.q.id);
  }

  // ---- archive: search, filters, load more
  if (arch) {
    var list = document.getElementById('ts-list'), more = document.getElementById('ts-more'), cnt = document.getElementById('ts-count');
    var f = { q: document.getElementById('ts-f-q'), tech: document.getElementById('ts-f-tech'), type: document.getElementById('ts-f-type'),
              lv: document.getElementById('ts-f-lv'), mo: document.getElementById('ts-f-mo') };
    var PAGE = 12, shown = PAGE, rows = [];
    function item(x, kind) {
      var mo = x.d.slice(0, 7);
      if (kind === 'question') {
        var q = x.q;
        return { el: '<li class="ts-item" data-type="question" data-tech="' + esc(q.tech) + '" data-lv="' + q.level + '" data-mo="' + mo + '"><a href="' + x.u + '"><span class="ts-item-top"><span class="ts-type ts-type-question">' + TYPES.question + '</span>' +
          '<time datetime="' + x.d + '">' + shortDate(x.d) + '</time></span><strong>' + esc(clip(q.q, 140)) + '</strong><span class="ts-item-meta">' + esc(q.tech) + ' · ' + q.level + ' · ' + esc(q.topic) + '</span></a></li>',
          text: (q.q + ' ' + q.tech + ' ' + q.topic).toLowerCase(), type: 'question', tech: q.tech, lv: q.level, mo: mo, d: x.d };
      }
      var i = x.i;
      return { el: '<li class="ts-item" data-type="' + i.type + '" data-tech="' + esc(i.tech) + '" data-lv="' + i.lv + '" data-mo="' + mo + '"><a href="' + i.u + '"><span class="ts-item-top"><span class="ts-type ts-type-' + i.type + '">' + TYPES[i.type] + '</span>' +
        '<time datetime="' + x.d + '">' + shortDate(x.d) + '</time></span><strong>' + esc(i.title) + '</strong><span class="ts-item-meta">' + esc(i.tech) + (i.lv ? ' · ' + i.lv : '') + ' · ' + i.min + ' min read</span></a></li>',
        text: (i.title + ' ' + i.desc + ' ' + i.tech).toLowerCase(), type: i.type, tech: i.tech, lv: i.lv, mo: mo, d: x.d };
    }
    function apply(reset) {
      if (reset) shown = PAGE;
      var qv = f.q.value.trim().toLowerCase(), words = qv ? qv.split(/\s+/) : [];
      var hits = rows.filter(function (r) {
        return (!f.tech.value || r.tech === f.tech.value) && (!f.type.value || r.type === f.type.value) && (!f.lv.value || r.lv === f.lv.value) &&
          (!f.mo.value || r.mo === f.mo.value) && words.every(function (w) { return r.text.indexOf(w) > -1; });
      });
      list.innerHTML = hits.slice(0, shown).map(function (r) { return r.el; }).join('');
      more.hidden = hits.length <= shown;
      cnt.textContent = hits.length === rows.length ? rows.length + ' Tech Shots' : hits.length + ' of ' + rows.length + ' Tech Shots';
      document.getElementById('ts-empty').hidden = hits.length > 0;
    }
    var timer;
    function changed(e) {
      apply(true);
      clearTimeout(timer);
      var which = e && e.target && e.target.id ? e.target.id.replace('ts-f-', '') : 'search';
      timer = setTimeout(function () { count('techshot/archive-filter/' + which); }, 1200);
    }
    load(arch.getAttribute('data-src'), function (D) {
      var pub = D.items.filter(isPub).reverse();
      rows = [];
      pub.forEach(function (x) { rows.push(item(x, 'insight')); rows.push(item(x, 'question')); });
      // months that were published after the page was built
      var have = {}; Array.prototype.forEach.call(f.mo.options, function (o) { have[o.value] = 1; });
      pub.forEach(function (x) {
        var m = x.d.slice(0, 7);
        if (!have[m]) { have[m] = 1; var o = document.createElement('option'); o.value = m; o.textContent = MON[+m.slice(5) - 1] + ' ' + m.slice(0, 4); f.mo.insertBefore(o, f.mo.options[1]); }
      });
      var u = new URLSearchParams(location.search);
      ['q', 'tech', 'type', 'lv', 'mo'].forEach(function (k) { if (u.get(k)) f[k].value = u.get(k); });
      apply(true);
    });
    f.q.addEventListener('input', changed);
    ['tech', 'type', 'lv', 'mo'].forEach(function (k) { f[k].addEventListener('change', changed); });
    more.addEventListener('click', function () {
      var first = list.children.length;
      shown += PAGE; apply(false);
      var nx = list.children[first]; if (nx) nx.querySelector('a').focus();
    });
    arch.addEventListener('click', function (e) {
      if (e.target.closest('[data-ts=reset]')) { f.q.value = ''; ['tech', 'type', 'lv', 'mo'].forEach(function (k) { f[k].value = ''; }); apply(true); f.q.focus(); }
    });
  }
})();
'''

TECHSHOT_CSS = r'''
/* Daily Tech Shot (build_techshots.py) */
.ts-home { padding-top: 8px; }
.ts-head time { font-weight: 700; color: var(--ink); }
.ts-grid { display: grid; grid-template-columns: minmax(0, 7fr) minmax(0, 5fr); gap: 20px; align-items: start; }
.ts-card { background: var(--paper); border-radius: 22px; box-shadow: var(--shadow); padding: 24px 26px; min-width: 0; }
.ts-kick { display: flex; justify-content: space-between; align-items: baseline; gap: 10px; margin: 0 0 10px; }
.ts-label { font-size: 12.5px; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; color: var(--rust); }
.ts-when { font-size: 13.5px; font-weight: 600; color: var(--muted); }
.ts-chips { display: flex; flex-wrap: wrap; gap: 6px; margin: 0 0 14px; }
.ts-chips .chip { font-size: 12.5px; }
.ts-qtext { font-family: var(--sans, inherit); font-size: 20px; line-height: 1.45; font-weight: 700; margin: 0 0 14px; }
.ts-qtext code, .ts-x code, .ts-body code { font-size: .88em; background: var(--sand); padding: 1px 6px; border-radius: 6px; }
.ts-q .qc-code { margin: 0 0 14px; }
.ts-q .qc-opt { font-size: 16px; }
.ts-actions { margin-top: 16px; }
.ts-actions .btn[disabled] { opacity: .5; cursor: not-allowed; }
.ts-out:empty { display: none; }
.ts-out { margin-top: 14px; }
.ts-out .qc-fb { margin: 0 0 12px; }
.ts-lbl { font-size: 12px; font-weight: 700; letter-spacing: .1em; text-transform: uppercase; color: var(--muted); margin: 14px 0 4px; }
.ts-x, .ts-pnote { font-size: 16px; line-height: 1.6; }
.ts-x p, .ts-pnote p { margin: 0 0 8px; }
.ts-pnote { background: var(--sand); border-radius: 14px; padding: 2px 16px 8px; margin-top: 12px; }
.ts-rel { margin: 12px 0; font-weight: 600; }
.ts-rel a { color: var(--rust); }
.ts-tools { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; margin: 14px 0 6px; }
.ts-fbk { display: inline-flex; gap: 6px; align-items: center; color: var(--muted); font-size: 14px; }
.ts-tool { display: inline-flex; align-items: center; min-height: 36px; padding: 6px 14px; border-radius: 999px; border: 1.5px solid var(--line);
  background: var(--cream); color: var(--ink); font: inherit; font-size: 14px; font-weight: 600; cursor: pointer; text-decoration: none; }
.ts-tool:hover { border-color: var(--rust); }
.ts-tool[aria-pressed="true"] { border-color: var(--olive); background: #eef0e1; }
.ts-qshare { margin: 8px 0 4px; }
.ts-you { font-size: 14.5px; color: var(--muted); margin: 10px 0 0; }
.ts-you a { color: var(--rust); font-weight: 600; }
.ts-nojs { margin-top: 14px; }
.ts-nojs summary { cursor: pointer; font-weight: 700; color: var(--rust); }
.ts-i { padding-top: 0; overflow: hidden; }
.ts-img { display: block; margin: 0 -26px 16px; aspect-ratio: 1200 / 630; background: var(--sand); }
.ts-img img { display: block; width: 100%; height: 100%; object-fit: cover; }
.ts-ititle { font-family: var(--serif); font-size: 24px; line-height: 1.2; margin: 0 0 8px; }
.ts-ititle a { color: var(--ink); text-decoration: none; }
.ts-ititle a:hover { color: var(--rust); }
.ts-desc { font-size: 16px; line-height: 1.55; margin: 0 0 8px; }
.ts-from { font-size: 14px; color: var(--muted); margin: 0 0 14px; }
.ts-iact { margin-bottom: 12px; }
.ts-share .sh-bar, .ts-qshare .sh-bar { margin: 0; }
.ts-missed { margin-top: 30px; }
.ts-mhead { display: flex; justify-content: space-between; align-items: center; gap: 12px; margin-bottom: 6px; }
.ts-mh { font-family: var(--serif); font-size: 24px; margin: 0; }
.ts-row > .ts-slide { flex: 0 0 270px; }
.ts-slide { display: flex; flex-direction: column; gap: 8px; background: var(--paper); border-radius: 18px; padding: 16px 18px; box-shadow: var(--shadow);
  text-decoration: none; color: var(--ink); border: 1.5px solid transparent; transition: transform .16s ease, border-color .16s ease; }
.ts-slide:hover, .ts-slide:focus-visible { transform: translateY(-2px); border-color: var(--rust); }
.ts-slide small { font-size: 12.5px; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; color: var(--muted); }
.ts-sq { display: flex; flex-direction: column; gap: 6px; align-items: flex-start; }
.ts-sq strong { font-size: 15.5px; line-height: 1.4; }
.ts-si { font-size: 14px; color: var(--muted); line-height: 1.4; }
.ts-st { margin-top: auto; font-size: 13.5px; font-weight: 600; color: var(--rust); }
.ts-slide.is-done .ts-st { color: var(--olive); }
.ts-all { display: flex; flex-wrap: wrap; gap: 6px 18px; align-items: center; margin: 14px 0 0; }
.ts-first { color: var(--muted); font-size: 15px; }
.ts-none { background: var(--paper); border-radius: 18px; padding: 20px 24px; grid-column: 1 / -1; }
/* day, post and archive pages */
.ts-page { padding-top: 22px; padding-bottom: 64px; }
.ts-page h1 { font-size: clamp(30px, 3.6vw, 46px); margin: 8px 0 12px; line-height: 1.12; max-width: 920px; }
.ts-lede { font-size: 18px; color: var(--muted); max-width: 820px; }
.ts-sched { background: #f7ebc8; color: #6a4e0a; border-radius: 14px; padding: 12px 16px; font-weight: 600; max-width: 820px; }
.ts-sched[hidden] { display: none; }
.ts-daynav { display: flex; justify-content: space-between; gap: 12px; margin: 26px 0 0; max-width: 100%; font-weight: 600; }
.ts-daynav a { color: var(--rust); }
.ts-post .container > *:not(.crumbs) { max-width: 780px; }
.ts-meta { color: var(--muted); font-size: 15px; font-weight: 600; }
.ts-body { font-size: 18px; line-height: 1.7; }
.ts-body h2 { font-family: var(--serif); font-size: 26px; margin: 34px 0 10px; }
.ts-body pre { background: #2b2117; color: #f6ede1; padding: 18px 20px; border-radius: 14px; overflow-x: auto; font-size: 14.5px; line-height: 1.55; }
.ts-body pre code { background: none; padding: 0; color: inherit; }
.ts-refs h2 { font-size: 22px; margin: 34px 0 8px; }
.ts-also { margin-top: 24px; }
.ts-page:not(.ts-post) .ts-refs, .ts-page:not(.ts-post) .ts-meta { max-width: 820px; }
.ts-filters { display: grid; grid-template-columns: 2fr repeat(4, minmax(0, 1fr)); gap: 12px; align-items: end; margin: 18px 0 10px; }
.ts-filters label { display: flex; flex-direction: column; gap: 4px; font-size: 13px; font-weight: 700; color: var(--muted); min-width: 0; }
.ts-filters input, .ts-filters select { font: inherit; font-size: 15.5px; font-weight: 500; color: var(--ink); background: var(--paper); border: 1.5px solid var(--line);
  border-radius: 12px; padding: 10px 12px; min-height: 44px; width: 100%; }
.ts-filters input:focus, .ts-filters select:focus { outline: 2px solid var(--rust); outline-offset: 1px; }
.ts-count { color: var(--muted); font-weight: 600; margin: 6px 0 12px; }
.ts-list { list-style: none; padding: 0; margin: 0; display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 14px; }
.ts-item a { display: flex; flex-direction: column; gap: 8px; height: 100%; background: var(--paper); border-radius: 16px; padding: 16px 18px; box-shadow: var(--shadow);
  color: var(--ink); text-decoration: none; border: 1.5px solid transparent; }
.ts-item a:hover, .ts-item a:focus-visible { border-color: var(--rust); }
.ts-item-top { display: flex; justify-content: space-between; gap: 8px; font-size: 13px; color: var(--muted); font-weight: 600; }
.ts-type { font-size: 11.5px; font-weight: 700; letter-spacing: .1em; text-transform: uppercase; color: var(--rust); }
.ts-type-insight, .ts-type-post { color: var(--olive); }
.ts-item strong { font-size: 16px; line-height: 1.4; }
.ts-item-meta { margin-top: auto; font-size: 13.5px; color: var(--muted); }
.ts-empty .text-link { background: none; border: 0; font: inherit; color: var(--rust); cursor: pointer; padding: 0; text-decoration: underline; }
.ts-empty[hidden], .ts-morewrap [hidden] { display: none; }
.ts-morewrap { text-align: center; margin-top: 20px; }
@media (max-width: 1000px) { .ts-grid { grid-template-columns: 1fr; } .ts-filters { grid-template-columns: 1fr 1fr; } .ts-f-search { grid-column: 1 / -1; }
  .ts-list { grid-template-columns: 1fr 1fr; } }
@media (max-width: 600px) { .ts-card { padding: 18px 18px; border-radius: 18px; } .ts-img { margin: 0 -18px 14px; } .ts-qtext { font-size: 18px; }
  .ts-list { grid-template-columns: 1fr; } .ts-row > .ts-slide { flex-basis: 80vw; } .ts-kick { flex-wrap: wrap; } .ts-body { font-size: 17px; } }
'''
