# Apache Spark & PySpark guide: tracker

Build: `python tools/build_site.py .` (calls `tools/build_sparkref.py`). Re-record outputs: `tools/sparkref/record.py` on local PySpark.

## Sources
| File | Holds |
|---|---|
| `content/NN-*.txt` | reference pages (tabs 1–8, glossary) |
| `practice/1-4-*.txt` | coding questions by level |
| `interview.txt`, `incidents.txt`, `projects.txt`, `cheats.txt` | interview, troubleshooting, projects, cheat sheets |
| `config.txt` + `config.json` | configuration directory (rows + verified defaults/versions) |
| `functions.json` (`gen_functions.py`) | function directory, from PySpark 3.5.10 docstrings |
| `outputs.json` (`record.py`) | real outputs of every run example, solution and project |
| `assets/sparkref.js`, `.css` | page features; shared progress, filters and hints come from `tools/pyref/assets/pyref.js` |

## Brief checklist (counts are computed at build time)
- [x] 12 tabs, own sidebar, search, URLs; responsive tab row
- [x] Topics: what, why, how, syntax, example + output, when, mistakes, production tip, interview insight; advanced in expandable blocks
- [x] Troubleshooting: 64 incidents (brief: 60+), collapsed, error/symptom search, group filter, Spark UI guide with example metrics labelled
- [x] Practice: 121 (30 / 41 / 30 / 20). Editor, starter, hints, self-check (labelled, no fake run), solution, optimized, SQL, reset, completed, bookmark, download
- [x] Interview: 153 (brief: 150+), 4–8 line answers, filters (topic, difficulty, experience, status, text), random, revision mode
- [x] Projects: 10 with all parts and a full-code download
- [x] Cheat sheets: 25 incl. Spark in 30 Minutes; searchable, printable
- [x] Function directory (604, official doc links), configuration directory (66, 3.x vs 4.x notes)
- [x] Layout checker: flags impossible layouts, copies spark-submit, says "starting point"
- [x] Existing cluster-sizing calculator kept unchanged and linked
- [x] Global search incl. functions, errors, configs; progress, bookmarks, continue learning, recently viewed, copy link, expand/collapse, prev/next, themes
- [x] Function directory loaded on demand

## Verification (2026-12-15)
- All run code: PySpark 3.5.10, local[2], ANSI on, UTC. 0 failures. Kafka, Delta, S3 and cluster code labelled "Not run here".
- Facts checked against Spark 4.x docs and release notes (latest 4.3). Spark 4 features not in 3.5 (QUALIFY, ASOF JOIN) are marked and not run.
- Internal links and anchors: 0 broken. External doc links: 50/50 return 200.
- Browser: 49 pages × 2 themes × 3 widths: 0 overflow, 0 console errors, 0 axe (WCAG 2 A/AA) violations. 38 functional checks pass.
- SEO audit: no Spark-page issues.

## Not done / next
- Databricks and Databricks Advanced cards: waiting for the Databricks instruction. The old "Spark & Databricks" card stays as it is until then.
- Code was not run on Spark 4 itself (no Java 17 locally); behaviour that differs in 4.x is called out in the text.
