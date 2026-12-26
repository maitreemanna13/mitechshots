# Databricks Data Engineer courses: implementation tracker

Persistent checklist for the Databricks Certified Data Engineer Associate and Professional courses.
Update it as each part lands. Content formats: `tools/awslib.py`. Shared engine: `tools/certkit.py`. Family module: `tools/build_dbxcert.py`.

## Sources (checked 17 December 2026)

- Associate exam guide: published 4 May 2026, updated 6 August 2026. 7 sections, weights 6/21/22/16/10/10/15.
  45 scored questions + up to 10 unscored, 90 minutes, USD 200, no published pass mark.
- Professional exam guide: published and updated 9 October 2026. 9 sections, weights 23/12/12/10/15/8/5/10/5.
  60 scored questions + possible unscored, 120 minutes, USD 200, English only, no published pass mark.
  The guide's 9 sections replace the older 10-section list that was on the website.
- Both guides' sample questions are single-answer multiple choice, so the mocks use single-answer questions only.
- Outline: `tools/dbxcert/syllabus.txt`. Objective wording is paraphrased close to the guide; all teaching text and questions are original.

## Audit of what already existed (do not duplicate, keep ids)

| Existing | Where | Decision |
|---|---|---|
| Course home + study plan + checklist (`d1.1` ids), flashcards, notes, readiness | `certifications/databricks-data-engineer-{associate,professional}/` from `tools/certs.py` | Kept: the URL, checklist ids, plan ids and notes stay; the home gains the course dashboard and tabs (same as AWS) |
| Associate practice set (26 questions) | `cert_practice.DATABRICKS`, `practice/certification/...` | Kept with its ids; counted as legacy practice questions; the quiz page draws on it |
| Professional practice set (20 questions) | `certs.DBX_SET` | Kept with its ids, domains already match the 9 new sections |
| Quiz bank Databricks questions | `tools/quizbank_sql_dbx.py` (`dbx-*` ids) | Kept; course questions are added under new ids (`dea-*`, `dep-*`) |
| Databricks track (22 pages), Databricks Advanced (25 pages), Spark lessons, Delta Lake guide | `databricks/`, `databricks-advanced/`, `spark/`, `Delta Lake Reference.html` | Lessons link to them with `page:` refs instead of repeating them |

## Design

- Engine: `build_awscert.py` was split into `certkit.py` (shared) + `build_awscert.py` (AWS settings, hub, patterns, tools).
  Acceptance test: AWS pages rebuilt byte-identical apart from asset `?v=` hashes.
- Shared hub: `certifications/databricks-data-engineer/` with the feature directory, comparisons, exam decoder, SQL & PySpark reference, cheat sheets and tools.
- 12 tabs: Overview, Study Plan, Learn by Domain, Quick Reference (feature directory), SQL & PySpark, Compare Concepts, Hands-on Labs,
  Scenario Practice, Quizzes, Mock Exams, Cheat Sheets, My Progress.
- Lab cost classes: free (Free Edition), paid (paid workspace), admin (account/metastore admin needed), sim (no workspace).
- Mocks: single-answer only; no pass mark; score = raw percentage, labelled as such.

## Phases

- [x] 1. Audit and tracker (this file)
- [x] 2. Shared engine refactor, AWS output unchanged
- [x] 3. Family module, hub, tabs, wiring into build_site / build_certs
- [x] 4. Associate lessons (7 domains, every objective)
- [x] 5. Professional lessons (9 domains, every objective)
- [x] 6. Feature directory (61 features), SQL & PySpark reference (33 topics; pure-Spark ones tested on Spark 3.5), 49 comparisons, 20-requirement decoder
- [x] 7. Labs: 27 Associate, 33 Professional, each with a downloadable Databricks source-format notebook (`.py`); cost class per lab from the Free Edition limits page (updated 23 December 2026, checked 26 December 2026)
- [x] 8. Practice questions and scenarios (350 / 450 unique incl. mocks; 80 / 120 scenarios), 3 + 3 full mocks
- [x] 9. Cheat sheets (18 sheets incl. 100/100/50/50/50 and last-day), 8 interactive tools (Delta log, SCD1/SCD2, UC permissions, ingestion chooser, watermark, optimisation advisor, job DAG and repair, cost estimator with no built-in prices and no double count for serverless), study plan with an accelerated Professional path (diagnostic + domain quizzes, skips lessons in domains at 80% or more over 4+ answers), My Progress with strongest and weakest domains
- [ ] 10. Verification (links, content checks, smoke, responsive, SQL/API review) and completion report

## Counts (fill in as content lands)

| | Associate | Professional |
|---|---|---|
| Lessons (topics) | 7 (45) | 9 (60) |
| Labs | 27 | 33 |
| Scenario questions | 84 | 133 |
| Practice questions (new + legacy) | 190 + 26 | 250 + 20 |
| Full mocks (questions) | 3 (135) | 3 (180) |
| Unique questions | 351 | 450 |


Testing: lab code was reviewed against current documentation but NOT run on a Databricks workspace. Two pure-Spark pieces (the quarantine rule logic and the clean_tx transform) were run on local Spark 3.5.
