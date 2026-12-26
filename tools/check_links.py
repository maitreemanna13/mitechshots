"""Link, anchor and asset check for the built site, as a browser resolves the links.

    python tools/check_links.py .                 # report; exit 1 when a confirmed internal link is broken
    python tools/check_links.py . --external      # also request every external link (slow; 401/403/429 are "unverified")
    python tools/check_links.py . --csv out.csv   # one row per problem link

What it checks on every .html page (tools/, node_modules and dot folders skipped):
- <a href>, <img src/srcset>, <source src/srcset>, <script src>, <link href> (stylesheet, icon, preload, manifest),
  resolved like a browser: against <base href> when the page has one, else against the page's own address.
- The target file exists (GitHub Pages: "x/" -> x/index.html, "x" -> x, x.html or a redirect to x/).
- The #anchor exists on the target page (id= or name=). Anchors added by the page's own script are read from the
  ANCHOR_JS table below, so they are not reported.
- A fragment-only link (href="#x") on a page with <base href="/"> points at the home page, not at the page itself.
  That is the most common problem on this site, so it has its own category.
- Links to a legacy one-page guide (WANT in legacy_guides.py) are reported as "legacy" with the canonical address.
- Sitemap: every <loc> exists and is not a redirect page.
- Duplicate ids on a page.
"""
import html, json, os, re, sys, urllib.parse, urllib.request
from collections import Counter, defaultdict

SITE = 'https://mitechshots.com/'
SKIP_DIRS = {'tools', 'node_modules', '__pycache__', 'admin'}
# pages whose script resolves old #anchors to new pages (legacy_guides.py REDIRECTS): a link there with an old chapter id works
LEGACY_HUBS = {}
# anchors that a page's own script creates or handles, by page address prefix ('' = every page). Each was checked in a
# browser (tools/qa/anchors.mjs): the element exists after the script runs, or the script reads the hash as a route.
ANCHOR_JS = {
    '': {'main', 'top', 'search'},
    'my-learning.html': {'progress', 'bookmarks', 'quizzes', 'certifications'},      # dashboard sections, drawn from saved progress
    'quizzes/': {'daily', 'weekly', 'wrong', 'bookmarks', 'mock', 'review'},            # quiz centre routes (build_quizzes.py route())
    'certifications/': {'quiz-modes', 'cidr', 'cost', 'dr', 'plan-today', 'review'},    # exam quiz modes and calculators, drawn by script
}
TAG = re.compile(r'<(a|img|source|script|link|iframe)\b([^>]*)>', re.I | re.S)
ATTR = re.compile(r'([\w:-]+)\s*=\s*("([^"]*)"|\'([^\']*)\')', re.S)


def page_url(rel):
    """file path -> site address without the leading slash: x/index.html -> x/, 'A B.html' -> 'A%20B.html'"""
    rel = rel.replace(os.sep, '/')
    if rel == 'index.html':
        return ''
    if rel.endswith('/index.html'):
        rel = rel[:-len('index.html')]
    return urllib.parse.quote(rel, safe='/')


def strip_scripts(s):
    """the HTML a browser renders: scripts, styles, templates and comments removed (their text is not links)"""
    return re.sub(r'<(script|style|template|noscript)\b(?![^>]*\bsrc=)[^>]*>.*?</\1>|<!--.*?-->', ' ', s, flags=re.S | re.I)


def load(root):
    files = {}
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if not d.startswith('.') and d not in SKIP_DIRS - ({'tools', 'admin'} if dp != root else set())]   # tools/ and admin/ only at the root (site pages may be called tools/)
        for f in fn:
            if f.endswith('.html'):
                rel = os.path.relpath(os.path.join(dp, f), root).replace(os.sep, '/')
                files[page_url(rel)] = rel
    return files


