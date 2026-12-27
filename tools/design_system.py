"""The shared design system: colour tokens, light and dark theme, and the layout of learning pages.

The design standard is the Python reference page. Sources, all plain files:
  tools/design/tokens.css   colours, fonts and radius for both themes, the theme switch
  tools/design/learn.css    tabs, toolbar, three columns, text, code, cards
  tools/design/guide.css    the content blocks of the study guides (notes, questions, diagrams)
  tools/design/learn.js     theme switch, topic list, search, "on this page", code tools
build_site.py puts them into assets/site.css, assets/site.js and assets/guide.js, which every page loads.
"""
import html, os, re

HERE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'design')

def _read(name):
    with open(os.path.join(HERE, name), encoding='utf-8') as fh:
        return fh.read().replace('\r\n', '\n')

TOKENS_CSS, LEARN_CSS, GUIDE_CSS, LEARN_JS = (_read(n) for n in ('tokens.css', 'learn.css', 'guide.css', 'learn.js'))

# Runs before the stylesheet, so the first paint already has the right colours. mt_py_theme is the older, Python-only setting.
THEME_HEAD = ('''<script>(function (d) { var t; try { t = localStorage.getItem('mt_theme') || localStorage.getItem('mt_py_theme');
if (localStorage.getItem('mt_py_side') === '0') d.setAttribute('data-py-side', '0'); } catch (e) {}
if (t !== 'dark' && t !== 'light') t = window.matchMedia && matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light';
d.setAttribute('data-theme', t); if (t === 'dark') { var m = document.querySelector('meta[name="theme-color"]'); if (m) m.content = '#1b1510'; }
})(document.documentElement);</script>
''')

_SVG = '<svg width="19" height="19" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{}</svg>'
_MOON = _SVG.format('<path d="M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5z"/>')
_SUN = _SVG.format('<circle cx="12" cy="12" r="4"/><path d="M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4"/>')
HEADER_TOGGLE = (f'<button type="button" class="hd-theme" data-theme-toggle title="Light or dark mode"><span class="th-d">{_MOON}<span class="py-vh">Dark mode</span></span>'
                 f'<span class="th-l">{_SUN}<span class="py-vh">Light mode</span></span></button>')

INDEX = 'assets/learn-index.json'      # sections, questions, practice and courses of the whole site (written by build_site.py)

def toolbar(index=INDEX, label='Search this site', placeholder='Search topics, questions and code ( / )', near='', topics=True):
    """Topics button and search box (the theme switch is in the header). near: addresses starting with this rank first."""
    t = '<button type="button" class="py-tool py-sidebtn" aria-controls="py-side" aria-expanded="true" hidden>☰ Topics</button>\n      ' if topics else ''
    return f'''<div class="py-tools">
      {t}<div class="py-search"><label class="py-vh" for="py-find">{label}</label>
        <input id="py-find" type="search" placeholder="{placeholder}" data-index="{index}"{f' data-near="{html.escape(near)}"' if near else ''} autocomplete="off" role="combobox" aria-expanded="false" aria-controls="py-found" aria-autocomplete="list" disabled>
        <ul id="py-found" role="listbox" aria-label="Search results" hidden></ul></div>
    </div>'''

def tabs(items, label, current=0):
    """Section tabs. items: (name, address); the list must hold real pages or headings only."""
    if len(items) < 2:
        return ''
    return f'<nav class="py-tabs" aria-label="{html.escape(label)}"><ul>' + ''.join(
        f'<li><a href="{u}"{" aria-current=page" if i == current else ""}>{n}</a></li>' for i, (n, u) in enumerate(items)) + '</ul></nav>'

