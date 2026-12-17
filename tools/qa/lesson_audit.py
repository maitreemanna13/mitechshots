"""Which parts of a lesson each family of lesson pages has: python tools/qa/lesson_audit.py [root] [--md out.md]

A family is a group of pages built by the same code (Python sections, Spark lessons, Databricks lessons, legacy chapters,
study guides, AWS service guides). For each family it reports the share of pages that show each element of the
standard lesson (the Python reference is the design reference).
"""
import os, re, sys
from collections import defaultdict

FAMILIES = [
    ('Python reference sections', r'^python/(?!practice/|interview/|cheat-sheets/|packages/)[^/]+/index\.html$'),
    ('Spark lessons', r'^spark/(?!in-depth/|practice/|interview/|cheat-sheets/|troubleshooting/|projects/|functions/|configs?/|glossary/)[^/]+/[^/]+/index\.html$'),
    ('Spark in-depth chapters (legacy)', r'^spark/in-depth/[^/]+/index\.html$'),
    ('Databricks lessons', r'^databricks/(?!in-depth/|practice/|interview/|cheat-sheets/)[^/]+/(?:[^/]+/)?index\.html$'),
    ('Databricks Advanced lessons', r'^databricks-advanced/(?!in-depth/|interview/|cheat-sheets/|troubleshooting/|case-studies/)[^/]+/(?:[^/]+/)?index\.html$'),
    ('Databricks in-depth chapters (legacy)', r'^databricks(?:-advanced)?/in-depth/[^/]+/index\.html$'),
    ('Study guides (one page)', r'^[^/]+ Reference\.html$'),
    ('AWS service guides', r'^certifications/aws-architect/services/[^/]+/index\.html$'),
    ('AWS exam lessons', r'^certifications/aws-solutions-architect-[a-z]+/learn/[^/]+/(?:[^/]+/)?index\.html$'),
]
CHECKS = [
    ('Breadcrumb', r'<nav class="crumbs'),
    ('Difficulty level', r'class="lvl lvl-\d|data-level=|\b(Beginner|Intermediate|Advanced|Expert)</span>'),
    ('Reading time', r'\b\d+\s*min(ute)?s? read\b|reading time'),
    ('Prerequisites', r'[Pp]rerequisite|Before you start|You should know'),
    ('Mark as completed', r'data-act="done"|data-t=|py-prog|Mark (as )?(complete|done)|I can answer this|mt-done'),
    ('Bookmark', r'data-act="bm"|Bookmark'),
    ('Previous / next', r'class="py-pn"|rel="(prev|next)"|Previous (lesson|guide|chapter)|Next (lesson|guide|chapter)'),
    ('Practice this topic', r'href="[^"]*(practice|quizzes|exercises)[^"]*"'),
    ('Related interview questions', r'href="[^"]*interview[^"]*"'),
    ('Related references', r'Related|See also|Read more'),
    ('Official documentation', r'href="https://(docs\.|spark\.apache\.org/docs|docs\.aws|learn\.microsoft|kafka\.apache\.org/doc|airflow\.apache\.org/docs|docs\.python)'),
    ('Last updated / reviewed', r'[Uu]pdated|[Rr]eviewed|[Ll]ast checked|dateModified'),
]


def main():
    args = sys.argv[1:]
    root = args[0] if args and not args[0].startswith('--') else '.'
    pages = defaultdict(list)
    for dp, dn, fn in os.walk(root):
        dn[:] = [d for d in dn if d not in ('tools', 'node_modules', 'assets') and not d.startswith('.')]
        for f in fn:
            if not f.endswith('.html'):
                continue
            rel = os.path.relpath(os.path.join(dp, f), root).replace(os.sep, '/')
            for fam, pat in FAMILIES:
                if re.match(pat, rel):
                    pages[fam].append(rel)
                    break
    out = ['| Family | Pages | ' + ' | '.join(c for c, _ in CHECKS) + ' |', '|---|---|' + '---|' * len(CHECKS)]
    for fam, _ in FAMILIES:
        files = pages.get(fam, [])
        if not files:
            continue
        have = defaultdict(int)
        for rel in files:
            s = open(os.path.join(root, rel), encoding='utf-8', errors='replace').read()
            main_ = s[s.find('<main'):s.find('</main>')] if '<main' in s else s
            head = s[:s.find('</head>')]
            for c, pat in CHECKS:
                if re.search(pat, main_ if c != 'Last updated / reviewed' else main_ + head):
                    have[c] += 1
        cells = []
        for c, _ in CHECKS:
            p = round(100 * have[c] / len(files))
            cells.append('yes' if p == 100 else 'no' if p == 0 else f'{p}%')
        out.append(f'| {fam} | {len(files)} | ' + ' | '.join(cells) + ' |')
    text = '\n'.join(out)
    print(text)
    if '--md' in args:
        open(args[args.index('--md') + 1], 'w', encoding='utf-8').write(text + '\n')


if __name__ == '__main__':
    main()
