"""Main navigation, shared by every page (site pages and guide pages).

Eight sections in a fixed order, each a disclosure button with a dropdown panel:
Learn, Courses, Roadmaps, Practice, Quizzes, Certifications, Interview Prep, FAANG.
A section may give `groups` (heading, items) instead of `items`; its panel then shows the groups side by side.
Personal links live in the profile menu (My learning). Search is a header icon that opens the home page search.

NAV_CSS uses the shared tokens with fallbacks, because guide pages do not load site.css.
NAV_JS is appended to site.js and guide.js: open/close, Escape, outside click, arrow keys, the phone menu,
and the current-section indicator.
"""
import html


def sections(tracks, roadmaps_by_slug):
    learn = [(html.unescape(t['name']), f'{t["slug"]}.html', html.unescape(t['tagline'])) for t in tracks if t['slug'] != 'interview-prep']
    rm = [('data-engineer', None), ('senior-data-engineer', None), ('lead-data-engineer', None), ('data-architect', None),
          ('data-engineering-manager', None), ('cloud-data-engineer', None), ('generative-ai-engineer', None)]
    fg = 'faang-interview-preparation/'
    return [
        dict(key='learn', label='Learn', overview=('All learning tracks', 'index.html#tracks'),
             items=learn),
        dict(key='courses', label='Courses', overview=('All courses', 'courses/'),
             items=[('Data Architecture, Advanced DE and Agentic AI Masterclass', 'courses/data-architecture/',
                     'Learn to engineer, think like an architect, build with AI'),
                    ('GenAI & Applied AI Engineering Masterclass', 'genai-engineering/', 'Maths, ML, LLMs, RAG and agents to FAANG level'),
                    ('Learning paths', 'courses/data-architecture/learning-paths/', 'Five role-based paths and a diagnostic'),
                    ('Course practice questions', 'courses/data-architecture/practice/', 'Filter by level, format and topic'),
                    ('Capstone projects', 'courses/data-architecture/projects/', 'Six end-to-end projects'),
                    ('My course progress', 'courses/data-architecture/progress/', 'Saved in this browser')]),
        dict(key='roadmaps', label='Roadmaps', overview=('All 12 roadmaps', 'roadmaps/'),
             items=[(roadmaps_by_slug[s]['role'], f'roadmaps/{s}/', None) for s, _ in rm]),
        dict(key='practice', label='Practice', overview=('All practice', 'practice/'),
             items=[('SQL playground', 'practice/sql-exercises/', 'Write real SQL in the browser, checked against expected results'),
                    ('Python exercises', 'practice/python/exercises/', 'Write functions, run them in the browser against test cases'),
                    ('Production challenges', 'challenges/#archive', 'Debug and design problems from real pipelines'),
                    ('Daily tech challenge', 'challenges/', 'A new problem every day, the same for everyone'),
                    ('Spark cluster calculator', 'practice/spark-cluster-sizing/', 'Size executors and workers from data volume')]),
        dict(key='quizzes', label='Quizzes', overview=('Quiz centre', 'quizzes/'),
             items=[('SQL', 'quizzes/sql/', None), ('Python', 'quizzes/python/', None), ('PySpark', 'quizzes/pyspark/', None),
                    ('Databricks', 'quizzes/databricks/', None), ('AWS', 'quizzes/aws/', None), ('Kafka', 'quizzes/kafka/', None),
                    ('Airflow', 'quizzes/airflow/', None), ('Data architecture', 'quizzes/data-architecture/', None),
                    ('Generative AI', 'quizzes/generative-ai/', None), ('Mixed technical quiz', 'quizzes/mixed/', None)]),
        dict(key='certifications', label='Certifications', overview=('Certification centre', 'certifications/'),
             items=[('AWS Solutions Architect Associate', 'certifications/aws-solutions-architect-associate/', 'SAA-C03'),
                    ('AWS Solutions Architect Professional', 'certifications/aws-solutions-architect-professional/', 'SAP-C03'),
                    ('Databricks Data Engineer Associate', 'certifications/databricks-data-engineer-associate/', None),
                    ('Databricks Data Engineer Professional', 'certifications/databricks-data-engineer-professional/', None)]),
        dict(key='interview', label='Interview Prep', overview=('Interview prep home', 'interview-prep.html'),
             items=[('By technology', 'interview-prep.html#technology', None), ('By role', 'interview-prep.html#roles', None),
                    ('Scenario-based questions', 'interview-prep.html#scenarios', None),
                    ('Production troubleshooting', 'interview-prep.html#troubleshooting', None),
                    ('Architecture and system design', 'interview-prep.html#design', None),
                    ('Mock interviews', 'interview-prep.html#mock', None)]),
        dict(key='faang', label='FAANG', overview=('FAANG preparation home', f'{fg}'),
             groups=[('Technical', [('DSA and coding', f'{fg}coding/'), ('System design', f'{fg}system-design/'),
                                    ('High-level design', f'{fg}system-design/#essential'), ('Low-level design', f'{fg}system-design/#lld'),
                                    ('Data engineering design', f'{fg}data-engineering/#de-design'),
                                    ('Advanced SQL', f'{fg}sql-python/#sql-advanced'), ('Python coding', f'{fg}sql-python/#python'),
                                    ('Distributed systems', f'{fg}system-design/#distributed'),
                                    ('AI, ML and GenAI engineering', 'genai-engineering/')]),
                     ('Interview', [('Company-wise', f'{fg}companies/'), ('Role-based', f'{fg}roles/'),
                                    ('Behavioral', f'{fg}behavioral/'), ('Leadership', f'{fg}leadership/'),
                                    ('Mock interviews', f'{fg}mock-interviews/'), ('Roadmaps', f'{fg}roadmaps/'),
                                    ('Revision cheat sheets', f'{fg}revision/#cheat-sheets')])]),
    ]