@__import__('functools').lru_cache(maxsize=None)
def target_file(root, path):
    """site path (decoded, no leading slash, no query or fragment) -> (file relative to root, redirect note) or (None, None)"""
    if path in ('', '/'):
        return 'index.html', None
    full = os.path.join(root, path)
    if path.endswith('/'):
        f = path + 'index.html'
        return (f, None) if os.path.isfile(os.path.join(root, f)) else (None, None)
    if os.path.isfile(full):
        return path, None
    if os.path.isdir(full) and os.path.isfile(os.path.join(full, 'index.html')):
        return path + '/index.html', 'missing trailing slash (one redirect)'
    if os.path.isfile(full + '.html'):
        return path + '.html', None
    return None, None


def check(root, external=False):
    files = load(root)
    legacy = legacy_map(root)
    texts, ids, dup_ids, redirects = {}, {}, {}, set()
    for url, rel in files.items():
        s = open(os.path.join(root, rel), encoding='utf-8', errors='replace').read()
        texts[url] = s
        found = re.findall(r'\s(?:id|name)="([^"]+)"', strip_scripts(s))
        ids[url] = set(found) | set(re.findall(r'\sid="([^"]+)"', s))
        c = Counter(re.findall(r'\sid="([^"]+)"', strip_scripts(s)))
        d = sorted(k for k, n in c.items() if n > 1)
        if d:
            dup_ids[url] = d
        if re.search(r'http-equiv="refresh"', s[:5000], re.I):
            redirects.add(url)

    problems, n_links, n_internal, ext = [], 0, 0, defaultdict(set)
    for url, s in sorted(texts.items()):
        rel = files[url]
        head = s[:s.find('</head>')] if '</head>' in s else ''
        b = re.search(r'<base\s+href="([^"]*)"', head)
        base = urllib.parse.urljoin(SITE + url, b.group(1)) if b else SITE + url
        body = strip_scripts(s)
        for m in TAG.finditer(body):
            tag, attrs = m.group(1).lower(), {k.lower(): html.unescape(v3 if v3 is not None else v4) for k, _, v3, v4 in ATTR.findall(m.group(2))}
            refs = []
            if tag == 'a' and 'href' in attrs:
                refs.append(('href', attrs['href']))
            elif tag == 'link' and 'href' in attrs and re.search(r'stylesheet|icon|preload|manifest', attrs.get('rel', '')):
                refs.append(('href', attrs['href']))
            elif tag in ('img', 'source', 'script', 'iframe'):
                if attrs.get('src'):
                    refs.append(('src', attrs['src']))
                for part in attrs.get('srcset', '').split(','):
                    if part.strip():
                        refs.append(('srcset', part.strip().split()[0]))
            for kind, href in refs:
                href = href.strip()
                if not href or href.startswith(('mailto:', 'tel:', 'javascript:', 'data:', 'blob:', '{', '$')):
                    continue
                n_links += 1
                text = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', body[m.end():body.find('</a>', m.end())] if tag == 'a' else '')).strip()[:80]
                absu = urllib.parse.urljoin(base, href)
                sp = urllib.parse.urlsplit(absu)
                if sp.netloc and sp.netloc not in ('mitechshots.com', 'www.mitechshots.com'):
                    if sp.scheme in ('http', 'https'):
                        ext[absu.split('#')[0]].add(url)
                    continue
                n_internal += 1
                path = urllib.parse.unquote(sp.path.lstrip('/'))
                frag = urllib.parse.unquote(sp.fragment)
                row = dict(source='/' + url, text=html.unescape(text), href=href, resolved='/' + urllib.parse.quote(path) + ('#' + sp.fragment if sp.fragment else ''), tag=tag)
                # a fragment-only link on a page with <base href="/"> goes to the home page
                if b and href.startswith('#') and href != '#' and url != '':
                    row.update(problem='fragment link resolves to the home page (base href)',
                               fix=('/' + url + href) if frag in ids[url] else '', anchor='on this page' if frag in ids[url] else 'missing')
                    problems.append(row)
                    continue
                if href == '#':
                    continue
                f, note = target_file(root, path)
                if f is None:
                    row.update(problem='404: no such file', status=404)
                    problems.append(row)
                    continue
                turl = page_url(f) if f.endswith('.html') else None
                if note:
                    row.update(problem=note, status=301, fix='/' + urllib.parse.quote(path) + '/' + ('#' + sp.fragment if sp.fragment else ''))
                    problems.append(row)
                if turl in redirects:
                    row = dict(row, problem='links to a redirect page', status=200)
                    problems.append(row)
                if turl is not None and turl in legacy and frag and frag not in ids.get(turl, ()):
                    new = legacy[turl](frag)
                    row = dict(row, problem='legacy page link', status=200, fix=new or '')
                    problems.append(row)
                    continue
                if frag and turl is not None and frag not in ids.get(turl, ()) and not any(
                        turl.startswith(p) and frag in v for p, v in ANCHOR_JS.items()) and not frag.startswith(':~:'):
                    row = dict(row, problem='missing anchor on target page', status=200, anchor='missing')
                    problems.append(row)

    # quiz banks: every lesson link a question shows (art, rev, sim), resolved against <base href="/"> like the quiz pages
    quiz_refs, qdir = 0, os.path.join(root, 'assets', 'quizbank')
    for fn in sorted(os.listdir(qdir)) if os.path.isdir(qdir) else []:
        if not fn.endswith('.json'):
            continue
        for q in json.load(open(os.path.join(qdir, fn), encoding='utf-8')):
            for key in ('art', 'rev', 'sim'):
                v = q.get(key)
                u = v.get('u') if isinstance(v, dict) else v
                if not u:
                    continue
                quiz_refs += 1
                sp = urllib.parse.urlsplit(urllib.parse.urljoin(SITE, u))
                path, frag = urllib.parse.unquote(sp.path.lstrip('/')), urllib.parse.unquote(sp.fragment)
                f, _ = target_file(root, path)
                turl = page_url(f) if f and f.endswith('.html') else None
                row = dict(source=f'/assets/quizbank/{fn} ({q["id"]}, {key})', text=(v.get('t') if isinstance(v, dict) else '') or '', href=u,
                           resolved='/' + urllib.parse.quote(path) + ('#' + sp.fragment if sp.fragment else ''), tag='quiz')
                if f is None:
                    problems.append(dict(row, problem='404: no such file', status=404))
                elif frag and turl and frag not in ids.get(turl, ()) and not any(turl.startswith(p) and frag in s for p, s in ANCHOR_JS.items()):
                    problems.append(dict(row, problem='missing anchor on target page', status=200, anchor='missing'))
                elif turl in legacy and frag and frag not in ids.get(turl, ()):
                    problems.append(dict(row, problem='legacy page link', status=200, fix=legacy[turl](frag) or ''))

    sitemap = []
    smp = os.path.join(root, 'sitemap.xml')
    if os.path.isfile(smp):
        for loc in re.findall(r'<loc>([^<]+)</loc>', open(smp, encoding='utf-8').read()):
            p = loc[len(SITE):] if loc.startswith(SITE) else loc
            f, note = target_file(root, urllib.parse.unquote(p))
            if f is None:
                sitemap.append((loc, 'missing'))
            elif page_url(f) in redirects:
                sitemap.append((loc, 'redirect page'))
            elif note:
                sitemap.append((loc, note))

    ext_status = {}
    if external:
        ext_status = check_external(sorted(ext))
    return dict(pages=len(files), links=n_links, internal=n_internal, external=len(ext), problems=problems, quiz_refs=quiz_refs,
                duplicate_ids=dup_ids, sitemap=sitemap, external_status=ext_status, external_sources={k: sorted(v) for k, v in ext.items()})


