"""Technical SEO audit of the built site (no network needed, no paid tools).

Usage:  python tools/seo_audit.py [site root] [--live] [--json out.json]

Checks every .html file the site serves: title, meta description, canonical, robots, H1, Open Graph, JSON-LD
(syntax and Google's required fields for the types we use), internal links (static HTML only, the way a crawler
sees them), orphan pages, sitemap coverage and lastmod. --live also requests every sitemap URL and the duplicate
home page addresses from mitechshots.com and reports the HTTP status codes.
"""
import html
import json
import os
import re
import sys
import urllib.parse
from collections import Counter, defaultdict

BASE = 'https://mitechshots.com/'
SKIP_DIRS = {'.git', 'tools', 'node_modules', '.wrangler'}


def page_url(rel):
    """file path relative to the site root -> public URL path (as in the sitemap)."""
    rel = rel.replace(os.sep, '/')
    if rel == 'index.html':
        return ''
    if rel.endswith('/index.html'):
        rel = rel[:-len('index.html')]
    return urllib.parse.quote(rel, safe='/')


def strip_scripts(s):
    return re.sub(r'<(script|style|template|noscript)\b[^>]*>.*?</\1>', ' ', s, flags=re.S | re.I)


def text(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s))).strip()


def meta(head, attr, name):
    m = re.search(r'<meta\s+' + attr + r'="' + re.escape(name) + r'"\s+content="([^"]*)"', head) or \
        re.search(r'<meta\s+content="([^"]*)"\s+' + attr + r'="' + re.escape(name) + r'"', head)
    return html.unescape(m.group(1)) if m else None


def check_ld(obj, problems):
    """Google's required and recommended fields for the structured data types the site uses."""
    items = obj.get('@graph', [obj]) if isinstance(obj, dict) else obj
    types = []
    for it in items:
        t = it.get('@type')
        types.append(t)
        if t in ('Article', 'TechArticle', 'BlogPosting', 'NewsArticle'):
            if not it.get('headline'):
                problems.append(f'{t}: missing headline')
            elif len(it['headline']) > 110:
                problems.append(f'{t}: headline over 110 characters')
            for k in ('image', 'datePublished', 'author'):
                if not it.get(k):
                    problems.append(f'{t}: missing recommended {k}')
            a = it.get('author')
            if isinstance(a, dict) and not a.get('name'):
                problems.append(f'{t}: author without name')
        elif t == 'BreadcrumbList':
            els = it.get('itemListElement') or []
            if not els:
                problems.append('BreadcrumbList: empty')
            for i, e in enumerate(els, 1):
                if e.get('position') != i:
                    problems.append(f'BreadcrumbList: position {e.get("position")} should be {i}')
                if not e.get('name'):
                    problems.append('BreadcrumbList: item without name')
                if i < len(els) and not e.get('item'):
                    problems.append('BreadcrumbList: item without URL (only the last may omit it)')
                if e.get('item') and not str(e['item']).startswith(BASE):
                    problems.append(f'BreadcrumbList: item URL not absolute on this site: {e["item"]}')
        elif t in ('Review', 'AggregateRating') or (isinstance(it, dict) and 'aggregateRating' in it):
            problems.append(f'{t}: ratings or reviews present (must not be fabricated)')
        elif t == 'FAQPage':
            for q in it.get('mainEntity', []):
                if not (q.get('name') and q.get('acceptedAnswer', {}).get('text')):
                    problems.append('FAQPage: question without name or answer')
    return types


