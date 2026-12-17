"""Content checks that need no browser: run after the build.

    python tools/qa/content_checks.py [site root] [--no-fail]

Quiz bank (assets/quizbank/*.json):
  - every question has an id, unique across all banks, a question, options and an explanation
  - answer indexes are in range; a single-answer question has exactly one answer, a multi-answer one at least two
  - no two options are the same (case and spacing ignored)
  - level is Beginner, Intermediate or Advanced
Pages (every .html listed in sitemap.xml):
  - one <title>, a meta description and exactly one <h1>
  - no empty section: a heading immediately followed by another heading of the same or higher level, or by the end
    of <main>
Exits 1 when it finds a problem, unless --no-fail.
"""
import glob
import html
import json
import os
import re
import sys

LEVELS = {'Beginner', 'Intermediate', 'Advanced'}
problems = []


def bad(where, what):
    problems.append(f'{where}: {what}')


def norm(s):
    return re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', str(s)))).strip().lower()


def check_quizbank(root):
    seen = {}
    total = 0
    for f in sorted(glob.glob(os.path.join(root, 'assets', 'quizbank', '*.json'))):
        name = os.path.basename(f)
        with open(f, encoding='utf-8') as fh:
            bank = json.load(fh)
        for q in bank:
            total += 1
            qid = q.get('id') or '(no id)'
            where = f'{name} {qid}'
            if qid in seen:
                bad(where, f'id also used in {seen[qid]}')
            seen[qid] = name
            for k in ('q', 'x'):
                if not norm(q.get(k, '')):
                    bad(where, f'empty field "{k}"')
            opts, ans = q.get('o') or [], q.get('a') or []
            if len(opts) < 2:
                bad(where, f'only {len(opts)} option(s)')
            if not ans:
                bad(where, 'no correct answer')
            for a in ans:
                if not isinstance(a, int) or not 0 <= a < len(opts):
                    bad(where, f'answer index {a!r} out of range (0..{len(opts) - 1})')
            if len(set(ans)) != len(ans):
                bad(where, 'the same answer index is listed twice')
            if q.get('type') == 'multi':
                if len(ans) < 2:
                    bad(where, 'multi-answer question with fewer than two answers')
            elif len(ans) != 1:
                bad(where, f'single-answer question ({q.get("type")}) with {len(ans)} answers')
            texts = [norm(o) for o in opts]
            for i, t in enumerate(texts):
                if not t:
                    bad(where, f'option {i} is empty')
                elif t in texts[:i]:
                    bad(where, f'option {i} repeats option {texts.index(t)}')
            if q.get('level') not in LEVELS:
                bad(where, f'level {q.get("level")!r}')
    return total


# Group headings followed straight away by numbered items at the same level (Q1., 1.): the content is there, only
# the heading levels are flat. Listed by id so that any new empty section still fails the build.
GROUP_HEADINGS = {'fact-joins--the-right-patterns', 'central-governance--follow-up-interview-questions'}

HEAD = re.compile(r'<h([1-6])\b[^>]*>(.*?)</h\1>', re.S | re.I)


def visible(fragment):
    """Text and media left once scripts, styles, comments and tags are removed."""
    s = re.sub(r'<(script|style|template)\b.*?</\1>|<!--.*?-->', '', fragment, flags=re.S | re.I)
    if re.search(r'<(img|svg|video|iframe|canvas|table|pre|input|select|button|textarea)\b', s, re.I):
        return 'media'
    return norm(s)


def check_pages(root):
    with open(os.path.join(root, 'sitemap.xml'), encoding='utf-8') as fh:
        locs = re.findall(r'<loc>https?://[^/]+/(.*?)</loc>', fh.read())
    pages = 0
    for loc in locs:
        rel = loc.replace('%20', ' ')
        path = os.path.join(root, rel, 'index.html') if rel == '' or rel.endswith('/') else os.path.join(root, rel)
        if not os.path.isfile(path):
            continue                      # check_links.py reports sitemap entries without a file
        pages += 1
        with open(path, encoding='utf-8') as fh:
            doc = fh.read()
        where = loc or '/'
        if len(re.findall(r'<title>', doc)) != 1 or not norm((re.search(r'<title>(.*?)</title>', doc, re.S) or [None, ''])[1]):
            bad(where, 'missing or repeated <title>')
        if not re.search(r'<meta name="description" content="[^"]{20,}"', doc):
            bad(where, 'missing or very short meta description')
        h1 = len(re.findall(r'<h1\b', doc, re.I))
        if h1 != 1:
            bad(where, f'{h1} <h1> elements')
        m = re.search(r'<main\b.*?</main>', doc, re.S | re.I)
        if not m:
            continue
        main = m.group(0)
        heads = list(HEAD.finditer(main))
        for i, h in enumerate(heads):
            level = int(h.group(1))
            if level == 1:
                continue
            nxt = heads[i + 1] if i + 1 < len(heads) else None
            if nxt and int(nxt.group(1)) > level:
                continue                  # a subsection follows: the section has content
            end = nxt.start() if nxt else len(main)
            hid = re.search(r'\bid="([^"]+)"', h.group(0))
            if hid and hid.group(1) in GROUP_HEADINGS:
                continue
            if not visible(main[h.end():end]):
                bad(where, f'empty section under <h{level}> "{norm(h.group(2))[:60]}"')
    return pages


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    root = args[0] if args else '.'
    n_q = check_quizbank(root)
    n_p = check_pages(root)
    print(f'quiz questions checked: {n_q}  pages checked: {n_p}  problems: {len(problems)}')
    for p in problems[:200]:
        print('  ' + p)
    if len(problems) > 200:
        print(f'  ... and {len(problems) - 200} more')
    if problems and '--no-fail' not in sys.argv:
        sys.exit(1)


if __name__ == '__main__':
    main()