PROFILE = [('My dashboard', 'my-learning.html'), ('My learning progress', 'my-learning.html#progress'),
           ('My bookmarks', 'my-learning.html#bookmarks'), ('My quiz results', 'my-learning.html#quizzes'),
           ('My certifications', 'my-learning.html#certifications')]


def render(secs, icon, chevron):
    """The <nav> plus the search link, the profile menu and the phone menu button (in that order after the brand)."""
    prof = ''.join(f'<li><a href="{u}">{html.escape(l)}</a></li>' for l, u in PROFILE)
    out = []
    for s in secs:
        pid = f'mn-{s["key"]}'
        if s.get('groups'):
            body = '<div class="mn-groups">' + ''.join(
                f'<div><p class="mn-gh" id="{pid}-{i}">{html.escape(h)}</p><ul aria-labelledby="{pid}-{i}">'
                + ''.join(f'<li><a href="{u}">{html.escape(lbl)}</a></li>' for lbl, u in items) + '</ul></div>'
                for i, (h, items) in enumerate(s['groups'])) + '</div>'
            cols = ' mn-cols mn-right'
        else:
            body = '<ul>' + ''.join(
                f'<li><a href="{u}">{html.escape(lbl)}' + (f'<small>{html.escape(d)}</small>' if d else '') + '</a></li>'
                for lbl, u, d in s['items']) + '</ul>'
            cols = ' mn-wide' if any(d for _, _, d in s['items']) else ''
        out.append(f'<li class="mn-item" data-sec="{s["key"]}"><button type="button" class="mn-top" aria-expanded="false" aria-controls="{pid}">'
                   f'{s["label"]}{chevron}</button><div class="mn-panel{cols}" id="{pid}">{body}'
                   f'<a class="mn-all" href="{s["overview"][1]}">{s["overview"][0]} {icon("arrow", 16)}</a></div></li>')
    # phones: the personal links move into the menu (the header has no room for the My learning button)
    out.append(f'<li class="mn-item mn-mob" data-sec="me"><button type="button" class="mn-top" aria-expanded="false" aria-controls="mn-me">'
               f'My learning{chevron}</button><div class="mn-panel" id="mn-me"><ul>{prof}</ul></div></li>')
    nav = f'<nav class="mn" id="site-nav" aria-label="Main"><ul class="mn-list">{"".join(out)}</ul></nav>'
    tools = (f'<a class="mn-search" href="index.html#search" aria-label="Search the site" title="Search">{icon("search", 20)}</a>'
             f'<div class="mn-item mn-prof"><button type="button" class="mn-top my-link" aria-expanded="false" aria-controls="mn-profile" aria-label="My learning menu">'
             f'{icon("book", 20)}<span>My learning</span>{chevron}</button><div class="mn-panel mn-right" id="mn-profile"><ul>{prof}</ul>'
             f'<p class="mn-note">Saved in this browser. Sign in is optional.</p></div></div>'
             f'<button type="button" class="menu-btn mn-burger" aria-expanded="false" aria-controls="site-nav" aria-label="Menu">{icon("menu")}</button>')
    return nav, tools