def stages(key, items, label, h='h3'):
    """Learning stages as pastel cards (CSS: learn.css 'learning stages'; script: learn.js). items: dicts with
    title (html), meta (html, optional), body (html), tick (id, title, url) for a Completed box, known (id) for an
    'I already know this' box, anchor (id, optional). Ticks are MT_P topics, so they show in My learning; known stages are
    stored apart (MT_P.setKnown) and never counted as done. Day checkboxes inside a stage (.ge-days input[data-topic]) make
    the stage complete when all are ticked."""
    out = []
    for i, it in enumerate(items):
        acts = ''
        if it.get('tick'):
            tid, tt, tu = it['tick']
            acts += (f'<label class="ge-tick" hidden><input type="checkbox" data-topic="{html.escape(tid)}" data-title="{html.escape(tt)}" '
                     f'data-url="{html.escape(tu)}"> Completed</label>')
        if it.get('known'):
            acts += f'<label class="ge-skip" hidden><input type="checkbox" data-known="{html.escape(it["known"])}"> I already know this</label>'
        anchor = f' id="{it["anchor"]}"' if it.get('anchor') else ''
        meta = f'<p class="ge-meta">{it["meta"]}<span data-stage-count></span></p>' if it.get('meta') else ''
        out.append(f'<li class="ge-stage ge-c{i % 4 + 1}"{anchor}><{h}><span class="ge-sn">{i + 1}</span><span>{it["title"]}</span>'
                   f'<span class="ge-state" aria-live="polite"></span></{h}>{meta}{it.get("body", "")}'
                   + (f'<div class="ge-acts">{acts}</div>' if acts else '') + '</li>')
    return f'<ol class="ge-stages" data-stages="{html.escape(key)}" aria-label="{html.escape(label)}">' + ''.join(out) + '</ol>'


