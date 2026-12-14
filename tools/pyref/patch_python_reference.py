"""Corrections in 'Python Reference.html' (the short beginner page). Safe to run again: python tools/pyref/patch_python_reference.py"""
import os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from docmerge import load, save

FIX = [
 # the missing encoding is platform dependent on Windows before Python 3.15
 ('>with open("data.csv") as f:\n', '>with open("data.csv", encoding="utf-8") as f:\n'),
 # list_objects_v2 returns at most 1,000 keys, and has no "Contents" when nothing matches
 ('for obj in s3.list_objects_v2(Bucket="my-bucket", Prefix="data/")["Contents"]:\n    print(obj["Key"], obj["Size"])',
  '# a single call returns at most 1,000 keys, so use the paginator; empty results have no "Contents"\n'
  'pages = s3.get_paginator("list_objects_v2").paginate(Bucket="my-bucket", Prefix="data/")\n'
  'for page in pages:\n    for obj in page.get("Contents", []):\n        print(obj["Key"], obj["Size"])'),
 # decorator: keep the name of the function; perf_counter is the clock for durations
 ('>import time\nfrom contextlib import contextmanager\n', '>import functools\nimport time\nfrom contextlib import contextmanager\n'),
 ('def timed(fn):\n    def wrapper(*args, **kwargs):\n        start = time.time()\n        result = fn(*args, **kwargs)\n'
  '        print(f"{fn.__name__} took {time.time() - start:.3f}s")',
  'def timed(fn):\n    @functools.wraps(fn)      # keeps the name and docstring of fn\n    def wrapper(*args, **kwargs):\n'
  '        start = time.perf_counter()\n        result = fn(*args, **kwargs)\n'
  '        print(f"{fn.__name__} took {time.perf_counter() - start:.3f}s")'),
 # without try/finally the code after yield does not run when the block fails
 ('    start = time.time()\n    yield\n    print(f"{label}: {time.time() - start:.3f}s")',
  '    start = time.perf_counter()\n    try:\n        yield\n    finally:                  # runs even when the block fails\n'
  '        print(f"{label}: {time.perf_counter() - start:.3f}s")'),
 # a class with annotations only has no constructor
 ('>from typing import Optional\n\ndef greet(', '>from dataclasses import dataclass\nfrom decimal import Decimal\n\ndef greet('),
 ('def find_user(user_id: int) -&gt; Optional[dict]:', 'def find_user(user_id: int) -&gt; dict | None:'),
 ('\nclass Order:\n    id: int\n    amount: float\n    status: str = "pending"</pre>',
  '\n@dataclass                    # creates __init__ from the hints\nclass Order:\n    id: int\n    amount: Decimal           # float is not exact for money\n    status: str = "pending"</pre>'),
 # the page ends with a link to the Python part of the Practice page
 ('supplying reusable setup.</p>',
  'supplying reusable setup.</p>\n\n  <h2 id="practise" style="font-size: 28px; color: #8a3716; margin: 40px 0 16px;">Practise Python</h2>\n'
  '  <p style="font-size: 15px; color: #66594a; line-height: 1.65;">Test what you read: exercises that run in your browser, the question bank and practice sets with explanations.</p>\n'
  '  <p style="margin: 14px 0 40px;"><a href="practice/#python" style="display: inline-block; background: #a9471f; color: #fcf8f1; padding: 12px 24px; border-radius: 999px; font-weight: 700; text-decoration: none;">Practise Python</a></p>'),
 # and then with a link to the full Python guide of the Advanced Data Engineering page
 ('text-decoration: none;">Practise Python</a></p>\n</doc-page>',
  'text-decoration: none;">Practise Python</a></p>\n\n  <h2 id="advanced-python" style="font-size: 28px; color: #8a3716; margin: 40px 0 16px;">Next: Advanced Python</h2>\n'
  '  <p style="font-size: 15px; color: #66594a; line-height: 1.65;">Go further with Python for Data Engineers: 23 sections from the fundamentals to pandas, PySpark, AWS and pipelines, with examples, interview questions and cheat sheets.</p>\n'
  '  <p style="margin: 14px 0 40px;"><a href="Python%20for%20Data%20Engineers%20Reference.html" style="display: inline-block; background: #a9471f; color: #fcf8f1; padding: 12px 24px; border-radius: 999px; font-weight: 700; text-decoration: none;">Open Advanced Python</a></p>\n</doc-page>'),
]

path = os.path.join(ROOT, 'Python Reference.html')
s, m, tpl = load(path)
done = 0
for old, new in FIX:
    if new in tpl:
        continue
    assert tpl.count(old) == 1, (tpl.count(old), old[:80])
    tpl = tpl.replace(old, new)
    done += 1
if done:
    save(path, s, m, tpl)
print(done, 'corrections applied,', len(FIX) - done, 'already there')
