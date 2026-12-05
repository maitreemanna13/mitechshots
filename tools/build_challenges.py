"""Daily tech challenge: challenges/ (today's and this week's challenge, plus the archive) and challenges/<slug>/.

Today's challenge is picked in the browser from the learner's local date with a fixed rotation built here, so it is the
same for everyone on a given day and needs no server. The weekly challenge rotates through the Hard ones by ISO week.
"""
import html
import json
import random
import re

HUB = 'challenges/'
# subject colours borrowed from the track palette
TOPIC_COLOR = {'SQL': 'interview', 'Python': 'ds', 'PySpark': 'de', 'Databricks': 'devops', 'AWS': 'cloud', 'Kafka': 'adv',
               'Data Architecture': 'adv', 'Generative AI': 'genai', 'System Design': 'interview'}


def ch_url(c):
    return f'{HUB}{c["slug"]}/'


def rotation(challenges, seed=20261204):
    """A fixed order in which neighbouring days never share a topic."""
    rng = random.Random(seed)
    pool = list(challenges)
    rng.shuffle(pool)
    order = []
    while pool:
        last = order[-1]['topic'] if order else None
        pick = next((c for c in pool if c['topic'] != last), pool[0])
        pool.remove(pick)
        order.append(pick)
    return order


def build(ns, challenges, sections, titles):
    head, header, footer, ld, breadcrumb_ld = ns['head'], ns['header'], ns['footer'], ns['ld'], ns['breadcrumb_ld']
    SITE, BASE_URL, write, url, icon = ns['SITE'], ns['BASE_URL'], ns['write'], ns['url'], ns['icon']
    guide_name = {g[0]: html.unescape(g[1]) for g in ns['GUIDES']}
    esc = html.escape
    pages = []

    errors = []
    slugs = [c['slug'] for c in challenges]
    errors += [f'duplicate slug {s}' for s in set(slugs) if slugs.count(s) > 1]
    for c in challenges:
        for link in c['links']:
            if '.html#' in link:
                if tuple(link.split('#', 1)) not in sections:
                    errors.append(f'{c["slug"]}: no section {link}')
            elif link not in titles:
                errors.append(f'{c["slug"]}: unknown page {link}')
    if errors:
        raise SystemExit('Challenge errors:\n  ' + '\n  '.join(errors))

    def link_html(link):
        if '.html#' in link:
            f, a = link.split('#', 1)
            return f'<a href="{url(f)}#{a}">{esc(sections[(f, a)])}</a><small>{esc(guide_name[f])}</small>'
        return f'<a href="{link}">{esc(titles[link])}</a><small>Practice</small>'

    def plain(h):
        return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', h))).strip()

    def code_html(code):
        if not code:
            return ''
        lang, src = code
        return f'<p class="ch-label">Example ({ "SQL" if lang == "sql" else "Python" })</p><pre class="qz-code"><code>{esc(src)}</code></pre>'

    def finish(doc, page):
        doc = doc.replace('<head>\n', '<head>\n<base href="/">\n', 1)
        return doc.replace('href="#main"', f'href="{page}#main"')

    def crumbs_html(items):
        return ('<nav class="crumbs" aria-label="Breadcrumb">' + '<span aria-hidden="true">/</span>'.join(
            f'<a href="{u or "index.html"}">{n}</a>' for n, u in items) + '</nav>')

    order = rotation(challenges)
    hard = [i for i, c in enumerate(order) if c['level'] == 'Hard']
    data = [{'s': c['slug'], 'ti': c['title'], 't': c['topic'], 'l': c['level'], 'u': ch_url(c), 'c': TOPIC_COLOR[c['topic']]} for c in order]

    # ------------------------------------------------------------------ one page per challenge
    for c in challenges:
        page = ch_url(c)
        same = [x for x in challenges if x['topic'] == c['topic'] and x is not c][:4]
        mistakes = ''.join(f'<li>{esc(m)}</li>' for m in c['mistakes'])
        links = ''.join(f'<li>{link_html(l)}</li>' for l in c['links'])
        more = ''.join(f'<li><a href="{ch_url(x)}">{esc(x["title"])}</a><small>{x["level"]}</small></li>' for x in same)
        body = f"""
<main id="main" class="ch qa">
  <div class="container">
    {crumbs_html([('Home', ''), ('Daily challenge', HUB)])}
    <span class="kicker">Tech challenge · {esc(c['topic'])}</span>
    <h1 class="display">{esc(c['title'])}</h1>
    <p class="ch-tags"><span class="ch-level ch-{c['level'].lower()}">{c['level']}</span><span>{esc(c['topic'])}</span><span class="ch-today" hidden>Today's challenge</span></p>
    <section class="ch-prompt">{c['prompt']}</section>
    <p class="ch-try">Think it through or sketch an answer first, then open the hint or the solution.</p>
    <details class="ch-box ch-hint"><summary>Show a hint</summary><p>{esc(c['hint'])}</p></details>
    <details class="ch-box ch-sol" id="solution"><summary>Show the solution</summary>
      <div class="ch-answer">{c['answer']}{code_html(c['code'])}
        <p class="ch-label">Common mistakes</p><ul>{mistakes}</ul>
      </div>
    </details>
    <div class="ch-self" data-ch="{c['slug']}" data-level="{c['level']}" data-title="{esc(c['title'])}" hidden>
      <p><strong>How did you do?</strong> Your answer is saved in this browser and comes back for revision later.</p>
      <div class="ch-btns"><button type="button" class="btn btn-rust" data-ok="1">I solved it</button>
        <button type="button" class="btn btn-line" data-ok="0">I needed the solution</button></div>
      <p class="ch-msg" aria-live="polite"></p>
    </div>
    <section class="ch-more"><h2>Learn more</h2><ul class="rm-group ch-links">{links}</ul></section>
    {f'<section class="ch-more"><h2>More {esc(c["topic"])} challenges</h2><ul class="ch-links">{more}</ul></section>' if more else ''}
    <p><a class="btn btn-line" href="{HUB}">Today's challenge and the full archive {icon("arrow", 18)}</a></p>
  </div>
</main>"""
        desc = plain(c['prompt'])
        desc = (desc[:150].rsplit(' ', 1)[0] + '…') if len(desc) > 155 else desc
        ld_obj = {'@context': 'https://schema.org', '@type': 'LearningResource', 'name': c['title'],
                  'description': desc, 'url': BASE_URL + page, 'learningResourceType': 'Practice problem',
                  'educationalLevel': c['level'], 'about': c['topic'], 'isAccessibleForFree': True,
                  'inLanguage': 'en', 'publisher': ns['ORG']}
        doc = head(f'{c["title"]} · {c["topic"]} challenge · {SITE}', desc, page=page,
                   ld_html=ld(ld_obj) + ld(breadcrumb_ld([('Home', ''), ('Daily challenge', HUB), (c['title'], page)]))) + \
            f'\n<body data-track="{TOPIC_COLOR[c["topic"]]}">\n<script>window.MT_PAGE = {json.dumps({"kind": "challenge", "url": page, "title": c["title"], "track": "interview"})};</script>\n' \
            f'{header()}{body}\n<script>window.MT_CH = {json.dumps({"order": [d["s"] for d in data], "hard": hard})};</script>\n{footer()}'
        write(page + 'index.html', finish(doc, page))
        pages.append((page, 'tools/challenges.py'))

    # ------------------------------------------------------------------ hub
    by_topic = {}
    for c in challenges:
        by_topic.setdefault(c['topic'], []).append(c)
    archive = ''.join(
        f'<section class="ch-topic" data-track="{TOPIC_COLOR[t]}"><h3>{esc(t)}</h3><ul class="ch-links">' + ''.join(
            f'<li data-ch="{c["slug"]}"><a href="{ch_url(c)}">{esc(c["title"])}</a><small>{c["level"]}</small></li>' for c in lst)
        + '</ul></section>' for t, lst in by_topic.items())
    first = order[0]
    w = order[hard[0]]
    desc = ('A free daily tech challenge for data engineers: one production-style question a day on SQL, Python, PySpark, '
            'Databricks, AWS, Kafka, architecture, GenAI and system design, with hints and worked solutions.')
    body = f"""
<main id="main" class="ch">
  <div class="container">
    {crumbs_html([('Home', '')])}
    <span class="kicker">Daily tech challenge</span>
    <h1 class="display">One real-world problem a day.</h1>
    <p class="rm-lede">A new production-style question every day, the same for everyone, from SQL and Python to Kafka, AWS and system design.
      Try it, open the hint if you are stuck, then compare with the worked solution. Free, no sign-up.</p>
    <div class="ch-cards">
      <a class="ch-card ch-card-today" id="ch-today" data-track="{TOPIC_COLOR[first['topic']]}" href="{ch_url(first)}"><span class="rm-strip" aria-hidden="true"></span>
        <small>Today's challenge · <span data-f="t">{esc(first['topic'])}</span> · <span data-f="l">{first['level']}</span></small>
        <strong data-f="ti">{esc(first['title'])}</strong><span data-f="st">Open the challenge {icon("arrow", 16)}</span></a>
      <a class="ch-card" id="ch-week" data-track="{TOPIC_COLOR[w['topic']]}" href="{ch_url(w)}"><span class="rm-strip" aria-hidden="true"></span>
        <small>This week's challenge · <span data-f="t">{esc(w['topic'])}</span> · Hard</small>
        <strong data-f="ti">{esc(w['title'])}</strong><span data-f="st">A harder scenario to work on all week</span></a>
    </div>
    <div class="ch-stats" hidden>
      <div class="dash-stat"><strong data-s="solved">0</strong><span>challenges done</span></div>
      <div class="dash-stat"><strong data-s="streak">0</strong><span>challenge streak (days)</span></div>
      <div class="dash-stat"><strong data-s="week">0</strong><span>done this week</span></div>
    </div>
    <section class="rm-box rm-how"><h2>How it works</h2><ul>
      <li><strong>Daily.</strong> The challenge changes at midnight on your device and rotates through {len(challenges)} challenges in {len(by_topic)} subjects.</li>
      <li><strong>Weekly.</strong> Each week, from Monday, there is also one Hard scenario to think through.</li>
      <li><strong>Revision.</strong> Challenges you complete come back on your <a href="my-learning.html">My learning</a> page after 1, 3, 7, 14, 30 and 60 days.</li>
      <li><strong>Private.</strong> Your answers stay in this browser. No account is needed.</li>
    </ul></section>
    <h2 class="display rm-hub-h" id="archive">All challenges</h2>
    <div class="ch-archive">{archive}</div>
  </div>
</main>"""
    ld_obj = {'@context': 'https://schema.org', '@type': 'ItemList', 'name': 'MiTechShots daily tech challenges',
              'url': BASE_URL + HUB, 'numberOfItems': len(challenges),
              'itemListElement': [{'@type': 'ListItem', 'position': i + 1, 'name': c['title'], 'url': BASE_URL + ch_url(c)}
                                  for i, c in enumerate(challenges)]}
    doc = head(f'Daily tech challenge for data engineers · {SITE}', desc, page=HUB,
               ld_html=ld(ld_obj) + ld(breadcrumb_ld([('Home', ''), ('Daily challenge', HUB)]))) + \
        f'\n<body data-track="interview">\n{header()}{body}\n<script>window.MT_CH = {json.dumps({"list": data, "hard": hard}, ensure_ascii=False)};</script>\n{footer()}'
    write(HUB + 'index.html', finish(doc, HUB))
    pages.insert(0, (HUB, 'tools/challenges.py'))
    return pages, {'list': data, 'hard': hard}