def plan_stages(key, label, rows, url, unit='Day', group=False, h='h4'):
    """A preparation plan as learning stages. rows: (when, text html, more html, meta html or ''). group=True puts day rows
    into weeks (by the first day of each row); otherwise every row is a stage. Each stage gets a Completed box (topic
    '<key>-s<n>') and an 'I already know this' box."""
    import re as _re

    def when(w):
        w = w.replace('-', '–')
        return w if w[:1].isalpha() else f'{unit}s {w}' if '–' in w else f'{unit} {w}'
    items = []
    if group:
        weeks = {}
        for r in rows:
            weeks.setdefault((int(_re.match(r'\d+', r[0]).group(0)) - 1) // 7 + 1, []).append(r)
        for g, grp in weeks.items():
            lo, hi = grp[0][0].replace('-', '–').split('–')[0], grp[-1][0].replace('-', '–').split('–')[-1]
            days = ''.join(f'<li><span class="ge-when">{when(w)}</span><div class="ge-what">{t}' + (f'<small>{m}</small>' if m else '') + '</div></li>'
                           for w, t, m, _ in grp)
            items.append(dict(title=f'Week {g}', meta=(f'{unit}s {lo}–{hi}' if lo != hi else f'{unit} {lo}') + f' · {len(grp)} {"step" if len(grp) == 1 else "steps"}',
                              body=f'<ol class="ge-days">{days}</ol>'))
    else:
        for w, t, m, meta in rows:
            items.append(dict(title=when(w), meta=meta, body=f'<p>{t}</p>' + (f'<p class="ge-next">{m}</p>' if m else '')))
    for n, it in enumerate(items, 1):
        it['tick'] = (f'{key}-s{n}', f'{label}: {html.unescape(_re.sub("<[^>]+>", "", it["title"]))}', url)
        it['known'] = f'{key}-s{n}'
    return stages(key, items, label, h)


def crumbs(items):
    """items: (html name, address); the last one is the current page."""
    return ('<nav class="crumbs" aria-label="Breadcrumb">' + '<span aria-hidden="true">/</span>'.join(
        f'<a href="{u or "index.html"}">{n}</a>' if i < len(items) - 1 else f'<span aria-current="page">{n}</span>' for i, (n, u) in enumerate(items)) + '</nav>')

def toc_box(rows):
    """'On this page' for tablets and phones, where the right column is not shown."""
    return ('<details class="py-otp"><summary>On this page</summary><ul>' + ''.join(f'<li><a href="{u}">{n}</a></li>' for n, u in rows) + '</ul></details>') if rows else ''

# ---------------------------------------------------------------- fixed colours in the older component styles -> tokens
_DARK_BLOCK = ('qa-code', 'qa-copy', 'calc-cmd', 'sx-editor', 'qc-code', 'ts-body pre')
_SWAP = {'#e7ebd5': '--ok-soft', '#eef0e1': '--ok-soft2', '#4e5a22': '--ok-text', '#f6e1d5': '--bad-soft', '#9a3f1a': '--bad-text',
         '#f7ebc8': '--warn-soft', '#7a5a0c': '--warn-text', '#6a4e0a': '--warn-text2', '#fdf3d8': '--hint-soft', '#f3d98b': '--mark',
         '#9a8a74': '--code-muted', '#a3261b': '--err', '#8f7f6a': '--dg-line0', '#f5dfa6': '--dg-warn0', '#b8891f': '--dg-warn1',
         '#a9471f': '--rust', '#8a3716': '--rust-dark', '#e3d3bd': '--line', '#66594a': '--muted', '#2f2619': '--ink',
         'rgba(246,237,225,.96)': '--header-bg', 'rgba(252,248,242,.97)': '--bar-bg'}
_SWAP_RE = re.compile('|'.join(re.escape(k) for k in _SWAP) + r'|var\(--[\w-]+, ?(?:#[0-9a-fA-F]{3,8}|[^()]*)\)', re.I)

def themeable(css):
    """Replaces fixed colours by tokens with the same light value. Track colours and the resume builder card keep theirs."""
    css = re.sub(r':root \{.*?\n\}\n', '', css, count=1, flags=re.S)        # its tokens are in tokens.css
    out = []
    for line in css.split('\n'):
        s = line.strip()
        if s.startswith(('[data-track', '.rp')):
            out.append(line)
            continue
        if any(k in s for k in _DARK_BLOCK):                                # code stays dark in both themes
            line = line.replace('background: var(--coffee)', 'background: var(--code)').replace('background: #2b2117', 'background: var(--code)')
            line = re.sub(r'(?<![-\w])color: #(?:fcf8f1|f6ede1)', 'color: var(--code-ink)', line)
        if s.startswith(('.hero-art {', '.story-copy {')):                  # large areas: a deep rust in the dark theme, with white text
            line = line.replace('background: var(--rust)', 'background: var(--panel)')
        elif 'sh-toast' not in s:
            line = re.sub(r'(?<![-\w])color: #fff\b', 'color: var(--on-accent)', line)
        line = re.sub(r'(?<![-\w])fill: #fff\b', 'fill: var(--on-accent)', line)
        line = re.sub(r'background: #fff\b', 'background: var(--field)', line)
        line = re.sub(r'(background: var\(--mustard\);[^}]*?)(?<![-\w])color: var\(--ink\)', r'\1color: rgb(47, 38, 25)', line)
        line = line.replace('color: #702d55', 'color: var(--brand-link)')
        line = re.sub(r'(?<![-\w])color: var\(--lav\)', 'color: var(--lav-text)', line)
        line = _SWAP_RE.sub(lambda m: f'var({_SWAP[m.group(0).lower()]})' if m.group(0).lower() in _SWAP else m.group(0), line)
        out.append(line)
    css = '\n'.join(out)
    for n, bg, ink in (('1', 'var(--lv1)', 'var(--lv1-t)'), ('2', 'var(--lv2)', 'var(--lv2-t)'), ('3', 'var(--lv3)', 'var(--lv3-t)'), ('4', 'var(--lv4)', 'var(--lv4-t)')):
        css = re.sub(rf'\.lvl-{n} \{{[^}}]*\}}', f'.lvl-{n} {{ background: {bg}; color: {ink}; }}', css, count=1)
    return css

def site_css(css):
    return '/* MiTechShots site styles (generated by build_site.py from tools/design/ and the component styles) */\n' + \
        TOKENS_CSS + themeable(css) + LEARN_CSS + GUIDE_CSS
