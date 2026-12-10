"""Content sharing: per-page social cards, share buttons, a post generator, feedback and a promotion page.

Everything is static and free:
  - every public page gets its own Open Graph / Twitter image, assets/og/<key>.png (1200x630), drawn at build time by
    tools/og_render.mjs in headless Edge from an HTML template that uses the site's own fonts and colours;
  - the share buttons use the platforms' public share URLs (no API, no account to connect);
  - suggested posts come from fixed templates and the page's own title and description (no AI);
  - analytics are GoatCounter events with the public page path only, nothing about the visitor.

build_site.py calls info() for every page head, then write_outputs() once all pages are written.
"""
import hashlib, html, json, os, re, shutil, subprocess, urllib.parse

# the feedback API (tools/feedback-worker); empty = vote counts off (local copies). MT_FEEDBACK_API overrides it for testing.
FEEDBACK_API = os.environ.get('MT_FEEDBACK_API', 'https://mitechshots-feedback.mitechshots.workers.dev')
CARD_V = '3'           # bump to redraw every card after changing the template in og_render.mjs
OG_DIR = 'assets/og'

# kind -> (label on the card and in the post, call to action at the end of the post)
KINDS = {
    'home':       ('Free learning platform', 'Start learning for free on MiTechShots.'),
    'topic':      ('Learning track', 'Explore the complete track for free on MiTechShots.'),
    'guide':      ('Study guide', 'Read the complete guide for free on MiTechShots.'),
    'roadmap':    ('Career roadmap', 'Follow the free roadmap on MiTechShots.'),
    'cert':       ('Certification prep', 'Prepare for free on MiTechShots. Unofficial and independent.'),
    'quiz':       ('Technical quiz', 'Test yourself for free on MiTechShots.'),
    'challenge':  ('Production challenge', 'Try the challenge for free on MiTechShots.'),
    'question':   ('Interview question', 'Read the full answer for free on MiTechShots.'),
    'exercise':   ('Hands-on exercise', 'Solve it in your browser for free on MiTechShots.'),
    'calculator': ('Engineering calculator', 'Try the calculator for free on MiTechShots.'),
    'course':     ('Free course', 'Learn for free on MiTechShots.'),
    'hub':        ('Free practice', 'Practise for free on MiTechShots.'),
    'dailyq':     ('Question of the Day', 'Answer it for free on MiTechShots.'),
    'post':       ('Tech Shot', 'Read the full Tech Shot for free on MiTechShots.'),
}

# small 24x24 stroke icons drawn large on the card
ICONS = {
    'bolt': '<path d="M13 2L4 14h7l-1 8 9-12h-7z"/>',
    'database': '<ellipse cx="12" cy="5" rx="8" ry="3"/><path d="M4 5v6c0 1.7 3.6 3 8 3s8-1.3 8-3V5"/><path d="M4 11v6c0 1.7 3.6 3 8 3s8-1.3 8-3v-6"/>',
    'cloud': '<path d="M7 18h10a4 4 0 0 0 .6-7.96A6 6 0 0 0 6.1 9.5 4.25 4.25 0 0 0 7 18z"/>',
    'stream': '<path d="M3 7c3 0 3-2 6-2s3 2 6 2 3-2 6-2"/><path d="M3 12c3 0 3-2 6-2s3 2 6 2 3-2 6-2"/><path d="M3 17c3 0 3-2 6-2s3 2 6 2 3-2 6-2"/>',
    'code': '<path d="M8 6l-6 6 6 6"/><path d="M16 6l6 6-6 6"/>',
    'table': '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 10h18M3 15h18M9 4v16"/>',
    'sparkle': '<path d="M12 3l1.8 5.2L19 10l-5.2 1.8L12 17l-1.8-5.2L5 10l5.2-1.8z"/><path d="M19 15l.8 2.2L22 18l-2.2.8L19 21l-.8-2.2L16 18l2.2-.8z"/>',
    'layers': '<path d="M12 3l9 5-9 5-9-5z"/><path d="M3 13l9 5 9-5"/>',
    'gear': '<circle cx="12" cy="12" r="3"/><path d="M12 2v3M12 19v3M4.2 4.2l2.1 2.1M17.7 17.7l2.1 2.1M2 12h3M19 12h3M4.2 19.8l2.1-2.1M17.7 6.3l2.1-2.1"/>',
    'flow': '<circle cx="5" cy="6" r="2"/><circle cx="19" cy="6" r="2"/><circle cx="12" cy="18" r="2"/><path d="M7 6h10M6 8l5 8M18 8l-5 8"/>',
    'map': '<path d="M9 4L3 6v14l6-2 6 2 6-2V4l-6 2z"/><path d="M9 4v14M15 6v14"/>',
    'badge': '<circle cx="12" cy="9" r="6"/><path d="M8.5 14L7 22l5-3 5 3-1.5-8"/>',
    'question': '<circle cx="12" cy="12" r="9"/><path d="M9.5 9a2.5 2.5 0 1 1 3.5 2.3c-.7.3-1 .9-1 1.7v.5"/><path d="M12 17h.01"/>',
    'calc': '<rect x="5" y="3" width="14" height="18" rx="2"/><path d="M8 7h8M8 12h.01M12 12h.01M16 12h.01M8 16h.01M12 16h.01M16 16h.01"/>',
    'book': '<path d="M4 5a2 2 0 0 1 2-2h13v16H6a2 2 0 0 0-2 2z"/><path d="M4 19V5"/><path d="M9 7h6"/>',
    'wrench': '<path d="M14.7 6.3a4 4 0 0 0-5.4 5.4L3 18l3 3 6.3-6.3a4 4 0 0 0 5.4-5.4l-2.6 2.6-2.4-.6-.6-2.4z"/>',
}

# site palette only (site.css tokens): tile colour behind the card icon, and the icon colour on it
RUST, PLUM, OLIVE, MUSTARD, CLAY, COFFEE = '#a9471f', '#5e4580', '#59632c', '#f2c14e', '#c25b2f', '#2b2117'

# (pattern over title + path, technology, hashtags, icon, tile colour, hook used for guides)
TECHS = [
    (r'pyspark|pyflink', 'PySpark', '#PySpark #ApacheSpark', 'bolt', RUST,
     'Writing PySpark that has to hold up in production?'),
    (r'spark.*tun|tun.*spark|cluster sizing', 'Apache Spark', '#ApacheSpark #PySpark #PerformanceTuning', 'bolt', RUST,
     'Are your Spark jobs running slower than expected?'),
    (r'spark', 'Apache Spark', '#ApacheSpark #PySpark', 'bolt', RUST,
     'Are your Spark jobs slower or more fragile than they should be?'),
    (r'databricks|delta lake|unity catalog|\bdelta\b|\bdbx\b', 'Databricks', '#Databricks #DeltaLake #Lakehouse', 'layers', CLAY,
     'Building pipelines on Databricks?'),
    (r'iceberg|hudi', 'Open table formats', '#ApacheIceberg #Lakehouse', 'layers', CLAY,
     'Choosing a table format for your lakehouse?'),
    (r'kafka|kinesis|stream|\bmsk\b|flink', 'Streaming', '#ApacheKafka #StreamProcessing', 'stream', COFFEE,
     'Running real-time pipelines that must not lose or duplicate events?'),
    (r'airflow|step functions|orchestrat', 'Orchestration', '#ApacheAirflow #Orchestration', 'flow', PLUM,
     'Are your pipelines held together by schedules and hope?'),
    (r'generative|genai|gen-ai|\bllm|\brag\b|\bai\b', 'Generative AI', '#GenerativeAI #LLM #AIEngineering', 'sparkle', PLUM,
     'Putting LLMs into real data products?'),
    (r'machine learning', 'Machine learning', '#MachineLearning #MLOps', 'sparkle', PLUM,
     'Getting machine learning models out of notebooks and into production?'),
    (r'\bsql\b|sql-', 'SQL', '#SQL #Analytics', 'table', PLUM,
     'Think you know SQL well? Interviews and production data say otherwise.'),
    (r'python', 'Python', '#Python', 'code', OLIVE,
     'Writing Python for data pipelines, not just notebooks?'),
    (r'\baws\b|athena|glue|lambda|redshift|\bs3\b|dynamodb|\bemr\b|\brds\b|aurora|\bsqs\b|\bsns\b|eventbridge|cloudformation|\bdms\b|solutions architect',
     'AWS', '#AWS #CloudComputing', 'cloud', MUSTARD,
     'Building data platforms on AWS?'),
    (r'azure|cloud', 'Cloud', '#CloudComputing #Azure', 'cloud', MUSTARD, 'Moving data workloads to the cloud?'),
    (r'kubernetes|devops|jenkins|\bgit\b|ci/cd', 'DevOps', '#DevOps #DataOps', 'gear', COFFEE,
     'Shipping data pipelines the way software teams ship code?'),
    (r'hadoop|hdfs', 'Hadoop', '#Hadoop #BigData', 'database', COFFEE, 'Still running Hadoop, or moving off it?'),
    (r'mongodb|database systems|\bdbms\b', 'Databases', '#Databases #NoSQL', 'database', OLIVE,
     'Do you know what your database is doing under the hood?'),
    (r'\bdbt\b', 'dbt', '#dbt #AnalyticsEngineering', 'flow', OLIVE, 'Using dbt for your transformations?'),
    (r'architect|architecture|system design|modell?ing|warehous|data lake|incremental|migration', 'Data architecture',
     '#DataArchitecture #SystemDesign', 'layers', OLIVE, 'Designing a data platform that will still make sense in five years?'),
    (r'dsa|algorithm', 'Algorithms', '#DSA #CodingInterview', 'code', OLIVE, 'Preparing for coding rounds as a data engineer?'),
]
DEFAULT_TECH = ('Data engineering', '#DataEngineering', 'database', RUST, 'Learning data engineering?')