def legacy_map(root):
    """legacy page address -> function(anchor) giving the canonical address, from tools/legacy_guides.py"""
    sys.path.insert(0, os.path.join(root, 'tools'))
    try:
        import legacy_guides as lg
    except Exception:
        return {}
    out = {}
    index = os.path.join(root, 'tools', 'legacy_anchor_index.json')     # written by the build: every old id -> new page
    full = json.load(open(index, encoding='utf-8')) if os.path.isfile(index) else {}
    for old, chapters in lg.WANT.items():
        ids = full.get(old, {})
        def resolve(a, chapters=chapters, ids=ids):
            page = ids.get(a) or chapters.get(a)
            return '/' + page + ('#' + a if a and a not in chapters else '') if page else None
        out[urllib.parse.quote(old)] = resolve
    return out


def check_external(urls):
    """url -> status. 401/403/429 and bot walls are 'unverified', not broken."""
    import concurrent.futures as cf
    def one(u):
        for method in ('HEAD', 'GET'):
            try:
                req = urllib.request.Request(u, method=method, headers={'User-Agent': 'Mozilla/5.0 (link check)'})
                with urllib.request.urlopen(req, timeout=20) as r:
                    return u, r.status
            except urllib.error.HTTPError as e:
                if method == 'HEAD' and e.code in (403, 405, 404, 400, 501):
                    continue
                return u, e.code
            except Exception as e:
                return u, f'error: {type(e).__name__}'
        return u, 'error'
    # Prefilled "report a problem" links (github.com/.../issues/new?title=...) differ only in their query: request
    # one per repository, else GitHub rate-limits the run (429), and give every such link that answer.
    issue = re.compile(r'^(https://github\.com/[^/]+/[^/]+/issues/new)\?')
    reps = {}
    for u in urls:
        m = issue.match(u)
        reps[u] = m.group(1) if m else u
    with cf.ThreadPoolExecutor(16) as ex:
        got = dict(ex.map(one, sorted(set(reps.values()))))
    return {u: got[reps[u]] for u in urls}


