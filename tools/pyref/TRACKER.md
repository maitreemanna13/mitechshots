# Python reference: implementation tracker

Resume here in any future session. Branch `feature/python-reference`, worktree `C:\Users\Maitree Manna\mitechshots-python`.
Nothing is pushed. The owner must approve a push or a deploy.

| Phase | State |
|---|---|
| 1. Review and gap analysis | Done, `GAP_ANALYSIS.md` |
| 2. Reference content, 23 sections | Done |
| 3. Playground | Done |
| 4. Question bank | Done, 252 questions |
| 5. Cheat sheets, packages, interview | Done |
| 6. Validation and report | Done, `FINAL_REPORT.md` |
| Deploy | Waiting for the owner |

## Where things are

| File | Purpose |
|---|---|
| `content/*.txt` | The 23 sections |
| `questions/*.txt`, `interview.txt`, `cheats.txt`, `packages.txt` | Questions, interview, sheets, package table |
| `outputs.json`, `questions.json`, `interview.json` | Recorded results. Never edit by hand |
| `browser.json` | Which examples run in the browser |
| `worker.py`, `assets/` | Playground worker, page styles and script |
| `walkthroughs.html` | The original article, corrected |
| `../build_pyref.py` | Page builder, called by `build_site.py`. Standard library only |

## Change something

1. Edit the text file.
2. Record the outputs with Python 3.14 and `requirements-record.txt`. Spark examples need PySpark 3.5 and Java.
   `PYREF_PYTHON=... PYREF_SPARK=... python tools/pyref/record.py`, then `qrecord.py` for questions and `crecord.py` for sheets and interview.
3. If runnable code changed: `python tools/pyref/browser_jobs.py jobs.json`, then
   `node tools/pyref/browser_check.mjs jobs.json <wheel folder>` (about 10 minutes).
4. `python tools/build_site.py .`
5. Before a commit, restore the daily files, which the daily job rebuilds:
   `git checkout -- daily-tech-shots index.html assets/techshots.json assets/techshots`