KIND_ICON = {'home': 'book', 'roadmap': 'map', 'cert': 'badge', 'quiz': 'question', 'calculator': 'calc', 'challenge': 'wrench',
             'dailyq': 'question'}


def key_for(page):
    p = urllib.parse.unquote(page)
    p = re.sub(r'(?:^|/)index\.html$', '', p)
    p = re.sub(r'\.html$', '', p).strip('/')
    return re.sub(r'[^a-z0-9]+', '-', p.lower()).strip('-') or 'home'


def kind_for(page, track_slugs):
    p = urllib.parse.unquote(page)
    if p in ('', 'index.html'):
        return 'home'
    if p.endswith('.html') and '/' not in p:
        return 'topic' if p[:-5] in track_slugs else 'guide'
    first = p.split('/')[0]
    if first == 'roadmaps':
        return 'roadmap'
    if first == 'certifications':
        return 'cert'
    if first == 'quizzes':
        return 'quiz'
    if first == 'challenges':
        return 'challenge'
    if first == 'questions':
        return 'question'
    if first == 'courses':
        return 'course'
    if first == 'daily-tech-shots':     # hub, one page per day (a question), one per original post
        rest = p.split('/')[1] if p.count('/') > 1 else ''
        return 'hub' if not rest else 'dailyq' if re.match(r'\d{4}-\d\d-\d\d$', rest) else 'post'
    if first == 'practice':
        if 'exercises' in p:
            return 'exercise'
        if 'sizing' in p:
            return 'calculator'
        return 'hub' if p == 'practice/' else 'quiz'
    return 'hub'


def tech_for(text):
    t = text.lower()
    for pat, name, tags, ic, tile, hook in TECHS:
        if re.search(pat, t):
            return name, tags, ic, tile, hook
    return DEFAULT_TECH


def clean_title(title, page):
    t = html.unescape(title).split(' · ')[0].strip()
    t = re.sub(r'\s*[:,]\s*free( study plan)?$', '', t)
    t = re.sub(r' with answers$', '', t)
    if not page or page == 'index.html':
        t = 'Data engineering, cloud and AI, explained in depth'
    return t


def subtitle(desc, n=150):
    d = html.unescape(desc).strip()
    first = re.split(r'(?<=[.!?])\s', d)[0]
    s = first if 40 <= len(first) <= n else d
    if len(s) > n:
        s = s[:n].rsplit(' ', 1)[0].rstrip(',;:') + '…'
    return s


def topic_tags(text):
    t = text.lower()
    extra = []
    for pat, tag in ((r'tun|performance|optimi', '#PerformanceTuning'), (r'interview', '#InterviewPrep'),
                     (r'certif|exam', '#Certification'), (r'roadmap|career', '#CareerGrowth'), (r'system design', '#SystemDesign'),
                     (r'quiz', '#TechQuiz')):
        if re.search(pat, t):
            extra.append(tag)
    return extra


def info(page, title, desc, track_slugs):
    kind = kind_for(page, track_slugs)
    clean = clean_title(title, page)
    tech, tags, ic, tile, hook = (DEFAULT_TECH if kind == 'home' else tech_for(clean + ' ' + urllib.parse.unquote(page)))
    label, cta = KINDS[kind]
    t = html.unescape(clean)
    if kind == 'quiz':
        hook = f'How well do you really know {tech}?' if tech != 'Data engineering' else 'How well do you really know data engineering?'
    elif kind == 'roadmap':
        hook = f'Not sure what to learn next? Here is a step-by-step plan: {t}.'
    elif kind == 'cert':
        hook = f'Preparing for {t.replace(" study plan", "")}?'
    elif kind == 'challenge':
        hook = f'A production problem every data engineer meets sooner or later: {t}.'
    elif kind == 'question':
        hook = f'A {tech} interview question that trips people up: {t}'
    elif kind == 'exercise':
        hook = f'Can you solve this {tech} problem? {t}'
    elif kind == 'dailyq':
        hook = f'Can you answer today\'s {tech} question? No peeking at the explanation.'
    elif kind == 'post':
        hook = f'A quick Tech Shot for data engineers: {t}.'
    elif kind == 'home':
        hook = 'Learning data engineering, cloud or AI?'
    elif kind in ('topic', 'hub'):
        hook = f'{hook} Here is a free place to start.' if kind == 'topic' else 'Reading is not enough. Practice is where it sticks.'
    hashtags = ' '.join(dict.fromkeys((tags + ' #DataEngineering ' + ' '.join(topic_tags(clean + ' ' + page)) + ' #MiTechShots').split()))
    key = key_for(page)
    cat = f'{tech} · {label}' if kind not in ('home',) else 'Free learning platform'
    return {
        'page': page, 'key': key, 'kind': kind, 'title': t, 'desc': html.unescape(desc).strip(), 'sub': subtitle(desc),
        'tech': tech, 'label': label, 'cat': cat, 'tags': hashtags, 'hook': hook, 'cta': cta,
        'icon': ICONS[KIND_ICON.get(kind, ic)], 'tile': tile, 'img': f'{OG_DIR}/{key}.png',
    }


def card_hash(c):
    return hashlib.md5(json.dumps([CARD_V, c['title'], c['cat'], c['sub'], c['icon'], c['tile']], ensure_ascii=False)
                       .encode('utf-8')).hexdigest()[:12]


def meta_json(c):
    """What the share buttons need beyond the og: tags."""
    return json.dumps({'k': c['kind'], 'l': c['label'], 'c': c['tech'], 'p': c['key'], 'g': c['tags'], 'h': c['hook'], 'a': c['cta']},
                      ensure_ascii=False, separators=(',', ':'))


