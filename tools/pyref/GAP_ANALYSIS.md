# Python reference: gap analysis

Written for the owner. It describes the pages before this work, the gaps, and what was done about each.

## Reviewed before writing

| Existing content | Decision |
|---|---|
| `Python for Data Engineers Reference.html` | URL kept. Now the entry page for all Python sections. The article is kept on it as worked examples, with the old anchors |
| `Python Reference.html` | Kept as the core Python guide. Eight code corrections, no removals |
| `practice/python/`, Python interview questions, projects, challenges | Not changed. Linked where they fit |
| PySpark, Airflow, AWS, Kafka and PyFlink guides | Not changed. The Python sections cover the Python side and link to them |

## Gaps found

| Area | Before | Now |
|---|---|---|
| Data structures, collections, standard library, DSA | Scattered examples | Four sections with complexity tables |
| pandas | One walkthrough written for pandas 2 | Section for pandas 3, with Copy-on-Write, SQL windows and time series |
| Polars, PyArrow, DuckDB | Missing | One section with NumPy and a "which engine" decision |
| Databases, APIs, AWS with Boto3 | Short mentions | Three sections, tested where no server is needed |
| Concurrency, performance, testing, production | Mostly missing | Four sections |
| Pipeline patterns | Missing | Idempotency, incremental loads, SCD, deduplication, data quality |
| GenAI for data engineers | Missing in Python | One section |
| Practice | 34 separate practice pages | 252 questions with filters, 92 of them coding exercises |
| Running code in the page | Only in some practice pages | Playground on the sections, questions and interview page |
| Cheat sheets, package comparison | Missing | 28 sheets and a package table |

## Comparison with other learning resources

Only topic lists were compared, on 2026-12-13, after the sections were written. No text or exercise was copied.

| Resource | Compared | Result |
|---|---|---|
| Exercism Python track | 65+ concept names and the exercise list | Added bitwise operators. Not covered on purpose: complex numbers, `memoryview`, `fractions`, binary and hexadecimal notation |
| Python Data Science Handbook | Table of contents | Added pandas time series. Not covered on purpose: IPython, machine learning, most plotting |
| DataTalksClub Data Engineering Zoomcamp | 2027 syllabus headings | Ingestion, warehouse and shipping topics are covered from the Python side. Orchestration and dbt have their own guides on the site |
| HackerRank Python | Subdomain names | All covered except complex numbers. `strptime` added to the dates topic |
| Real Python | **Not verified** | The site answered with a bot check (403) |
| LeetCode | **Not verified** | The site answered with a bot check (403) |
