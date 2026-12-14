"""Helpers for editing the study guide sources in tools/guides/."""
import html, os, re

GUIDE_SRC = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'guides')

def load(path):
    """(file, None, article source) of a study guide. The source is tools/guides/<name>; the page itself is generated."""
    src = os.path.join(GUIDE_SRC, os.path.basename(path))
    with open(src, encoding='utf-8') as fh:
        return src, None, fh.read()

def save(path, s, m, tpl):
    """Writes the article source back. Run tools/build_site.py afterwards to rebuild the page."""
    with open(os.path.join(GUIDE_SRC, os.path.basename(path)), 'w', encoding='utf-8', newline='\n') as fh:
        fh.write(tpl)

def code(x):
    return f'<code style="background: #f7e1e8; padding: 2px 7px; border-radius: 6px;">{x}</code>'

def tighten(src, width=68):
    """On lines wider than the code box, shrink the padding before a trailing '  # comment'."""
    out = []
    for line in src.split('\n'):
        if len(line) > width and '  #' in line:
            code_part, comment = line.split('  #', 1)
            line = code_part.rstrip() + '  # ' + comment.lstrip(' ')
        out.append(line)
    return '\n'.join(out)

def pre(x):
    return ('<pre style="background: #3a2030; color: #fbf1f4; padding: 18px 22px; border-radius: 16px; '
            'font-size: 14px; overflow-x: auto; line-height: 1.7;">' + nobind(html.escape(tighten(x.strip('\n')))) + '</pre>')

def nobind(x):
    # the page runtime interpolates {{ ... }} in text nodes; split the braces so they render literally
    return x.replace('{{', '{<span></span>{')

def p(x):
    return f'<p style="font-size: 16px; line-height: 1.75;">{x}</p>'

def note(x):
    return f'<p style="font-size: 15px; color: #5e4a55; line-height: 1.65; margin-top: 10px;">{x}</p>'

def h3(x):
    return f'<h3 style="font-size: 19px; margin: 28px 0 10px;">{x}</h3>'

def ul(items):
    return ('<ul style="font-size: 16px; line-height: 1.8; padding-left: 22px;">'
            + ''.join(f'<li>{i}</li>' for i in items) + '</ul>')

def table(head, rows):
    th = 'text-align: left; padding: 9px 14px;'
    out = ['<sc-raw-table style="width: 100%; border-collapse: collapse; font-size: 14.5px;">',
           '<sc-raw-thead><sc-raw-tr style="background: #f7e1e8;">'
           + ''.join(f'<sc-raw-th style="{th}">{h}</sc-raw-th>' for h in head)
           + '</sc-raw-tr></sc-raw-thead><sc-raw-tbody>']
    for i, r in enumerate(rows):
        st = 'padding: 9px 14px;' + ('' if i == len(rows) - 1 else ' border-bottom: 1px solid #ecc8d4;')
        out.append('<sc-raw-tr>' + ''.join(f'<sc-raw-td style="{st}">{c}</sc-raw-td>' for c in r) + '</sc-raw-tr>')
    out.append('</sc-raw-tbody></sc-raw-table>')
    return ''.join(out)

def tiles(items, cols=2):
    return (f'<div style="display: grid; grid-template-columns: repeat({cols}, 1fr); gap: 14px;">'
            + ''.join(f'<div style="background: #f7e1e8; border-radius: 16px; padding: 16px 20px;">'
                      f'<strong style="font-size: 14.5px;">{t}</strong>'
                      f'<div style="font-size: 14px; color: #5e4a55; margin-top: 6px; line-height: 1.55;">{d}</div></div>'
                      for t, d in items) + '</div>')

