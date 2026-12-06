"""Question-bank pages: questions/<bank>/<slug>/index.html plus a hub at questions/<bank>/index.html.

Called from build_site.py with its globals (head, header, footer, ld, breadcrumb_ld, ...). Pages use
<base href="/"> so the site's root-relative links (index.html, assets/...) work from nested folders.
"""
import html, json, os, re

LEVEL_CLASS = {'Beginner': 'lvl-1', 'Intermediate': 'lvl-2', 'Advanced': 'lvl-3', 'Architect': 'lvl-4'}

SQL_KEYWORDS = sorted(set('''select from where group by order having join inner left right full outer cross on
as and or not in exists is null case when then else end with recursive over partition rows range between
unbounded preceding following current row distinct union all limit offset insert into values create table
replace update set delete merge matched qualify filter cast interval index explain query plan date
desc asc count sum avg min max lag lead rank dense_rank row_number first_value last_value coalesce nullif
generate_series date_trunc strftime round'''.split()), key=len, reverse=True)
_TOKEN = re.compile(r"(--[^\n]*)|('(?:[^']|'')*')|\b(" + '|'.join(SQL_KEYWORDS) + r")\b", re.I)

def highlight_sql(code):
    """Tiny build-time highlighter: comments, strings, keywords. Escapes everything else."""
    out, pos = [], 0
    for m in _TOKEN.finditer(code):
        out.append(html.escape(code[pos:m.start()]))
        tok = html.escape(m.group(0))
        cls = 'c' if m.group(1) else 's' if m.group(2) else 'k'
        out.append(f'<span class="{cls}">{tok}</span>')
        pos = m.end()
    out.append(html.escape(code[pos:]))
    return ''.join(out)

def code_block(code, lang='SQL'):
    return (f'<div class="qa-code"><span class="qa-lang">{lang}</span>'
            f'<pre><code>{highlight_sql(code)}</code></pre></div>')

def result_block(r):
    if 'error' in r:
        return f'<div class="qa-out qa-error"><span class="qa-lang">Error</span><pre>{html.escape(r["error"])}</pre></div>'
    if 'plan' in r:
        return f'<div class="qa-out"><span class="qa-lang">Query plan</span><pre>{html.escape(r["plan"])}</pre></div>'
    if not r['rows']:
        return '<div class="qa-out"><span class="qa-lang">Result</span><pre>(no rows)</pre></div>'
    head = ''.join(f'<th>{html.escape(c)}</th>' for c in r['cols'])
    body = ''.join('<tr>' + ''.join(f'<td>{html.escape(v)}</td>' for v in row) + '</tr>' for row in r['rows'])
    return (f'<div class="qa-out"><span class="qa-lang">Result</span>'
            f'<div class="qa-table"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div></div>')

def strip(x):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', x))).strip()