def render_cards(root, cards, log=print):
    """Draw the changed cards with tools/og_render.mjs; any card still missing gets a copy of the site-wide image."""
    os.makedirs(os.path.join(root, OG_DIR), exist_ok=True)
    spec = [{'key': c['key'], 'title': c['title'], 'cat': c['cat'], 'sub': c['sub'], 'icon': c['icon'],
             'tile': c['tile'], 'hash': card_hash(c)} for c in cards]
    spec_path = os.path.join(root, 'tools', 'og_cards.json')
    with open(spec_path, 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(spec, fh, ensure_ascii=False, indent=0)
    script = os.path.join(root, 'tools', 'og_render.mjs')
    if os.environ.get('MT_NO_OG') != '1':
        try:
            r = subprocess.run(['node', script, root], capture_output=True, text=True, timeout=1800)
            log((r.stdout.strip().splitlines() or ['og cards: no output'])[-1])
            if r.returncode:
                log('og cards: renderer failed: ' + r.stderr.strip()[-400:])
        except Exception as e:     # no node or no Edge: the pages still get a valid (site-wide) image
            log(f'og cards: renderer not run ({e})')
    missing = 0
    for c in cards:
        p = os.path.join(root, c['img'])
        if not os.path.exists(p):
            shutil.copyfile(os.path.join(root, 'assets', 'og-image.png'), p)
            missing += 1
    if missing:
        log(f'og cards: {missing} cards use the site-wide image until the renderer runs')
    keep = {c['key'] + '.png' for c in cards}
    for f in os.listdir(os.path.join(root, OG_DIR)):
        if f.endswith('.png') and f not in keep:
            os.remove(os.path.join(root, OG_DIR, f))


def catalog(cards, dates):
    """assets/share-catalog.json for the promotion page: public pages only."""
    return json.dumps([{'u': c['page'], 't': c['title'], 'd': c['desc'], 'k': c['label'], 'kk': c['kind'], 'c': c['tech'],
                        'g': c['tags'], 'h': c['hook'], 'a': c['cta'], 'i': c['img'], 'm': dates.get(c['page'], '')}
                       for c in cards], ensure_ascii=False, separators=(',', ':'))


# ------------------------------------------------------------------------------------------------ front end
SVG = ('<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" '
       'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">')

SHARE_CSS = r'''
/* sharing and feedback (share.py) */
.sh-bar { display: flex; flex-wrap: wrap; align-items: center; gap: 8px; margin: 16px 0 18px; font-family: var(--sans, 'DM Sans', system-ui, sans-serif); }
.sh-lbl { font-size: 12px; font-weight: 700; letter-spacing: .1em; text-transform: uppercase; color: var(--muted, #66594a); margin-right: 2px; }
.sh-b { display: inline-flex; align-items: center; gap: 7px; box-sizing: border-box; height: 38px; margin: 0; padding: 0 14px; border-radius: 999px;
  border: 1.5px solid var(--line, #e3d3bd); background: var(--paper, #fcf8f2); color: var(--ink, #2f2619);
  font: 700 13.5px var(--sans, 'DM Sans', system-ui, sans-serif); text-decoration: none; cursor: pointer; line-height: 1; }
.sh-b:hover, .sh-b:focus-visible { border-color: var(--rust, #a9471f); color: var(--rust, #a9471f); }
.sh-b:focus-visible, .sh-sec:focus-visible, .sh-menu a:focus-visible, .sh-menu button:focus-visible { outline: 3px solid var(--rust, #a9471f); outline-offset: 2px; }
.sh-b.sh-pri { background: var(--rust, #a9471f); border-color: var(--rust, #a9471f); color: #fff; }
.sh-b.sh-pri:hover, .sh-b.sh-pri:focus-visible { background: var(--rust-dark, #8a3716); color: #fff; }
.sh-b svg { flex: none; }
.sh-more { position: relative; }
.sh-menu { position: absolute; z-index: 60; top: calc(100% + 6px); left: 0; min-width: 210px; padding: 6px; background: var(--paper, #fcf8f2);
  border: 1px solid var(--line, #e3d3bd); border-radius: 14px; box-shadow: 0 12px 34px rgba(47,38,25,.16); }
.sh-menu[hidden] { display: none; }
.sh-menu a, .sh-menu button { display: block; width: 100%; text-align: left; padding: 9px 12px; border: 0; border-radius: 9px; background: none;
  color: var(--ink, #2f2619); font: 600 14.5px var(--sans, 'DM Sans', system-ui, sans-serif); text-decoration: none; cursor: pointer; }
.sh-menu a:hover, .sh-menu button:hover { background: var(--sand, #efe3d2); }
.sh-menu hr { border: 0; border-top: 1px solid var(--line, #e3d3bd); margin: 5px 4px; }
.sh-toast { position: fixed; z-index: 200; left: 50%; bottom: 24px; transform: translateX(-50%); max-width: calc(100vw - 32px);
  background: var(--coffee, #2b2117); color: #fff; padding: 12px 18px; border-radius: 12px; font: 600 14.5px var(--sans, 'DM Sans', system-ui, sans-serif);
  box-shadow: 0 10px 30px rgba(0,0,0,.25); }
.sh-toast a { color: #f2c14e; margin-left: 10px; }
#mt-meta .sh-bar { display: inline-flex; margin: 0 0 0 14px; vertical-align: middle; }
#mt-meta .sh-lbl { display: none; }
/* section links in guides */
.sh-sec { display: inline-flex; vertical-align: middle; margin-left: 10px; padding: 4px; border: 0; border-radius: 8px; background: none;
  color: var(--muted, #66594a); cursor: pointer; opacity: .35; }
h2:hover > .sh-sec, h3:hover > .sh-sec, .sh-sec:focus-visible { opacity: 1; }
.sh-sec:hover { color: var(--rust, #a9471f); opacity: 1; }
@media (hover: none) { .sh-sec { opacity: .7; } }
/* end of article */
.sh-end { margin: 48px 0 8px; padding: 26px 28px; border: 1px solid var(--line, #e3d3bd); border-radius: var(--radius, 22px);
  background: var(--paper, #fcf8f2); font-family: var(--sans, 'DM Sans', system-ui, sans-serif); color: var(--ink, #2f2619); }
.sh-end .sh-h { font: 800 24px var(--serif, 'Fraunces', Georgia, serif); margin: 0 0 12px; color: var(--ink, #2f2619); }
.sh-fb { display: flex; flex-wrap: wrap; align-items: center; gap: 10px; }
.sh-fb .sh-h { margin: 0 8px 0 0; }
.sh-fb .sh-b[aria-pressed="true"] { background: var(--rust, #a9471f); border-color: var(--rust, #a9471f); color: #fff; }
.sh-fb-msg { flex-basis: 100%; margin: 4px 0 0; color: var(--muted, #66594a); font-size: 15px; min-height: 1em; }
.sh-fb-msg.is-err { color: var(--rust, #a9471f); font-weight: 600; }
.sh-n { margin-left: 6px; padding-left: 8px; border-left: 1px solid currentColor; font-weight: 700; font-variant-numeric: tabular-nums; opacity: .9; }
.sh-n[hidden] { display: none; }
.sh-fb .sh-b:disabled { opacity: .6; cursor: progress; }
.sh-retry { margin-left: 4px; background: none; border: 0; padding: 0; font: inherit; font-weight: 700; color: var(--rust, #a9471f); text-decoration: underline; cursor: pointer; }
.sh-fb-c { display: inline-flex; gap: 6px; }
.sh-fb-c .sh-fb-l { color: var(--muted, #66594a); font-size: 14px; }
.sh-fb-c .sh-fb-msg { font-size: 14px; }
.sh-end-share { margin-top: 18px; padding-top: 18px; border-top: 1px solid var(--line, #e3d3bd); }
.sh-end-share p { margin: 0; font-weight: 700; font-size: 16px; }
.sh-end-share .sh-bar { margin-top: 10px; }
/* post dialog */
.sh-dlg { width: min(720px, calc(100vw - 24px)); max-height: calc(100vh - 32px); padding: 0; border: 0; border-radius: 20px;
  background: var(--cream, #f6ede1); color: var(--ink, #2f2619); box-shadow: 0 24px 70px rgba(0,0,0,.3); font-family: var(--sans, 'DM Sans', system-ui, sans-serif); }
.sh-dlg::backdrop { background: rgba(43,33,23,.55); }
.sh-dlg-in { padding: 22px 24px 24px; }
.sh-dlg-top { display: flex; justify-content: space-between; align-items: center; gap: 12px; margin-bottom: 14px; }
.sh-dlg-top h2 { font: 800 24px var(--serif, 'Fraunces', Georgia, serif); margin: 0; }
.sh-x { border: 0; background: none; font-size: 28px; line-height: 1; cursor: pointer; color: var(--muted, #66594a); padding: 4px 8px; border-radius: 8px; }
.sh-card { display: block; border: 1px solid var(--line, #e3d3bd); border-radius: 14px; overflow: hidden; background: var(--paper, #fcf8f2); }
.sh-card img { display: block; width: 100%; height: auto; aspect-ratio: 1200 / 630; background: var(--sand, #efe3d2); }
.sh-card div { padding: 10px 14px 12px; }
.sh-card small { display: block; color: var(--muted, #66594a); font-size: 12.5px; text-transform: lowercase; }
.sh-card strong { display: block; font-size: 16px; margin: 2px 0; }
.sh-card span { display: block; color: var(--muted, #66594a); font-size: 14px; }
.sh-dlg label { display: block; margin: 16px 0 6px; font-weight: 700; font-size: 14px; }
.sh-dlg textarea { width: 100%; box-sizing: border-box; min-height: 210px; padding: 12px 14px; border: 1.5px solid var(--line, #e3d3bd); border-radius: 12px;
  background: #fff; color: var(--ink, #2f2619); font: 15px/1.5 var(--sans, 'DM Sans', system-ui, sans-serif); resize: vertical; }
.sh-dlg textarea:focus { outline: 3px solid var(--rust, #a9471f); outline-offset: 1px; }
.sh-url { display: flex; gap: 8px; }
.sh-url input { flex: 1; min-width: 0; padding: 9px 12px; border: 1.5px solid var(--line, #e3d3bd); border-radius: 10px; background: #fff; font: 14px var(--sans, 'DM Sans', system-ui, sans-serif); color: var(--ink, #2f2619); }
.sh-acts { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 16px; }
.sh-note { margin: 12px 0 0; font-size: 13.5px; color: var(--muted, #66594a); }
@media (max-width: 600px) {
  .sh-b { padding: 0 11px; }
  .sh-menu { left: auto; right: 0; }
  .sh-bar .sh-t { position: absolute; width: 1px; height: 1px; overflow: hidden; clip: rect(0 0 0 0); white-space: nowrap; }
  .sh-bar .sh-more .sh-t, .sh-bar .sh-native .sh-t { position: static; width: auto; height: auto; clip: auto; }
  #mt-meta .sh-bar { display: flex; margin: 10px 0 0; }
  .sh-end { padding: 20px 18px; }
  .sh-dlg-in { padding: 16px; }
}
@media print { .sh-bar, .sh-end, .sh-sec { display: none !important; } }
'''

SHARE_JS = r'''
/* sharing, post generator and feedback (share.py): public page URLs only, nothing about the visitor */
(function () {
  if (window.MTShare) return;
  var SVG = '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">';
  var IC = {
    li: '<svg width="17" height="17" viewBox="0 0 24 24" fill="currentColor" aria-hidden="true"><path d="M4.98 3.5a2.5 2.5 0 1 1 0 5 2.5 2.5 0 0 1 0-5zM3 9h4v12H3zM9 9h3.8v1.7h.1c.5-1 1.8-2 3.8-2 4 0 4.8 2.6 4.8 6V21h-4v-5.6c0-1.3 0-3-1.9-3s-2.1 1.4-2.1 2.9V21H9z"/></svg>',
    wa: SVG + '<path d="M20.5 11.8a8.5 8.5 0 0 1-12.6 7.4L3.5 20.5l1.3-4.3A8.5 8.5 0 1 1 20.5 11.8z"/><path d="M9.2 8.6c-.3 2.9 3.2 6.4 6.2 6.2l.8-1.5-1.9-1-.9.8c-.9-.4-2-1.5-2.4-2.4l.8-.9-1-1.9z"/></svg>',
    link: SVG + '<path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1"/><path d="M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/></svg>',
    share: SVG + '<circle cx="18" cy="5" r="3"/><circle cx="6" cy="12" r="3"/><circle cx="18" cy="19" r="3"/><path d="M8.6 13.5l6.8 4M15.4 6.5l-6.8 4"/></svg>',
    more: SVG + '<path d="M6 9l6 6 6-6"/></svg>',
    up: SVG + '<path d="M7 10v11H3V10z"/><path d="M7 10l4-8a3 3 0 0 1 3 3v4h5.5a2 2 0 0 1 2 2.3l-1.4 8A2 2 0 0 1 18.1 21H7"/></svg>',
    down: '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" style="transform: rotate(180deg)"><path d="M7 10v11H3V10z"/><path d="M7 10l4-8a3 3 0 0 1 3 3v4h5.5a2 2 0 0 1 2 2.3l-1.4 8A2 2 0 0 1 18.1 21H7"/></svg>',
    post: SVG + '<path d="M4 20h4L19 9l-4-4L4 16z"/><path d="M13.5 6.5l4 4"/></svg>'
  };
  var canNative = !!navigator.share && window.matchMedia && matchMedia('(pointer: coarse)').matches;

  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function meta(n, prop) { var m = document.querySelector('meta[' + (prop ? 'property' : 'name') + '="' + n + '"]'); return m ? m.getAttribute('content') : ''; }

  // the current page, from its own head tags (the same ones social networks read)
  function pageInfo() {
    var raw = meta('mt-share');
    if (!raw) return null;
    var d; try { d = JSON.parse(raw); } catch (e) { return null; }
    // the image path is made relative so it loads (and downloads) from this site, including test copies
    return { url: meta('og:url', true), title: meta('og:title', true), desc: meta('og:description', true),
             img: meta('og:image', true).replace(/^https:\/\/mitechshots\.com\//, ''),
             kind: d.k, label: d.l, tech: d.c, tags: d.g, hook: d.h, cta: d.a, key: d.p };
  }

  // analytics: one GoatCounter event per action, path = action/detail/technology/page (public page path only)
  function count(path, title) {
    var tries = 0;
    (function go() {
      if (window.goatcounter && window.goatcounter.count) {
        try { window.goatcounter.count({ path: path, title: title || path, event: true }); } catch (e) {}
      } else if (tries++ < 20) setTimeout(go, 500);
    })();
  }
  function pagePath(u) { try { return new URL(u).pathname; } catch (e) { return location.pathname; } }
  function track(action, info, hash) {
    hash = hash || info.hash || '';
    try {
      var A = window.MTA, id = info.key ? (info.key === 'home' ? 'homepage' : info.key) : A && A.page && A.page.id;
      if (A && action.indexOf('share/') === 0) A.track('share', id, { method: action.slice(6) });
      if (A && action === 'feedback/up') A.track('like', id);
    } catch (e) {}
    count(action + '/' + (info.tech || 'other').replace(/\s+/g, '-').toLowerCase() + pagePath(info.url) + (hash || ''), action);
  }

  function withUtm(u, source, medium, hash) {
    return u + (u.indexOf('?') < 0 ? '?' : '&') + 'utm_source=' + source + '&utm_medium=' + (medium || 'social') + '&utm_campaign=share' + (hash || '');
  }
  function links(info, hash) {
    hash = hash || info.hash || '';
    var e = encodeURIComponent, t = info.title;
    function u(src, med) { return e(withUtm(info.url, src, med, hash)); }
    return {
      linkedin: 'https://www.linkedin.com/sharing/share-offsite/?url=' + u('linkedin'),
      whatsapp: 'https://wa.me/?text=' + e(t + ' ' + withUtm(info.url, 'whatsapp', 'social', hash)),
      x: 'https://twitter.com/intent/tweet?url=' + u('x') + '&text=' + e(t),
      facebook: 'https://www.facebook.com/sharer/sharer.php?u=' + u('facebook'),
      telegram: 'https://t.me/share/url?url=' + u('telegram') + '&text=' + e(t),
      reddit: 'https://www.reddit.com/submit?url=' + u('reddit') + '&title=' + e(t),
      email: 'mailto:?subject=' + e(t) + '&body=' + e((info.desc ? info.desc + '\n\n' : '') + withUtm(info.url, 'email', 'email', hash))
    };
  }
  function post(info) {
    return info.hook + '\n\n' + info.desc + '\n\n' + info.cta + '\n\n' + withUtm(info.url, 'linkedin', 'social', info.hash || '') + '\n\n' + info.tags;
  }

  var toastT;
  function toast(msg, extra) {
    var el = document.querySelector('.sh-toast');
    if (!el) { el = document.createElement('div'); el.className = 'sh-toast'; el.setAttribute('role', 'status'); document.body.appendChild(el); }
    el.innerHTML = esc(msg) + (extra || '');
    el.hidden = false;
    clearTimeout(toastT); toastT = setTimeout(function () { el.hidden = true; }, 5000);
  }
  function copy(text) {
    if (navigator.clipboard && window.isSecureContext) return navigator.clipboard.writeText(text);
    return new Promise(function (ok, bad) {
      var ta = document.createElement('textarea'); ta.value = text; ta.setAttribute('readonly', ''); ta.style.position = 'fixed'; ta.style.opacity = '0';
      document.body.appendChild(ta); ta.select();
      try { document.execCommand('copy') ? ok() : bad(); } catch (e) { bad(e); }
      ta.remove();
    });
  }
  function copyLink(info, hash, msg) {
    hash = hash || info.hash || '';
    var link = withUtm(info.url, 'copy', 'share', hash);
    copy(link).then(function () { toast(msg || 'Link copied'); }, function () { toast('Copy this link: ' + info.url + (hash || '')); });
    track('share/copy-link', info, hash);
  }
  function nativeShare(info, hash) {
    hash = hash || info.hash || '';
    track('share/native', info, hash);
    return navigator.share({ title: info.title, text: info.desc, url: withUtm(info.url, 'native', 'share', hash) }).catch(function () {});
  }

  // ---- the button bar
  var menuId = 0;
  function bar(info, opts) {
    opts = opts || {};
    var L = links(info), id = 'sh-menu-' + (++menuId);
    var el = document.createElement('div');
    el.className = 'sh-bar';
    el.setAttribute('role', 'group');
    el.setAttribute('aria-label', 'Share this page');
    el.innerHTML = (opts.label === false ? '' : '<span class="sh-lbl">Share</span>') +
      (canNative ? '<button type="button" class="sh-b sh-native" data-sh="native">' + IC.share + '<span class="sh-t">Share</span></button>' : '') +
      '<a class="sh-b sh-pri" data-sh="linkedin" href="' + esc(L.linkedin) + '" target="_blank" rel="noopener" aria-label="Share on LinkedIn">' + IC.li + '<span class="sh-t">LinkedIn</span></a>' +
      '<a class="sh-b" data-sh="whatsapp" href="' + esc(L.whatsapp) + '" target="_blank" rel="noopener" aria-label="Share on WhatsApp">' + IC.wa + '<span class="sh-t">WhatsApp</span></a>' +
      '<button type="button" class="sh-b" data-sh="copy" aria-label="Copy link">' + IC.link + '<span class="sh-t">Copy link</span></button>' +
      '<div class="sh-more"><button type="button" class="sh-b" aria-expanded="false" aria-haspopup="true" aria-controls="' + id + '">' +
      '<span class="sh-t">More</span>' + IC.more + '</button><div class="sh-menu" id="' + id + '" hidden>' +
      '<button type="button" data-sh="post">Create a LinkedIn post…</button><hr>' +
      ['x', 'facebook', 'telegram', 'reddit', 'email'].map(function (k) {
        var name = { x: 'X (Twitter)', facebook: 'Facebook', telegram: 'Telegram', reddit: 'Reddit', email: 'Email' }[k];
        return '<a data-sh="' + k + '" href="' + esc(L[k]) + '"' + (k === 'email' ? '' : ' target="_blank" rel="noopener"') + '>' + name + '</a>';
      }).join('') + (navigator.share && !canNative ? '<button type="button" data-sh="native">More apps…</button>' : '') + '</div></div>';
    var moreBtn = el.querySelector('.sh-more > button'), menu = el.querySelector('.sh-menu');
    function close(focus) { menu.hidden = true; moreBtn.setAttribute('aria-expanded', 'false'); if (focus) moreBtn.focus(); }
    moreBtn.addEventListener('click', function () {
      var open = menu.hidden;
      menu.hidden = !open; moreBtn.setAttribute('aria-expanded', String(open));
      if (open) { var f = menu.querySelector('a, button'); if (f) f.focus(); }
    });
    menu.addEventListener('keydown', function (e) {
      var items = Array.prototype.slice.call(menu.querySelectorAll('a, button')), i = items.indexOf(document.activeElement);
      if (e.key === 'Escape') { e.preventDefault(); close(true); }
      else if (e.key === 'ArrowDown') { e.preventDefault(); items[(i + 1) % items.length].focus(); }
      else if (e.key === 'ArrowUp') { e.preventDefault(); items[(i - 1 + items.length) % items.length].focus(); }
    });
    document.addEventListener('click', function (e) { if (!menu.hidden && !el.querySelector('.sh-more').contains(e.target)) close(false); });
    el.addEventListener('click', function (e) {
      var a = e.target.closest('[data-sh]');
      if (!a) return;
      var k = a.getAttribute('data-sh');
      if (k === 'copy') { copyLink(info); return; }
      if (k === 'native') { e.preventDefault(); close(false); nativeShare(info); return; }
      if (k === 'post') { close(false); dialog(info); return; }
      track('share/' + k, info);     // a click, not a confirmed post
      if (k !== 'linkedin' && k !== 'whatsapp') close(false);
    });
    return el;
  }

  // ---- post generator
  function dialog(info) {
    var dlg = document.getElementById('sh-dlg');
    if (!dlg) {
      dlg = document.createElement('dialog');
      dlg.id = 'sh-dlg'; dlg.className = 'sh-dlg';
      dlg.setAttribute('aria-labelledby', 'sh-dlg-h');
      document.body.appendChild(dlg);
      dlg.addEventListener('click', function (e) { if (e.target === dlg) dlg.close(); });
    }
    var L = links(info), text = post(info), file = (info.img || '').split('/').pop();
    dlg.innerHTML = '<div class="sh-dlg-in"><div class="sh-dlg-top"><h2 id="sh-dlg-h">Share this ' + esc((info.label || 'page').toLowerCase()) + '</h2>' +
      '<button type="button" class="sh-x" aria-label="Close">×</button></div>' +
      '<div class="sh-card"><img src="' + esc(info.img) + '" alt="Social preview: ' + esc(info.title) + '" width="1200" height="630">' +
      '<div><small>mitechshots.com</small><strong>' + esc(info.title) + '</strong><span>' + esc(info.desc) + '</span></div></div>' +
      '<label for="sh-post">Suggested post (edit it as you like)</label><textarea id="sh-post">' + esc(text) + '</textarea>' +
      '<label for="sh-url">Direct link</label><div class="sh-url"><input id="sh-url" readonly value="' + esc(info.url) + '">' +
      '<button type="button" class="sh-b" data-a="link">' + IC.link + 'Copy link</button></div>' +
      '<div class="sh-acts"><button type="button" class="sh-b sh-pri" data-a="li">' + IC.li + 'Copy text and open LinkedIn</button>' +
      '<button type="button" class="sh-b" data-a="text">Copy post text</button>' +
      '<a class="sh-b" data-a="img" href="' + esc(info.img) + '" download="' + esc(file) + '">Download image</a></div>' +
      '<p class="sh-note">LinkedIn does not let other sites fill in your post, so the text is copied for you to paste. Nothing is posted until you press Post on LinkedIn.</p>' +
      '<div class="sh-more-row"></div></div>';
    var row = dlg.querySelector('.sh-more-row'), b = bar(info, { label: false });
    b.querySelector('[data-sh="post"]').remove(); b.querySelector('.sh-menu hr').remove();
    b.setAttribute('aria-label', 'Share on other platforms');
    row.appendChild(b);
    var ta = dlg.querySelector('#sh-post');
    dlg.querySelector('.sh-x').onclick = function () { dlg.close(); };
    dlg.querySelector('.sh-acts').addEventListener('click', function (e) {
      var a = e.target.closest('[data-a]');
      if (!a) return;
      var k = a.getAttribute('data-a');
      if (k === 'text') { copy(ta.value).then(function () { toast('Post text copied'); }); track('share/copy-post', info); }
      if (k === 'img') track('share/image-download', info);
      if (k === 'li') {
        copy(ta.value).then(function () { toast('Post text copied. Paste it into LinkedIn.'); }, function () {});
        window.open(L.linkedin, '_blank', 'noopener');
        track('share/linkedin-post', info);
      }
    });
    dlg.querySelector('[data-a="link"]').onclick = function () { copyLink(info); };
    if (dlg.showModal) dlg.showModal(); else dlg.setAttribute('open', '');
    ta.focus(); ta.setSelectionRange(0, 0); ta.scrollTop = 0;
  }

  // ---- feedback ("Was this helpful?"): shared vote counts from the feedback API (tools/feedback-worker, Cloudflare D1).
  // The database is the only source of the counts; this browser remembers just an anonymous id and its own last vote.
  var FB = 'mt_feedback_v1', FB_API = '__MT_FEEDBACK_API__', fbState = {}, fbViews = {};
  function fbGet() { try { return JSON.parse(localStorage.getItem(FB)) || {}; } catch (e) { return {}; } }
  function fbRemember(id, v) { var all = fbGet(); if (v) all[id] = v; else delete all[id]; try { localStorage.setItem(FB, JSON.stringify(all)); } catch (e) {} }
  function fbId(info) { return info.key === 'home' ? 'homepage' : info.key; }
  function visitorId() {
    var v; try { v = localStorage.getItem('mt_vid'); } catch (e) {}
    if (!v || !/^[A-Za-z0-9_-]{16,64}$/.test(v)) {
      var a = new Uint8Array(16); (window.crypto || window.msCrypto).getRandomValues(a);
      v = btoa(String.fromCharCode.apply(null, a)).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
      try { localStorage.setItem('mt_vid', v); } catch (e) {}
    }
    return v;
  }
  // signed in: the Clerk session token lets the server count the vote against the account
  function fbHeaders(post) {
    var h = post ? { 'Content-Type': 'application/json' } : {};
    try {
      if (window.Clerk && window.Clerk.session && window.Clerk.session.getToken)
        return window.Clerk.session.getToken().then(function (t) { if (t) h.Authorization = 'Bearer ' + t; return h; }, function () { return h; });
    } catch (e) {}
    return Promise.resolve(h);
  }
  function fbPaint(id) { (fbViews[id] || []).forEach(function (f) { f(); }); }
  function fbLoad(id) {
    if (fbState[id]) return;
    var s = fbState[id] = { up: 0, down: 0, mine: null, ready: false, failed: false, busy: false, msg: '', err: false };
    fbHeaders(false).then(function (h) {
      return fetch(FB_API + '/v1/feedback?id=' + encodeURIComponent(id) + '&vid=' + visitorId(), { headers: h, cache: 'no-store' });
    }).then(function (r) { if (!r.ok) throw new Error(String(r.status)); return r.json(); })
      .then(function (d) { if (s.busy) return; s.up = d.up; s.down = d.down; s.mine = d.mine; s.ready = true; s.failed = false; fbRemember(id, d.mine); fbPaint(id); })
      .catch(function () { s.failed = true; fbPaint(id); });
  }
  function fbVote(id, v, info) {
    var s = fbState[id];
    if (!s || s.busy) return;
    var prev = { up: s.up, down: s.down, mine: s.mine }, next = s.mine === v ? null : v;   // the same button again removes the vote
    // optimistic update, rolled back below if the server does not confirm it
    if (s.mine) s[s.mine] = Math.max(0, s[s.mine] - 1);
    if (next) s[next]++;
    s.mine = next; s.busy = true; s.msg = 'Saving…'; s.err = false; fbPaint(id);
    fbHeaders(true).then(function (h) {
      return fetch(FB_API + '/v1/feedback', { method: 'POST', headers: h, cache: 'no-store', body: JSON.stringify({ id: id, vote: next, vid: visitorId() }) });
    }).then(function (r) { if (!r.ok) throw new Error(String(r.status)); return r.json(); })
      .then(function (d) {
        s.up = d.up; s.down = d.down; s.mine = d.mine; s.ready = true; s.failed = false; s.busy = false; s.err = false;
        s.msg = !d.mine ? 'Your vote was removed.' : d.mine === 'up' ? 'Thanks! Glad it helped.' : 'Thanks for telling us. We use this to decide what to improve first.';
        fbRemember(id, d.mine); fbPaint(id);
        if (d.mine) track('feedback/' + d.mine, info);
      })
      .catch(function (e) {
        s.up = prev.up; s.down = prev.down; s.mine = prev.mine; s.busy = false; s.err = true; s.retry = v;
        s.msg = e && e.message === '429' ? 'Too many votes in a short time. Please wait a minute, then try again.'
                                        : 'Your vote could not be saved. Please try again.';
        fbPaint(id);
      });
  }
  // the Yes / No buttons with their counts; several on one page with the same id stay in step
  function feedback(info, id, opts) {
    opts = opts || {};
    id = id || fbId(info);
    var el = document.createElement('div');
    el.className = 'sh-fb' + (opts.compact ? ' sh-fb-c' : '');
    el.innerHTML = (opts.heading === false ? '' : '<div class="sh-h" role="heading" aria-level="2">Was this content helpful?</div>') +
      (opts.label ? '<span class="sh-fb-l">' + esc(opts.label) + '</span>' : '') +
      '<button type="button" class="sh-b" data-fb="up" aria-pressed="false">' + IC.up + '<span>Yes</span><span class="sh-n" hidden></span></button>' +
      '<button type="button" class="sh-b" data-fb="down" aria-pressed="false">' + IC.down + '<span>No</span><span class="sh-n" hidden></span></button>' +
      '<p class="sh-fb-msg" aria-live="polite"></p>';
    var msg = el.querySelector('.sh-fb-msg');
    if (!FB_API) {        // no feedback API configured (local copies): buttons work, but nothing claims to be saved centrally
      var was = fbGet()[id];
      Array.prototype.forEach.call(el.querySelectorAll('[data-fb]'), function (b) { b.setAttribute('aria-pressed', String(b.getAttribute('data-fb') === was)); });
      el.addEventListener('click', function (e) {
        var b = e.target.closest('[data-fb]'); if (!b) return;
        fbRemember(id, b.getAttribute('data-fb'));
        Array.prototype.forEach.call(el.querySelectorAll('[data-fb]'), function (x) { x.setAttribute('aria-pressed', String(x === b)); });
        msg.textContent = 'Vote counts are not available on this copy of the site.';
      });
      return el;
    }
    function paint() {
      var s = fbState[id];
      ['up', 'down'].forEach(function (k) {
        var b = el.querySelector('[data-fb="' + k + '"]'), n = b.querySelector('.sh-n');
        b.setAttribute('aria-pressed', String(s.mine === k));
        b.disabled = s.busy;
        n.hidden = !s.ready;
        n.textContent = s.ready ? s[k] : '';
        b.setAttribute('aria-label', (k === 'up' ? 'Yes, helpful' : 'No, not helpful') +
          (s.ready ? ': ' + s[k] + (s[k] === 1 ? ' vote' : ' votes') : '') + (s.mine === k ? ' (your vote, select again to remove it)' : ''));
      });
      msg.textContent = s.msg || (s.failed && !s.ready ? 'Vote counts could not be loaded right now.' : '');
      msg.classList.toggle('is-err', !!s.err);
      if (s.err) {
        var r = document.createElement('button');
        r.type = 'button'; r.className = 'sh-retry'; r.textContent = 'Try again';
        r.addEventListener('click', function () { fbVote(id, s.retry, info); });
        msg.appendChild(document.createTextNode(' ')); msg.appendChild(r);
      }
    }
    (fbViews[id] = fbViews[id] || []).push(paint);
    fbLoad(id);
    paint();
    el.addEventListener('click', function (e) {
      var b = e.target.closest('[data-fb]');
      if (b && !b.disabled) fbVote(id, b.getAttribute('data-fb'), info);
    });
    return el;
  }

  // ---- feedback and sharing block at the end of the page
  function endBlock(info) {
    var el = document.createElement('section');
    el.className = 'sh-end';
    el.setAttribute('aria-label', 'Feedback and sharing');
    el.appendChild(feedback(info));
    var sh = document.createElement('div');
    sh.className = 'sh-end-share';
    sh.innerHTML = '<p>Found this useful? Share it with your network.</p>';
    sh.appendChild(bar(info, { label: false }));
    el.appendChild(sh);
    return el;
  }

  // ---- section links (guides): copy or share a link to one heading
  function sectionButtons(info) {
    Array.prototype.forEach.call(document.querySelectorAll('doc-page h2[id], doc-page h3[id]'), function (h) {
      if (h.querySelector('.sh-sec')) return;
      var b = document.createElement('button');
      b.type = 'button'; b.className = 'sh-sec';
      b.setAttribute('aria-label', 'Link to this section: ' + h.textContent.trim());
      b.innerHTML = IC.link;
      b.addEventListener('click', function (e) {
        e.preventDefault(); e.stopPropagation();
        var hash = '#' + h.id, sec = { url: info.url, title: h.textContent.trim() + ' · ' + info.title, desc: info.desc, tech: info.tech };
        if (canNative) { nativeShare(sec, hash); return; }
        var L = links(sec, hash);
        copyLink(sec, hash, 'Link to this section copied');
        var t = document.querySelector('.sh-toast');
        if (t) t.innerHTML += '<a href="' + esc(L.linkedin) + '" target="_blank" rel="noopener">LinkedIn</a><a href="' + esc(L.whatsapp) + '" target="_blank" rel="noopener">WhatsApp</a>';
      });
      h.appendChild(b);
    });
  }

  // ---- visits that arrive from a shared link (counted once per page view, no identifiers)
  function referral() {
    var q = new URLSearchParams(location.search), src = q.get('utm_source'), med = q.get('utm_medium') || '';
    var seen = null; try { seen = localStorage.getItem('mt_seen'); localStorage.setItem('mt_seen', '1'); } catch (e) {}
    if (!src || !/^(social|share|email)$/.test(med)) return;
    src = src.replace(/[^a-z0-9-]/gi, '').slice(0, 20).toLowerCase();
    count('referral/' + (seen ? 'returning' : 'new') + '/' + src + location.pathname, 'referral');
    var engaged = false;
    setTimeout(function () {
      if (!engaged && document.visibilityState === 'visible') { engaged = true; count('referral/engaged/' + src + location.pathname, 'referral engaged'); }
    }, 30000);
  }

  // ---- placement
  function place() {
    var info = pageInfo();
    if (!info) return;
    var guide = document.querySelector('doc-page');
    if (!document.querySelector('.sh-top')) {
      var top = bar(info); top.classList.add('sh-top');
      var metaEl = document.getElementById('mt-meta');
      if (guide && metaEl) metaEl.appendChild(top);
      else if (!guide) {
        // below the title and its description: skip decorative marks (aria-hidden svg), then take one paragraph
        var h1 = document.querySelector('main h1');
        if (h1) {
          var after = h1, n = h1.nextElementSibling;
          while (n && n.tagName.toLowerCase() === 'svg' && n.getAttribute('aria-hidden') === 'true') { after = n; n = n.nextElementSibling; }
          if (n && n.tagName === 'P') after = n;
          after.parentNode.insertBefore(top, after.nextSibling);
        }
      }
    }
    if (!document.querySelector('.sh-end')) {
      var host = guide || (function () {
        var m = document.querySelector('main'); if (!m) return null;
        var kids = Array.prototype.filter.call(m.children, function (c) { return c.classList.contains('container') || c.tagName === 'SECTION'; });
        var last = kids[kids.length - 1];
        if (last && last.tagName === 'SECTION') last = last.querySelector('.container') || last;
        return last || m;
      })();
      if (host) host.appendChild(endBlock(info));
    }
    if (guide) sectionButtons(info);
  }

  window.MTShare = { bar: bar, dialog: dialog, links: links, post: post, copy: copy, toast: toast, track: track, withUtm: withUtm,
                     feedback: feedback };
  function start() {
    referral();
    place();
    if (document.querySelector('doc-page') || !document.querySelector('main')) {   // guides render late and may re-render
      [500, 1300, 3100, 6000].forEach(function (t) { setTimeout(place, t); });
    }
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
'''

PROMOTE_CSS = r'''
.pm-tools { display: grid; grid-template-columns: 1fr auto auto auto; gap: 10px; margin: 18px 0 8px; }
.pm-tools input, .pm-tools select { min-height: 44px; padding: 8px 14px; border: 1.5px solid var(--line); border-radius: 12px; background: var(--paper);
  color: var(--ink); font: 15px var(--sans); }
.pm-count { color: var(--muted); font-size: 14.5px; margin: 6px 0 16px; }
.pm-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(300px, 1fr)); gap: 16px; }
.pm-item { display: flex; flex-direction: column; background: var(--paper); border: 1px solid var(--line); border-radius: 18px; overflow: hidden; box-shadow: var(--shadow); }
.pm-item img { display: block; width: 100%; height: auto; aspect-ratio: 1200 / 630; background: var(--sand); border-bottom: 1px solid var(--line); }
.pm-body { padding: 14px 16px 16px; display: flex; flex-direction: column; gap: 6px; flex: 1; }
.pm-body small { color: var(--rust); font-weight: 700; font-size: 12px; letter-spacing: .08em; text-transform: uppercase; }
.pm-body a.pm-t { font-weight: 700; font-size: 17px; color: var(--ink); text-decoration: none; }
.pm-body a.pm-t:hover { color: var(--rust); text-decoration: underline; }
.pm-body p { margin: 0; color: var(--muted); font-size: 14px; }
.pm-acts { display: flex; flex-wrap: wrap; gap: 6px; margin-top: auto; padding-top: 8px; }
.pm-acts .sh-b { height: 34px; padding: 0 11px; font-size: 13px; }
.pm-stats { background: var(--paper); border: 1px solid var(--line); border-radius: var(--radius); padding: 20px 24px; margin: 22px 0 8px; }
.pm-stats h2 { font-size: 24px; margin: 0 0 8px; }
.pm-stats ul { margin: 8px 0 0; padding-left: 20px; display: grid; gap: 4px; }
.pm-more { margin: 22px auto 0; display: block; }
@media (max-width: 760px) { .pm-tools { grid-template-columns: 1fr 1fr; } .pm-tools input { grid-column: 1 / -1; } }
'''

PROMOTE_JS = r'''
/* content promotion page: search the public pages, preview their cards, write and copy posts */
(function () {
  var root = document.getElementById('pm-app');
  if (!root || !window.MTShare) return;
  var S = window.MTShare, all = [], shown = 24;
  var q = document.getElementById('pm-q'), fTech = document.getElementById('pm-tech'), fKind = document.getElementById('pm-kind'), fSort = document.getElementById('pm-sort');
  var grid = document.getElementById('pm-grid'), cnt = document.getElementById('pm-count'), more = document.getElementById('pm-more');
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function info(x) {
    return { url: 'https://mitechshots.com/' + x.u, title: x.t, desc: x.d, img: 'https://mitechshots.com/' + x.i, imgLocal: x.i,
             kind: x.kk, label: x.k, tech: x.c, tags: x.g, hook: x.h, cta: x.a };
  }
  function opts(sel, vals) { sel.innerHTML += vals.map(function (v) { return '<option>' + esc(v) + '</option>'; }).join(''); }
  function list() {
    var words = q.value.toLowerCase().split(/\s+/).filter(Boolean);
    var r = all.filter(function (x) {
      if (fTech.value && x.c !== fTech.value) return false;
      if (fKind.value && x.k !== fKind.value) return false;
      var hay = (x.t + ' ' + x.d + ' ' + x.c + ' ' + x.k).toLowerCase();
      return words.every(function (w) { return hay.indexOf(w) >= 0; });
    });
    if (fSort.value === 'recent') r.sort(function (a, b) { return (b.m || '').localeCompare(a.m || '') || a.t.localeCompare(b.t); });
    else if (fSort.value === 'az') r.sort(function (a, b) { return a.t.localeCompare(b.t); });
    return r;
  }
  function render() {
    var r = list();
    cnt.textContent = r.length + ' of ' + all.length + ' public pages';
    grid.innerHTML = r.slice(0, shown).map(function (x, i) {
      return '<article class="pm-item"><img src="' + esc(x.i) + '" alt="" loading="lazy" width="1200" height="630">' +
        '<div class="pm-body"><small>' + esc(x.c) + ' · ' + esc(x.k) + (x.m ? ' · updated ' + esc(x.m) : '') + '</small>' +
        '<a class="pm-t" href="' + esc(x.u || './') + '">' + esc(x.t) + '</a><p>' + esc(x.d) + '</p>' +
        '<div class="pm-acts" data-i="' + all.indexOf(x) + '">' +
        '<button type="button" class="sh-b sh-pri" data-p="post">Write a post</button>' +
        '<button type="button" class="sh-b" data-p="link">Copy link</button>' +
        '<a class="sh-b" data-p="img" href="' + esc(x.i) + '" download>Image</a>' +
        '<a class="sh-b" data-p="li" target="_blank" rel="noopener" href="' + esc(S.links(info(x)).linkedin) + '">LinkedIn</a></div></div></article>';
    }).join('');
    more.style.display = r.length > shown ? "" : "none";
  }
  grid.addEventListener('click', function (e) {
    var b = e.target.closest('[data-p]');
    if (!b) return;
    var x = all[+b.parentNode.getAttribute('data-i')], inf = info(x), k = b.getAttribute('data-p');
    if (k === 'post') { var d = Object.assign({}, inf, { img: inf.imgLocal }); S.dialog(d); }
    if (k === 'link') { S.copy(S.withUtm(inf.url, 'linkedin')).then(function () { S.toast('Link copied (tagged for LinkedIn)'); }); }
  });
  [q, fTech, fKind, fSort].forEach(function (el) { el.addEventListener('input', function () { shown = 24; render(); }); });
  more.addEventListener('click', function () { shown += 24; render(); });
  fetch('assets/share-catalog.json?v=' + root.getAttribute('data-v')).then(function (r) { return r.json(); }).then(function (data) {
    all = data;
    function uniq(k) { return all.map(function (x) { return x[k]; }).filter(function (v, i, a) { return a.indexOf(v) === i; }).sort(); }
    opts(fTech, uniq('c')); opts(fKind, uniq('k'));
    var h = new URLSearchParams(location.search).get('q'); if (h) q.value = h;
    render();
  });
})();
'''


FB_STATS_JS = r'''
<script>
/* promotion page: live feedback counts from the feedback API (aggregates only; no visitor data is returned) */
(function () {
  var box = document.getElementById('pm-fb'), out = document.getElementById('pm-fb-out'), api = box && box.getAttribute('data-api');
  if (!api) return;
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  Promise.all([fetch(api + '/v1/stats', { cache: 'no-store' }).then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); }),
               fetch('assets/share-catalog.json', { cache: 'no-store' }).then(function (r) { return r.json(); }).catch(function () { return []; })])
  .then(function (res) {
    var items = res[0].items, names = {};
    res[1].forEach(function (c) { var k = (c.i || '').split('/').pop().replace(/\.png$/, ''); names[k === 'home' ? 'homepage' : k] = { t: c.t, u: c.u, k: c.k }; });
    if (!items.length) { out.innerHTML = '<p>No votes have been stored yet.</p>'; return; }
    var up = 0, down = 0, byType = {}, byTech = {};
    items.forEach(function (x) {
      up += x.up; down += x.down;
      var t = (names[x.id] && names[x.id].k) || x.type, g = x.tech || 'Other';
      byType[t] = byType[t] || [0, 0]; byType[t][0] += x.up; byType[t][1] += x.down;
      byTech[g] = byTech[g] || [0, 0]; byTech[g][0] += x.up; byTech[g][1] += x.down;
    });
    function group(title, o) {
      return '<h3>' + title + '</h3><table class="pm-fbt"><thead><tr><th scope="col">' + title.split(' ').pop() + '</th><th scope="col">Yes</th><th scope="col">No</th></tr></thead><tbody>' +
        Object.keys(o).sort(function (a, b) { return (o[b][0] + o[b][1]) - (o[a][0] + o[a][1]); }).map(function (k) {
          return '<tr><td>' + esc(k) + '</td><td>' + o[k][0] + '</td><td>' + o[k][1] + '</td></tr>'; }).join('') + '</tbody></table>';
    }
    out.innerHTML = '<p><strong>' + (up + down) + '</strong> votes on <strong>' + items.length + '</strong> pages: <strong>' + up + '</strong> yes, <strong>' + down + '</strong> no. ' +
      'Read at ' + esc(new Date(res[0].at).toLocaleString()) + '.</p>' +
      '<h3>By page</h3><table class="pm-fbt"><thead><tr><th scope="col">Page</th><th scope="col">Type</th><th scope="col">Yes</th><th scope="col">No</th><th scope="col">Comments</th><th scope="col">Last vote</th></tr></thead><tbody>' +
      items.map(function (x) {
        var n = names[x.id];
        return '<tr><td>' + (n ? '<a href="' + esc(n.u || '/') + '">' + esc(n.t) + '</a>' : esc(x.id)) + '<br><small>' + esc(x.id) + '</small></td><td>' + esc(n ? n.k : x.type) +
          '</td><td>' + x.up + '</td><td>' + x.down + '</td><td>' + x.comments + '</td><td>' + esc((x.last || '').slice(0, 16).replace('T', ' ')) + '</td></tr>';
      }).join('') + '</tbody></table>' + group('By content type', byType) + group('By technology', byTech);
  }).catch(function (e) { out.innerHTML = '<p>The feedback counts could not be loaded (' + esc(e.message) + ').</p>'; });
})();
</script>
<style>
.pm-fbt { width: 100%; border-collapse: collapse; margin: 6px 0 14px; font-size: 15px; }
.pm-fbt th, .pm-fbt td { text-align: left; padding: 6px 8px; border-bottom: 1px solid var(--line); vertical-align: top; }
.pm-fbt td:nth-child(n+2), .pm-fbt th:nth-child(n+2) { white-space: nowrap; }
.pm-fbt small { color: var(--muted); }
#pm-fb h3 { font-size: 18px; margin: 16px 0 4px; }
</style>'''


def promote_body(n, v):
    gc = 'https://mitechshots.goatcounter.com/'
    return f"""
<main id="main" class="qa">
  <div class="container qa-wrap pr-wrap">
    <nav class="crumbs" aria-label="Breadcrumb"><a href="index.html">Home</a></nav>
    <span class="kicker">Content promotion</span>
    <h1 class="display qa-title">Promote a page</h1>
    <p class="lead">Every public page on the site, with its own preview card and a suggested LinkedIn post you can edit.
      Pick one, copy the post, download the image or open LinkedIn. Nothing is posted for you.</p>
    <div id="pm-app" data-v="{v}">
      <div class="pm-tools">
        <input id="pm-q" type="search" placeholder="Search {n} pages, e.g. spark tuning" aria-label="Search pages">
        <select id="pm-tech" aria-label="Technology"><option value="">All technologies</option></select>
        <select id="pm-kind" aria-label="Type of page"><option value="">All types</option></select>
        <select id="pm-sort" aria-label="Sort"><option value="recent">Recently updated</option><option value="az">A to Z</option></select>
      </div>
      <p class="pm-count" id="pm-count" aria-live="polite"></p>
      <div class="pm-grid" id="pm-grid"></div>
      <button type="button" class="btn btn-outline pm-more" id="pm-more" style="display: none">Show more</button>
    </div>
    <section class="pm-stats" aria-labelledby="pm-stats-h">
      <h2 class="display" id="pm-stats-h">Popular pages, shares and social traffic</h2>
      <p>These numbers are in the site's GoatCounter dashboard (free, no cookies). This page cannot show them itself, because reading
        GoatCounter needs a private key that must not be put in a public page.</p>
      <ul>
        <li><a href="{gc}" target="_blank" rel="noopener">Most visited pages and referrers</a>: LinkedIn, WhatsApp and other social sites appear as referrers,
          and links shared from the site carry <code>utm_source</code>, so they show up as campaigns.</li>
        <li><a href="{gc}?filter=share%2F" target="_blank" rel="noopener">Share button clicks</a>: events named
          <code>share/&lt;platform&gt;/&lt;technology&gt;/&lt;page&gt;</code>. Filter by <code>share/linkedin</code>, a technology or a page.
          A click is not proof that a post was published.</li>
        <li><a href="{gc}?filter=referral%2F" target="_blank" rel="noopener">Visitors from shared links</a>: <code>referral/new</code>,
          <code>referral/returning</code> and <code>referral/engaged</code> (still reading after 30 seconds).</li>
        <li><a href="{gc}?filter=feedback%2F" target="_blank" rel="noopener">“Was this helpful?” answers</a>: <code>feedback/up</code> and <code>feedback/down</code> per page.</li>
      </ul>
    </section>
    <section class="pm-stats" aria-labelledby="pm-rp-h">
      <h2 class="display" id="pm-rp-h">MiResumeBuilder promotion</h2>
      <p>The banner at the end of pages (and with quiz results) links to MiResumeBuilder with
        <code>utm_source=mitechshots&amp;utm_medium=referral&amp;utm_campaign=resume_builder&amp;utm_content=&lt;page&gt;</code>.</p>
      <ul>
        <li><a href="{gc}?filter=promo%2Fview" target="_blank" rel="noopener">Banner impressions</a>: <code>promo/view/&lt;page type&gt;/&lt;technology&gt;/&lt;page&gt;</code>, counted when half the banner is on screen.</li>
        <li><a href="{gc}?filter=promo%2Fclick" target="_blank" rel="noopener">Banner clicks</a>: <code>promo/click/build/…</code> and <code>promo/click/ats/…</code>.
          Click-through rate = clicks ÷ impressions for the same filter, for example <code>promo/click/build/guide</code> against <code>promo/view/guide</code>.</li>
        <li>Settings (on or off, page types, headlines, button text, links, preview image) are in <code>tools/resume_promo.py</code>; change them and rebuild.</li>
      </ul>
    </section>
    <section class="pm-stats" id="pm-fb" aria-labelledby="pm-fb-h" data-api="{FEEDBACK_API.rstrip('/')}">
      <h2 class="display" id="pm-fb-h">Feedback votes</h2>
      <p>“Was this helpful?” votes as stored in the feedback database (one vote per visitor per page), read live.</p>
      <div id="pm-fb-out"><p>{'Loading…' if FEEDBACK_API else 'The feedback API is not configured for this build.'}</p></div>
    </section>
  </div>
</main>""" + FB_STATS_JS

# the feedback API address goes into the page script at build time
SHARE_JS = SHARE_JS.replace("__MT_FEEDBACK_API__", FEEDBACK_API.rstrip("/"))