NAV_CSS = r'''
/* main navigation (shared by site and guide pages) */
.mn { margin-left: auto; }
.mn-list { list-style: none; margin: 0; padding: 0; display: flex; gap: 2px; }
.mn-item { position: relative; }
.mn-top { display: inline-flex; align-items: center; gap: 6px; background: none; border: 0; cursor: pointer; white-space: nowrap;
  font: 700 12.5px var(--sans, 'DM Sans', sans-serif); letter-spacing: .12em; text-transform: uppercase; color: var(--ink, #2f2619);
  padding: 10px 13px; border-radius: 999px; }
.mn-top:hover, .mn-top[aria-expanded="true"] { background: var(--sand, #efe3d2); }
.mn-top:focus-visible, .mn-panel a:focus-visible, .mn-search:focus-visible { outline: 2px solid var(--rust, #a9471f); outline-offset: 2px; }
.mn-top .mn-chev { transition: transform .15s ease; }
.mn-top[aria-expanded="true"] .mn-chev { transform: rotate(180deg); }
.mn-item.is-current > .mn-top { color: #fff; background: var(--rust, #a9471f); }
.mn-panel { display: none; position: absolute; top: calc(100% + 8px); left: 0; z-index: 60; min-width: 250px; padding: 10px;
  background: var(--paper, #fcf8f2); border-radius: 18px; box-shadow: 0 18px 40px rgba(47,38,25,.16); border: 1px solid var(--line, #e3d3bd); }
.mn-panel.mn-wide { min-width: 360px; }
.mn-panel.mn-right { left: auto; right: 0; }
.mn-panel.mn-cols { min-width: 420px; }
.mn-groups { display: grid; grid-template-columns: 1fr 1fr; gap: 4px 10px; }
.mn-gh { margin: 4px 12px 4px; font: 700 11.5px var(--sans, 'DM Sans', sans-serif); letter-spacing: .12em; text-transform: uppercase; color: var(--muted, #66594a); }
.mn-top[aria-expanded="true"] + .mn-panel { display: block; }
.mn-panel ul { list-style: none; margin: 0; padding: 0; display: grid; gap: 2px; }
.mn-panel a { display: block; padding: 9px 12px; border-radius: 12px; text-decoration: none; color: var(--ink, #2f2619);
  font: 600 15px var(--sans, 'DM Sans', sans-serif); letter-spacing: 0; text-transform: none; }
.mn-panel a small { display: block; font-weight: 400; font-size: 13px; color: var(--muted, #66594a); margin-top: 2px; }
.mn-panel a:hover { background: var(--sand, #efe3d2); }
.mn-panel a[aria-current="page"] { color: var(--rust, #a9471f); background: var(--sand, #efe3d2); }
.mn-panel .mn-all { margin-top: 6px; border-top: 1px solid var(--line, #e3d3bd); border-radius: 0 0 12px 12px; padding-top: 12px;
  display: flex; align-items: center; gap: 6px; font-size: 12.5px; font-weight: 700; letter-spacing: .12em; text-transform: uppercase; color: var(--rust, #a9471f); }
.mn-note { margin: 6px 12px 4px; font: 400 12.5px var(--sans, 'DM Sans', sans-serif); color: var(--muted, #66594a); }
.mn-search { display: inline-grid; place-items: center; width: 40px; height: 40px; border-radius: 50%; color: var(--ink, #2f2619); flex-shrink: 0; }
.mn-search:hover { background: var(--sand, #efe3d2); }
.mn-prof { flex-shrink: 0; }
.mn-prof .mn-top { padding: 8px 10px; }
.mn-prof .mn-top span { display: none; }
.mn-burger { display: none; background: none; border: 1px solid var(--line, #e3d3bd); border-radius: 12px; padding: 8px; color: var(--ink, #2f2619); cursor: pointer; }
.mn-panel::before { content: ''; position: absolute; left: 0; right: 0; top: -10px; height: 10px; }
.mn-prof.is-current > .mn-top { color: var(--rust, #a9471f); background: none; }
/* the header container stops at 1360px, so from 1200px up the eight sections share one compact spacing (the profile button is icon-only) */
@media (min-width: 1200px) { .mn-top { padding: 10px 6px; letter-spacing: .05em; font-size: 12px; gap: 4px; } }
@media (min-width: 1200px) and (max-width: 1365px) { .site-header .container { gap: 10px; } .mn-top { padding: 10px 3px; letter-spacing: .02em; font-size: 11.5px; } }
@media (hover: hover) and (min-width: 1200px) { .mn-item:hover > .mn-panel { display: block; } }
@media (max-width: 1199px) {
  .mn-burger { display: inline-flex; margin-left: 0; }
  .mn-search { margin-left: auto; }
  .mn { display: none; position: absolute; top: 100%; left: 0; right: 0; max-height: calc(100vh - 70px); overflow-y: auto; background: var(--paper, #fcf8f2);
    padding: 10px 14px 18px; border-bottom: 1px solid var(--line, #e3d3bd); box-shadow: 0 18px 40px rgba(47,38,25,.12); }
  .mn.open { display: block; }
  .mn-list { flex-direction: column; }
  .mn-top { width: 100%; justify-content: space-between; padding: 14px 12px; font-size: 13px; }
  .mn-item.is-current > .mn-top { color: var(--rust, #a9471f); background: none; }
  .mn-groups { grid-template-columns: 1fr; }
  .mn-panel, .mn-panel.mn-wide, .mn-panel.mn-cols { position: static; min-width: 0; box-shadow: none; border: 0; padding: 0 0 8px 8px; background: none; }
  .mn-prof .mn-panel { position: absolute; top: calc(100% + 8px); right: 0; left: auto; min-width: 240px; padding: 10px; background: var(--paper, #fcf8f2);
    box-shadow: 0 18px 40px rgba(47,38,25,.16); border: 1px solid var(--line, #e3d3bd); }
}
.mn-mob { display: none; }
@media (max-width: 600px) {
  .mn-panel a small { display: none; }
  .mn-mob { display: block; }
  .mn-prof { display: none; }
  .site-header .container, .mt-nav { gap: 8px; }
}
@media (max-width: 400px) {
  .brand-name { font-size: 24px; }
  .mt-nav .mt-name { font-size: 21px; }
  #mt-user .mt-signin { padding: 9px 11px; letter-spacing: .06em; }
  .mn-search { width: 34px; }
}
/* phones: logo, search, theme, menu and Sign in must fit in one row (375 px needed ~400 px before) */
@media (max-width: 420px) {
  .site-header .container { gap: 6px; padding-left: 14px; padding-right: 14px; }
  .brand-name { font-size: 21px; }
  .brand-sub { font-size: 9px; letter-spacing: .12em; }
  #mt-user .mt-signin { padding: 8px 9px; font-size: 11px; letter-spacing: .04em; }
}
@media (max-width: 350px) {
  .site-header .container { gap: 4px; padding-left: 10px; padding-right: 10px; }
  .brand-name { font-size: 18px; }
  .mn-search, .hd-theme { width: 32px; height: 32px; }
  .menu-btn { width: 38px; }
  #mt-user .mt-signin { padding: 7px 7px; font-size: 10.5px; letter-spacing: .02em; }
}
'''