def build(ns, bank='sql', bank_title='SQL', questions=None, outputs=None, track_slug='interview-prep'):
    head, header, footer, ld, breadcrumb_ld = ns['head'], ns['header'], ns['footer'], ns['ld'], ns['breadcrumb_ld']
    SITE, BASE_URL, ORG, TRACK, url = ns['SITE'], ns['BASE_URL'], ns['ORG'], ns['TRACK'], ns['url']
    write, git_date = ns['write'], ns['git_date']
    import datetime, subprocess
    import share

    def first_published(rel):
        """Date of the commit that added the page (its publication date); today for a page not committed yet."""
        try:
            out = subprocess.run(['git', 'log', '--diff-filter=A', '--format=%cs', '--', rel], cwd=ns['ROOT'],
                                 capture_output=True, text=True, timeout=30).stdout.split()
        except Exception:
            out = []
        return out[-1] if out else datetime.date.today().isoformat()
    track = TRACK[track_slug]
    by_slug = {q['slug']: q for q in questions}
    hub = f'questions/{bank}/'
    hub_name = f'{bank_title} interview questions'
    pages = []

    def page_url(q):
        return f'{hub}{q["slug"]}/'

    def finish(doc, page):
        # root-relative links everywhere; the skip link must stay on this page
        doc = doc.replace('<head>\n', '<head>\n<base href="/">\n', 1)
        return doc.replace('href="#main"', f'href="{page}#main"')

    for i, q in enumerate(questions):
        page = page_url(q)
        res = outputs[q['slug']]
        title_plain = strip(q['q'])
        desc = strip(q['short'])
        if len(desc) > 155:
            desc = desc[:152].rsplit(' ', 1)[0] + '…'
        crumbs = [('Home', ''), (track['name'], f'{track_slug}.html'), (hub_name, hub), (title_plain, page)]
        art = {'@context': 'https://schema.org', '@type': 'TechArticle', 'headline': title_plain[:110],
               'description': desc, 'url': BASE_URL + page, 'mainEntityOfPage': BASE_URL + page,
               'inLanguage': 'en', 'proficiencyLevel': q['level'], 'about': q['topic'],
               'author': ORG, 'publisher': ORG, 'datePublished': first_published(page + 'index.html'),
               'image': f'{BASE_URL}{share.OG_DIR}/{share.key_for(page)}.png'}
        examples = []
        for ex, r in zip(q['examples'], res):
            examples.append(f'<h3>{html.escape(ex["title"])}</h3>{code_block(ex["sql"])}{result_block(r)}')
        engine = 'SQLite (built into Python)' if q.get('engine') == 'sqlite' else 'DuckDB'
        related = ''.join(
            f'<a class="qa-rel" href="{page_url(by_slug[s])}"><span class="lvl {LEVEL_CLASS[by_slug[s]["level"]]}">'
            f'{by_slug[s]["level"]}</span><strong>{by_slug[s]["q"]}</strong></a>'
            for s in q['related'] if s in by_slug)
        prev_q, next_q = questions[i - 1] if i else None, questions[i + 1] if i + 1 < len(questions) else None
        pn = ''.join([
            f'<a class="qa-pn" href="{page_url(prev_q)}"><small>Previous</small>{prev_q["q"]}</a>' if prev_q else '<span></span>',
            f'<a class="qa-pn qa-next" href="{page_url(next_q)}"><small>Next</small>{next_q["q"]}</a>' if next_q else '<span></span>'])
        gfile, ganchor = q['guide']
        page_json = json.dumps({'kind': 'question', 'url': page, 'title': title_plain, 'track': track['key']},
                               ensure_ascii=False).replace('</', '<\\/')
        body = f"""
<main id="main" class="qa">
  <div class="container qa-wrap">
    <nav class="crumbs" aria-label="Breadcrumb"><a href="index.html">Home</a><span aria-hidden="true">/</span><a href="{track_slug}.html">{track['name']}</a><span aria-hidden="true">/</span><a href="{hub}">{hub_name}</a></nav>
    <div class="qa-meta"><span class="lvl {LEVEL_CLASS[q['level']]}">{q['level']}</span><span class="qa-topic">{q['topic']}</span></div>
    <h1 class="display qa-title">{q['q']}</h1>
    <div class="qa-acts"><button type="button" class="qa-act" data-act="done" aria-pressed="false" hidden>Mark as done</button><button type="button" class="qa-act" data-act="bm" aria-pressed="false" hidden>Bookmark</button></div>
    <script>window.MT_PAGE = {page_json};</script>

    <section class="qa-scenario" aria-labelledby="h-scenario"><h2 id="h-scenario">Scenario</h2><p>{q['scenario']}</p></section>

    <details class="qa-answer">
      <summary><span>Interview answer</span><small>Try answering first, then reveal</small></summary>
      <p>{q['short']}</p>
    </details>

    <section aria-labelledby="h-explain"><h2 id="h-explain">Explanation</h2>{''.join(f'<p>{p}</p>' for p in q['explain'])}</section>

    <section aria-labelledby="h-example"><h2 id="h-example">Worked example</h2>
      <p class="qa-note">Run on {engine} when this page was built; the results shown are the real output.</p>
      <details class="qa-data"><summary>Sample data</summary>{code_block(q['setup'])}</details>
      {''.join(examples)}
      {f'<p>{q["after"]}</p>' if q.get('after') else ''}
    </section>

    <section aria-labelledby="h-prod"><h2 id="h-prod">In production</h2><ul>{''.join(f'<li>{x}</li>' for x in q['production'])}</ul></section>
    <section aria-labelledby="h-mistakes"><h2 id="h-mistakes">Common mistakes</h2><ul class="qa-mistakes">{''.join(f'<li>{x}</li>' for x in q['mistakes'])}</ul></section>
    <section aria-labelledby="h-related"><h2 id="h-related">Related questions</h2><div class="qa-rels">{related}</div></section>

    <p class="qa-guide">More on this topic in the <a href="{url(gfile)}#{ganchor}">{html.escape(gfile.replace(' Reference.html', ''))} guide</a>, or browse <a href="{hub}">all {bank_title} questions</a>.</p>
    <nav class="qa-pns" aria-label="More questions">{pn}</nav>
  </div>
</main>"""
        doc = head(f'{title_plain} · {bank_title} · {SITE}', desc, page=page,
                   ld_html=ld(art) + ld(breadcrumb_ld(crumbs))) + f'\n<body data-track="{track["key"]}">\n{header(track_slug)}{body}\n{footer()}'
        write(f'{hub}{q["slug"]}/index.html', finish(doc, page))
        pages.append((page, 'tools/qbank_sql.py'))

    # ---------------------------------------------------------------- hub
    levels = [lv for lv in LEVEL_CLASS if any(q['level'] == lv for q in questions)]
    filters = ''.join(f'<button type="button" class="qa-filter" data-level="{lv}" aria-pressed="false">{lv}</button>' for lv in levels)
    topics = []
    for q in questions:
        if q['topic'] not in topics:
            topics.append(q['topic'])
    groups = ''.join(
        f'<section class="qa-group"><h2>{t}</h2><ul class="qa-list">' + ''.join(
            f'<li data-level="{q["level"]}"><a href="{page_url(q)}"><span class="lvl {LEVEL_CLASS[q["level"]]}">{q["level"]}</span>'
            f'<span>{q["q"]}</span></a></li>' for q in questions if q['topic'] == t) + '</ul></section>'
        for t in topics)
    hub_desc = (f'{len(questions)} {bank_title} interview questions, each with a scenario, an interview-ready answer, '
                f'a detailed explanation, tested code with real output, production notes and common mistakes.')
    hub_ld = {'@context': 'https://schema.org', '@type': 'CollectionPage', 'name': hub_name, 'description': hub_desc,
              'url': BASE_URL + hub,
              'mainEntity': {'@type': 'ItemList', 'itemListElement': [
                  {'@type': 'ListItem', 'position': n + 1, 'url': BASE_URL + page_url(q), 'name': strip(q['q'])}
                  for n, q in enumerate(questions)]}}
    body = f"""
<main id="main" class="qa">
  <div class="container qa-wrap">
    <nav class="crumbs" aria-label="Breadcrumb"><a href="index.html">Home</a><span aria-hidden="true">/</span><a href="{track_slug}.html">{track['name']}</a></nav>
    <span class="kicker">Question bank</span>
    <h1 class="display qa-title">{bank_title} interview questions</h1>
    <p class="lead">{hub_desc}</p>
    <div class="qa-filters" role="group" aria-label="Filter by level"><button type="button" class="qa-filter" data-level="" aria-pressed="true">All</button>{filters}</div>
    {groups}
    <p class="qa-guide">Prefer one long read? The <a href="{url('SQL Interview Questions Reference.html')}">SQL Interview Questions guide</a> covers {bank_title} traps topic by topic.</p>
  </div>
</main>"""
    doc = head(f'{hub_name} with answers · {SITE}', hub_desc, page=hub,
               ld_html=ld(hub_ld) + ld(breadcrumb_ld([('Home', ''), (track['name'], f'{track_slug}.html'), (hub_name, hub)]))) + \
          f'\n<body data-track="{track["key"]}">\n{header(track_slug)}{body}\n{footer()}'
    write(f'{hub}index.html', finish(doc, hub))
    pages.insert(0, (hub, 'tools/qbank_sql.py'))

    search = [dict(title=strip(q['q']), desc=f'{q["level"]} · {q["topic"]}', topics=[q['topic'], q['level'], bank_title],
                   url=page_url(q), track=hub_name, key=track['key'], q=1) for q in questions]
    return pages, search
