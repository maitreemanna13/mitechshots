"""Accurate last-modified dates for the sitemap.

Every build rewrites every page (asset version strings, navigation, analytics), so git commit dates say nothing about
when a page's *content* changed. Here a page's date is the day its main content last changed:

  - the main content is the crawler copy of a guide (<article id="mt-static">) or the page's <main> element, with
    scripts, asset versions and whitespace removed;
  - its hash is kept in tools/content_dates.json; when the hash changes, the date becomes the build date (India time);
  - a page seen for the first time is dated from git history: the newest commit whose normalised content differs
    from the current one tells us when the content last changed (or the file's first commit, if it never did).
"""
import datetime
import hashlib
import json
import os
import re
import subprocess

DB_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'content_dates.json')
MAX_HISTORY = 40


def normalise(s):
    m = re.search(r'<article id="mt-static".*?</article>', s, re.S) or re.search(r'<main\b.*?</main>', s, re.S)
    body = m.group(0) if m else s
    body = re.sub(r'<(script|style|template)\b[^>]*>.*?</\1>', ' ', body, flags=re.S)
    body = re.sub(r'\?v=[0-9a-f]+', '', body)
    body = re.sub(r'\s+', ' ', body)
    return hashlib.sha1(body.encode('utf-8')).hexdigest()[:16]


def today_ist():
    return (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=5, minutes=30)).date().isoformat()


class Dates:
    def __init__(self, root):
        self.root = root
        try:
            self.db = json.load(open(DB_FILE, encoding='utf-8'))
        except Exception:
            self.db = {}
        self.seen = set()

    def _git(self, *args):
        try:
            return subprocess.run(['git', *args], cwd=self.root, capture_output=True, timeout=60).stdout
        except Exception:
            return b''

    def _from_history(self, rel, h):
        log = self._git('log', f'-{MAX_HISTORY}', '--format=%H %cs', '--', rel).decode().split('\n')
        commits = [l.split() for l in log if l.strip()]
        newer = None
        for sha, day in commits:                     # newest first
            old = self._git('show', f'{sha}:{rel}').decode('utf-8', 'replace')
            if normalise(old) != h:
                return newer or today_ist()          # content changed after this commit
            newer = day
        return newer or today_ist()                  # unchanged since its first commit (or not committed yet)

    def get(self, url, rel):
        """Last content change of the page at url, written by the build to file rel (relative to the site root)."""
        self.seen.add(url)
        with open(os.path.join(self.root, rel), encoding='utf-8', errors='replace') as fh:
            h = normalise(fh.read())
        e = self.db.get(url)
        if e and e['h'] == h:
            return e['d']
        d = today_ist() if e else self._from_history(rel.replace(os.sep, '/'), h)
        self.db[url] = {'h': h, 'd': d}
        return d

    def save(self):
        keep = {u: v for u, v in sorted(self.db.items()) if u in self.seen}
        with open(DB_FILE, 'w', encoding='utf-8', newline='\n') as fh:
            json.dump(keep, fh, indent=0, sort_keys=True)
            fh.write('\n')