def audit(root):
    pages = {}
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if d not in SKIP_DIRS and not d.startswith('.')]
        for f in fn:
            if f.endswith('.html'):
                rel = os.path.relpath(os.path.join(dp, f), root)
                pages[page_url(rel)] = rel
    sm_raw = open(os.path.join(root, 'sitemap.xml'), encoding='utf-8').read()
    sitemap = {}
    for loc, lm in re.findall(r'<loc>([^<]+)</loc>\s*<lastmod>([^<]+)</lastmod>', sm_raw):
        sitemap[loc[len(BASE):] if loc.startswith(BASE) else loc] = lm
    robots = open(os.path.join(root, 'robots.txt'), encoding='utf-8').read()

    info, inbound, broken = {}, defaultdict(set), []
    for url, rel in sorted(pages.items()):
        s = open(os.path.join(root, rel), encoding='utf-8', errors='replace').read()
        head = s[:s.find('</head>')] if '</head>' in s else s[:20000]
        body = s[s.find('<body'):] if '<body' in s else s
        p = {'file': rel, 'problems': []}
        m = re.search(r'<title>(.*?)</title>', head, re.S)
        p['title'] = text(m.group(1)) if m else None
        p['desc'] = meta(head, 'name', 'description')
        m = re.search(r'<link rel="canonical" href="([^"]+)"', head)
        p['canonical'] = m.group(1) if m else None
        rob = meta(head, 'name', 'robots') or ''
        p['noindex'] = 'noindex' in rob
        p['refresh'] = 'http-equiv="refresh"' in head
        p['og_image'] = meta(head, 'property', 'og:image')
        p['og_title'] = meta(head, 'property', 'og:title')
        vis = strip_scripts(body)
        p['h1'] = len(re.findall(r'<h1\b', vis))
        p['words'] = len(text(vis).split())
        p['lang'] = bool(re.search(r'<html[^>]+lang=', s[:500]))
        p['viewport'] = 'name="viewport"' in head
        p['ld_types'], ld_problems = [], []
        for blk in re.findall(r'<script type="application/ld\+json">(.*?)</script>', s, re.S):
            try:
                p['ld_types'] += check_ld(json.loads(blk), ld_problems)
            except Exception as e:
                ld_problems.append(f'JSON-LD does not parse: {e}')
        p['ld_problems'] = ld_problems
        imgs = re.findall(r'<img\b[^>]*>', vis)
        p['img_no_alt'] = sum(1 for i in imgs if not re.search(r'\salt=', i))
        # links as a crawler sees them: <a href> in the HTML, outside scripts
        has_base = '<base href="/">' in head
        page_dir = '' if has_base else os.path.dirname(rel).replace(os.sep, '/')
        for href in re.findall(r'<a\b[^>]*\shref="([^"]*)"', vis):
            href = html.unescape(href)
            if not href or href.startswith(('#', 'mailto:', 'tel:', 'javascript:')):
                continue
            if href.startswith(('http://', 'https://', '//')):
                if not href.startswith(BASE):
                    continue
                path = href[len(BASE):]
            elif href.startswith('/'):
                path = href[1:]
            else:
                path = (page_dir + '/' if page_dir else '') + href
            path = urllib.parse.unquote(path.split('#')[0].split('?')[0])
            path = os.path.normpath(path).replace(os.sep, '/') if path else ''
            if path in ('.', ''):
                path = ''
            target_rel = (path + '/index.html') if path and os.path.isdir(os.path.join(root, path)) else (path or 'index.html')
            if path.endswith('/'):
                target_rel = path + 'index.html'
            t_url = page_url(target_rel) if target_rel.endswith('.html') else None
            if not os.path.exists(os.path.join(root, target_rel)):
                broken.append((url, href))
            elif t_url is not None and t_url != url:
                inbound[t_url].add(url)
        info[url] = p

    # page-level findings
    indexable = []
    for url, p in info.items():
        pr = p['problems']
        public = not p['noindex'] and not p['refresh'] and not url.startswith(('tools/',))
        p['indexable'] = public and p['canonical'] == BASE + url
        if public:
            if not p['title']: pr.append('missing title')
            elif len(p['title']) > 70: pr.append(f'title {len(p["title"])} characters (shown truncated over ~60)')
            if not p['desc']: pr.append('missing meta description')
            elif len(p['desc']) < 50: pr.append(f'meta description only {len(p["desc"])} characters')
            elif len(p['desc']) > 170: pr.append(f'meta description {len(p["desc"])} characters (truncated over ~160)')
            if not p['canonical']: pr.append('missing canonical')
            elif p['canonical'] != BASE + url: pr.append(f'canonical points elsewhere: {p["canonical"]}')
            if p['h1'] != 1: pr.append(f'{p["h1"]} H1 headings in the HTML')
            if not p['og_image']: pr.append('missing og:image')
            if p['img_no_alt']: pr.append(f'{p["img_no_alt"]} images without alt')
            if not p['viewport']: pr.append('missing viewport')
            pr += p['ld_problems']
        if p['indexable']:
            indexable.append(url)
    titles = Counter(p['title'] for u, p in info.items() if p['indexable'])
    descs = Counter(p['desc'] for u, p in info.items() if p['indexable'])
    for u in indexable:
        p = info[u]
        if titles[p['title']] > 1: p['problems'].append('duplicate title')
        if descs[p['desc']] > 1: p['problems'].append('duplicate meta description')
    in_sm = set(sitemap)
    report = {
        'html_files': len(info),
        'indexable': len(indexable),
        'not_indexable': sorted((u or '/', 'noindex' if p['noindex'] else 'redirect' if p['refresh'] else f'canonical -> {p["canonical"]}')
                                for u, p in info.items() if not p['indexable']),
        'sitemap_urls': len(sitemap),
        'indexable_not_in_sitemap': sorted(set(indexable) - in_sm),
        'sitemap_not_indexable': sorted(u for u in in_sm if u not in info or not info[u]['indexable']),
        'sitemap_bad_lastmod': sorted(u for u, lm in sitemap.items() if not re.match(r'\d{4}-\d\d-\d\d$', lm)),
        'orphans': sorted(u for u in indexable if u and not (inbound[u] - {u})),
        'broken_links': sorted(set(broken)),
        'missing_title': sorted(u for u in indexable if not info[u]['title']),
        'missing_description': sorted(u for u in indexable if not info[u]['desc']),
        'duplicate_titles': {t: n for t, n in titles.items() if n > 1},
        'duplicate_descriptions': {d[:80]: n for d, n in descs.items() if n > 1},
        'thin_pages': sorted((u, info[u]['words']) for u in indexable if info[u]['words'] < 250),
        'robots_txt': robots.strip(),
        'problems': {u or '/': info[u]['problems'] for u in sorted(info) if info[u]['problems'] and info[u]['indexable']},
        'ld_types': Counter(t for p in info.values() for t in p['ld_types']),
    }
    return report, info, sitemap