CHALLENGE_JS = r'''
/* daily tech challenge: today's and this week's pick, self-assessment, stats */
(function () {
  var P = window.MT_P, CH = window.MT_CH;
  if (!P || !CH) return;
  // hub
  var today = document.getElementById('ch-today');
  if (today && CH.list) {
    var t = P.pick(CH.list, CH.hard), d = P.data();
    [[today, t.today], [document.getElementById('ch-week'), t.week]].forEach(function (p) {
      var a = p[0], c = p[1];
      a.href = c.u;
      if (c.c) a.setAttribute('data-track', c.c);
      a.querySelector('[data-f="t"]').textContent = c.t;
      if (a === today) a.querySelector('[data-f="l"]').textContent = c.l;
      a.querySelector('[data-f="ti"]').textContent = c.ti;
      if (d.ch[c.s]) { a.classList.add('is-done'); a.querySelector('[data-f="st"]').textContent = '✓ Done ' + (d.ch[c.s].ok ? '(solved)' : '(with the solution)'); }
    });
    Array.prototype.forEach.call(document.querySelectorAll('.ch-archive li[data-ch]'), function (li) {
      if (d.ch[li.getAttribute('data-ch')]) li.classList.add('is-done');
    });
    var s = P.challengeStats();
    var box = document.querySelector('.ch-stats');
    if (s.solved) {
      box.hidden = false;
      box.querySelector('[data-s="solved"]').textContent = s.solved;
      box.querySelector('[data-s="streak"]').textContent = s.streak;
      box.querySelector('[data-s="week"]').textContent = s.week;
    }
  }
  // challenge page
  var self = document.querySelector('.ch-self');
  if (self) {
    var slug = self.getAttribute('data-ch'), msg = self.querySelector('.ch-msg');
    if (CH.order) {
      var list = CH.order.map(function (x) { return { s: x }; }), pk = P.pick(list, CH.hard);
      if (pk.today.s === slug) document.querySelector('.ch-today').hidden = false;
    }
    function paint() {
      var r = P.data().ch[slug];
      self.querySelectorAll('[data-ok]').forEach(function (b) { b.setAttribute('aria-pressed', String(!!r && String(+r.ok) === b.getAttribute('data-ok'))); });
      msg.textContent = r ? (r.ok ? '✓ Marked as solved. ' : '✓ Saved. ') + 'It will come back for revision on your My learning page.' : '';
    }
    function show() { self.hidden = false; }
    document.querySelectorAll('.ch-hint, .ch-sol').forEach(function (dt) { dt.addEventListener('toggle', function () { if (dt.open) show(); }); });
    if (P.data().ch[slug]) show();
    self.addEventListener('click', function (e) {
      var b = e.target.closest('[data-ok]');
      if (!b) return;
      P.challenge(slug, b.getAttribute('data-ok') === '1', { t: self.getAttribute('data-title'), u: location.pathname.replace(/^\//, ''), l: self.getAttribute('data-level') });
      paint();
    });
    if (location.hash === '#solution') { var so = document.getElementById('solution'); so.open = true; }
    paint();
  }
})();
'''