NAV_JS = r'''
/* main navigation: disclosure menus, keyboard, phone menu, current section */
(function () {
  var nav = document.getElementById('site-nav');
  if (!nav || nav.getAttribute('data-ready')) return;
  nav.setAttribute('data-ready', '1');
  var tops = Array.prototype.slice.call(document.querySelectorAll('.mn-top'));
  function close(except) {
    tops.forEach(function (b) { if (b !== except) b.setAttribute('aria-expanded', 'false'); });
  }
  tops.forEach(function (b) {
    b.addEventListener('click', function (e) {
      e.stopPropagation();
      var open = b.getAttribute('aria-expanded') !== 'true';
      close(b); b.setAttribute('aria-expanded', String(open));
    });
    b.addEventListener('keydown', function (e) {
      if (e.key === 'ArrowDown') {
        e.preventDefault(); close(b); b.setAttribute('aria-expanded', 'true');
        var f = b.nextElementSibling && b.nextElementSibling.querySelector('a'); if (f) f.focus();
      }
    });
  });
  Array.prototype.forEach.call(document.querySelectorAll('.mn-panel'), function (p) {
    p.addEventListener('keydown', function (e) {
      var links = Array.prototype.slice.call(p.querySelectorAll('a')), i = links.indexOf(document.activeElement);
      if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
        e.preventDefault(); var n = links[(i + (e.key === 'ArrowDown' ? 1 : links.length - 1)) % links.length]; if (n) n.focus();
      }
    });
  });
  document.addEventListener('keydown', function (e) {
    if (e.key !== 'Escape') return;
    var open = tops.filter(function (b) { return b.getAttribute('aria-expanded') === 'true'; })[0];
    close(); if (open) open.focus();
  });
  document.addEventListener('click', function (e) { if (!e.target.closest('.mn-item')) close(); });
  var burger = document.querySelector('.mn-burger');
  if (burger) burger.addEventListener('click', function (e) {
    e.stopPropagation();
    var open = nav.classList.toggle('open');
    burger.setAttribute('aria-expanded', String(open));
  });
  document.addEventListener('click', function (e) {
    if (nav.classList.contains('open') && !e.target.closest('#site-nav')) { nav.classList.remove('open'); if (burger) burger.setAttribute('aria-expanded', 'false'); }
  });
  // the header search icon opens the home page search (index.html#search)
  function focusSearch() {
    if (location.hash !== '#search') return;
    var i = document.getElementById('guide-search');
    if (i) { i.scrollIntoView({ block: 'center' }); i.focus(); }
  }
  focusSearch(); window.addEventListener('hashchange', focusSearch);
  // current section: the longest nav link that is a prefix of this page; guide pages fall back to their track
  var here = decodeURI(location.pathname.replace(/^\//, '').replace(/index\.html$/, '')), best = null, bestLen = 0;
  Array.prototype.forEach.call(nav.querySelectorAll('.mn-panel a'), function (a) {
    var u = a.getAttribute('href').split('#')[0].replace(/index\.html$/, '');
    if (u && here.indexOf(u) === 0 && u.length > bestLen) { best = a; bestLen = u.length; }
  });
  var sec = best ? best.closest('.mn-item') : null;
  if (!sec && window.MT_PAGE && window.MT_PAGE.kind === 'guide') sec = nav.querySelector('.mn-item[data-sec="' + (window.MT_PAGE.track === 'interview' ? 'interview' : 'learn') + '"]');
  if (!sec && here === 'my-learning.html') sec = document.querySelector('.mn-prof');
  if (sec) sec.classList.add('is-current');
  Array.prototype.forEach.call(document.querySelectorAll('.mn-panel a'), function (a) {
    var h = a.getAttribute('href');
    if (h.indexOf('#') < 0 && h.replace(/index\.html$/, '') === here) a.setAttribute('aria-current', 'page');
  });
})();
'''