def main():
    args = sys.argv[1:]
    root = args[0] if args and not args[0].startswith('--') else '.'
    r = check(root, external='--external' in args)
    cats = Counter(p['problem'] for p in r['problems'])
    broken = [p for p in r['problems'] if p['problem'] in ('404: no such file', 'missing anchor on target page')
              or p['problem'].startswith('fragment link') or (p['problem'] == 'legacy page link' and not p.get('fix'))]
    print(f"pages: {r['pages']}  links: {r['links']}  internal: {r['internal']}  external URLs: {r['external']}  quiz lesson links: {r['quiz_refs']}")
    for k, n in cats.most_common():
        print(f'  {n:5d}  {k}')
    print(f"  broken internal links: {len(broken)}")
    for p in broken[:60]:
        print(f"    {p['source']}  ->  {p['href']}  ({p['problem']})")
    if r['duplicate_ids']:
        print(f"  pages with duplicate ids: {len(r['duplicate_ids'])}")
        for u, d in list(r['duplicate_ids'].items())[:15]:
            print(f'    /{u}: {", ".join(d[:6])}')
    print(f"  sitemap problems: {len(r['sitemap'])}")
    for loc, why in r['sitemap'][:20]:
        print(f'    {loc}: {why}')
    if r['external_status']:
        bad = {u: s for u, s in r['external_status'].items() if not (isinstance(s, int) and 200 <= s < 400)}
        unver = {u: s for u, s in bad.items() if s in (401, 403, 429, 999) or str(s).startswith('error')}
        print(f"  external: {len(r['external_status'])} checked, {len(bad) - len(unver)} broken, {len(unver)} unverified (access restricted or no answer)")
        for u, s in sorted(bad.items()):
            print(f"    {s}  {u}  ({'unverified' if u in unver else 'broken'}; on {r['external_sources'][u][0]})")
    if '--csv' in args:
        import csv
        out = args[args.index('--csv') + 1]
        with open(out, 'w', newline='', encoding='utf-8') as fh:
            w = csv.DictWriter(fh, ['source', 'text', 'href', 'resolved', 'status', 'anchor', 'problem', 'fix', 'tag'], extrasaction='ignore')
            w.writeheader()
            w.writerows(r['problems'])
    if '--json' in args:
        json.dump(r, open(args[args.index('--json') + 1], 'w', encoding='utf-8'), indent=1, default=list)
    sys.exit(1 if broken and '--no-fail' not in args else 0)


if __name__ == '__main__':
    main()