CHALLENGE_CSS = r'''
/* daily tech challenge */
.ch { padding-top: 22px; padding-bottom: 64px; }
.ch h1 { font-size: clamp(30px, 3.6vw, 48px); margin: 8px 0 12px; line-height: 1.1; max-width: 900px; }
.ch-tags { display: flex; flex-wrap: wrap; gap: 8px; margin: 0 0 18px; }
.ch-tags span { font-size: 12px; font-weight: 700; letter-spacing: .1em; text-transform: uppercase; padding: 5px 11px; border-radius: 999px; background: var(--sand); color: var(--muted); }
.ch-tags .ch-easy { background: #e7ebd5; color: #4e5a22; }
.ch-tags .ch-medium { background: #f7ebc8; color: #7a5a0c; }
.ch-tags .ch-hard { background: #f6e1d5; color: #9a3f1a; }
.ch-tags .ch-today { background: var(--rust); color: #fff; }
.ch-tags [hidden] { display: none; }
.ch-prompt { max-width: 820px; font-size: 18px; }
.ch-prompt code, .ch-answer code { font-size: .9em; background: var(--sand); padding: 1px 5px; border-radius: 5px; }
.ch-prompt pre code, .ch-answer pre code { background: none; padding: 0; }
.ch-try { color: var(--muted); max-width: 820px; }
.ch-box { max-width: 820px; background: var(--paper); border: 1px solid var(--line); border-radius: 18px; padding: 14px 20px; margin: 12px 0; }
.ch-box summary { cursor: pointer; font-weight: 700; color: var(--rust); }
.ch-box[open] summary { margin-bottom: 8px; }
.ch-label { font-size: 12px; font-weight: 700; letter-spacing: .1em; text-transform: uppercase; color: var(--muted); margin: 16px 0 6px; }
.ch-self { max-width: 820px; background: var(--sand); border-radius: 18px; padding: 16px 20px; margin: 18px 0; }
.ch-self p { margin: 0 0 10px; }
.ch-btns { display: flex; flex-wrap: wrap; gap: 10px; }
.ch-btns .btn { cursor: pointer; }
.ch-btns .btn[aria-pressed="true"] { outline: 3px solid var(--olive); outline-offset: 2px; }
.ch-msg { margin: 10px 0 0 !important; color: var(--olive); font-weight: 600; min-height: 1em; }
.ch-more h2 { font-size: 22px; margin: 30px 0 8px; }
.ch-links { list-style: none; padding: 0; margin: 0; }
.ch-links li { margin: 8px 0; line-height: 1.35; }
.ch-links li small { display: block; color: var(--muted); font-size: 13px; }
.ch-links li.is-done a::before { content: "✓ "; color: var(--olive); font-weight: 700; }
.ch-cards { display: grid; grid-template-columns: 3fr 2fr; gap: 16px; margin: 8px 0 18px; }
.ch-card { display: flex; flex-direction: column; gap: 8px; padding: 0 24px 22px; background: var(--paper); border-radius: 22px; text-decoration: none; color: var(--ink);
  box-shadow: var(--shadow); overflow: hidden; transition: transform .16s ease, box-shadow .16s ease; }
.ch-card .rm-strip { margin: 0 -24px 10px; }
.ch-card:hover { transform: translateY(-3px); box-shadow: 0 18px 36px rgba(47,38,25,.14); }
.ch-topic h3::before { content: ""; display: inline-block; width: 12px; height: 12px; border-radius: 4px; background: var(--tile); margin-right: 8px; }
.ch-card small { font-size: 11.5px; font-weight: 700; letter-spacing: .1em; text-transform: uppercase; color: var(--muted); }
.ch-card strong { font-family: var(--serif); font-size: 26px; line-height: 1.15; }
.ch-card span[data-f="st"] { color: var(--rust); font-weight: 600; display: inline-flex; align-items: center; gap: 6px; }
.ch-card-today { box-shadow: 0 0 0 2px var(--tile), var(--shadow); }
.ch-card.is-done span[data-f="st"] { color: var(--olive); }
.ch-stats { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; max-width: 760px; }
.ch-stats[hidden] { display: none; }
.ch-archive { display: grid; grid-template-columns: repeat(3, 1fr); gap: 10px 28px; }
.ch-topic h3 { margin: 14px 0 4px; font-size: 18px; }
@media (max-width: 900px) { .ch-cards { grid-template-columns: 1fr; } .ch-archive { grid-template-columns: 1fr 1fr; } }
@media (max-width: 600px) { .ch-archive, .ch-stats { grid-template-columns: 1fr; } .ch-prompt { font-size: 17px; } .ch-card strong { font-size: 22px; } }
'''