def make_page(root, filename, kicker, title, subtitle, sections, letter):
    """Create a new reference page from the Data Lake page's bundle. sections: (id, title, [blocks])."""
    contents = ''.join(f'      <a href="#{sid}" style="text-decoration: none;">{i}. {t}</a>\n'
                       for i, (sid, t, _) in enumerate(sections, 1))
    bodies = ''
    for i, (sid, t, blocks) in enumerate(sections, 1):
        margin = '0 0 16px' if i == 1 else '40px 0 16px'
        bodies += (f'  <h2 id="{sid}" style="font-size: 28px; color: #9d2f5e; margin: {margin};">{i}. {t}</h2>\n'
                   + ''.join(f'  {b}\n' for b in blocks) + '\n')
    page = f'''<doc-page margin="0.9in">
  <a href="Reference Docs Index.html" style="display: inline-block; text-decoration: none; background: #f3d9e4; color: #7c2a52; font-weight: 700; font-size: 12px; letter-spacing: 0.06em; text-transform: uppercase; padding: 6px 16px; border-radius: 999px; margin-bottom: 24px;">← Reference Library</a>

  <div style="font-size: 13px; font-weight: 700; letter-spacing: 0.08em; text-transform: uppercase; color: #94506f; margin-bottom: 8px;">{kicker}</div>
  <h1 style="font-size: 46px; color: #2b1e25; margin: 0 0 14px; line-height: 1.1;">{title}</h1>
  <p style="font-size: 18px; line-height: 1.65; color: #5e4a55; margin: 0 0 40px; max-width: 640px;">{subtitle}</p>

  <div style="background: #f7e1e8; border-radius: 20px; padding: 24px 28px; margin-bottom: 48px;">
    <div style="font-size: 13px; font-weight: 700; letter-spacing: 0.06em; text-transform: uppercase; color: #94506f; margin-bottom: 12px;">Contents</div>
    <div style="display: grid; grid-template-columns: repeat(2, 1fr); gap: 6px 24px; font-size: 15px;">
{contents}    </div>
  </div>

{bodies}</doc-page>'''
    s, m, tpl = load(root + '/Data Lake Reference.html')
    tpl = re.sub(r'<doc-page.*</doc-page>', lambda _: page, tpl, flags=re.S)
    s = s.replace('text-anchor="middle">L</text>', f'text-anchor="middle">{letter}</text>', 1)
    m = re.search(r'(<script type="__bundler/template">)(.*?)(</script>)', s, re.S)
    save(root + '/' + filename, s, m, tpl)

def index_card(href, kicker, title, desc):
    return f'''
      <a href="{href}" style="text-decoration: none; color: inherit; background: #f7e1e8; border-radius: 24px; padding: 28px 28px 24px; display: flex; flex-direction: column; gap: 10px; box-shadow: 0 1px 2px rgba(157,47,94,0.08);">
        <div style="font-size: 13px; font-weight: 700; letter-spacing: 0.06em; text-transform: uppercase; color: #94506f;">{kicker}</div>
        <div style="font-family: Caprasimo, serif; font-size: 26px;">{title}</div>
        <div style="font-size: 15px; line-height: 1.6; color: #5e4a55;">{desc}</div>
      </a>
'''

def add_index_cards(root, cards):
    """Append cards after the last card in the grid of both index pages; skips cards already present."""
    for f in ['index.html', 'Reference Docs Index.html']:
        path = root + '/' + f
        s, m, t = load(path)
        new = ''.join(cd for href, cd in cards if f'href="{href}"' not in t)
        if not new:
            continue
        last = t.rindex('</a>\n', 0, t.rindex('</div>\n  </div>\n</div>')) + len('</a>\n')
        save(path, s, m, t[:last] + new + t[last:])
        print('updated', f)

def append_sections(path, sections):
    """sections: list of (id, title, [html blocks]). Skips ids already present."""
    s, m, tpl = load(path)
    existing = re.findall(r'<h2 id="([^"]+)"', tpl)
    n = len(existing)
    links, bodies = [], []
    for sid, title, blocks in sections:
        if sid in existing:
            continue
        n += 1
        links.append(f'      <a href="#{sid}" style="text-decoration: none;">{n}. {title}</a>\n')
        bodies.append(f'  <h2 id="{sid}" style="font-size: 28px; color: #9d2f5e; margin: 40px 0 16px;">{n}. {title}</h2>\n'
                      + ''.join(f'  {b}\n' for b in blocks))
    if not bodies:
        return 0
    # contents: insert after the last contents link
    last = list(re.finditer(r'      <a href="#[^"]+" style="text-decoration: none;">[^\n]*</a>\n', tpl))[-1]
    tpl = tpl[:last.end()] + ''.join(links) + tpl[last.end():]
    i = tpl.rindex('</doc-page>')
    tpl = tpl[:i] + '\n' + ''.join(bodies) + tpl[i:]
    save(path, s, m, tpl)
    return len(bodies)