def live(sitemap):
    import concurrent.futures as cf
    import urllib.request

    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a, **k):
            return None
    opener = urllib.request.build_opener(NoRedirect)

    def status(u):
        try:
            r = opener.open(urllib.request.Request(u, method='HEAD', headers={'User-Agent': 'mitechshots-seo-audit'}), timeout=20)
            return u, r.status, ''
        except urllib.error.HTTPError as e:
            return u, e.code, e.headers.get('Location', '')
        except Exception as e:
            return u, 0, str(e)
    urls = [BASE + u for u in sitemap] + [BASE + 'index.html', 'http://mitechshots.com/', 'https://www.mitechshots.com/',
                                          BASE + 'no-such-page-xyz/']
    with cf.ThreadPoolExecutor(6) as ex:
        res = list(ex.map(status, urls))
    return res


if __name__ == '__main__':
    root = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('--') else '.'
    rep, info, sm = audit(root)
    out = dict(rep)
    if '--live' in sys.argv:
        res = live(sm)
        out['live_status'] = Counter(str(c) for _, c, _ in res)
        out['live_non_200'] = [(u, c, loc) for u, c, loc in res if c != 200]
    if '--json' in sys.argv:
        json.dump(out, open(sys.argv[sys.argv.index('--json') + 1], 'w', encoding='utf-8'), indent=1, ensure_ascii=False, default=list)
    for k, v in out.items():
        if isinstance(v, (list, dict, Counter)):
            print(f'{k}: {len(v)}')
            for x in (list(v.items()) if isinstance(v, dict) else v)[:40]:
                print('   ', x)
        else:
            print(f'{k}: {v}')
