# MiTechShots: Search Console indexing audit (7 December 2026)

How it was checked:
- **Build:** `tools/seo_audit.py` covers all 250 built pages.
- **Live site:** crawled every sitemap URL on mitechshots.com plus known variants, with a Googlebot user agent.
- **Code:** read `tools/build_site.py` (robots.txt and sitemap generation) and `.github/workflows/daily-build.yml`.
- **Cost:** no paid tools were used.

**Limits:** this shows whether a page *can* be indexed (technical indexability). Whether Google *has* indexed it is only in Search Console, which this audit could not access.

## What the three Search Console reasons mean here

| Search Console reason | URLs on this site | Verdict |
|---|---|---|
| Alternate page with proper canonical tag | `/index.html`; extensionless forms of `.html` pages (GitHub Pages serves `/cloud` and `/cloud.html` alike) | Expected. Each declares the real URL as canonical. |
| Excluded by 'noindex' tag | Scheduled Tech Shot days (noindex until their publication day), `404.html`, `my-learning.html`, `promote/`, `admin/` | Intentional, **except** a Tech Shot whose day has come but whose page hasn't been rebuilt (see issue 1). |
| Page with redirect | `http://`, `www.`, directories without a trailing slash, `Reference Docs Index.html` (meta refresh to `/`) | Expected. Each is a single permanent hop to a 200 page. |

## Totals

| | Count |
|---|---|
| HTML pages built | 250 |
| Public pages in the sitemap | 183 |
| Technically indexable (live: 200, self-canonical, no noindex) | 183 (every sitemap URL) |
| Redirected URLs | Host and protocol variants and directory slashes (1 hop each, 301), plus `Reference Docs Index.html` |
| Intentionally excluded | 67 at build time: 62 scheduled Tech Shots, `404.html`, `admin/`, `my-learning.html`, `promote/` and the redirect page |
| Unintentionally excluded | 1 at audit time: `/daily-tech-shots/2026-12-07/` (published today, noindex until the late daily run at 08:50 UTC; now indexable) |
| Incorrect canonical tags | 0 |
| Incorrect noindex directives | 0 in content. 1 noindex page (`admin/`) was blocked by robots.txt, so Google couldn't see its noindex. |
| Sitemap inconsistencies | 0 (only indexable, canonical, 200 URLs, with real `lastmod` dates from git) |
| Redirect chains / loops | 0 |
| Broken internal links / orphan pages | 0 / 0 |

## Issues and fixes (branch `fix/indexing-audit`, not deployed)
1. **The daily rebuild ran hours late.**
   - **Effect:** the 06:05 India-time schedule (00:35 UTC) first fired at 08:50 UTC, over 8 hours late. GitHub delays scheduled runs when it is busy. Until a run happens, the day's Tech Shot is live but noindex, unlisted and out of the sitemap. This is the main source of unintended "Excluded by noindex".
   - **Already published:** the late run at 08:50 UTC published the 7 December page; it is now indexable and in the sitemap.
   - **Fixed:** a second, fallback schedule at 09:05 India time. A run that finds nothing new commits nothing.
   - **Fixed:** each run now checks out the latest `main`. A run queued behind another used to build the old commit, and its push was rejected; this happened to a manual run started during the late scheduled run.
   - **Then:** watch the run times over the next few days. If both schedules keep arriving many hours late, consider an earlier first schedule, such as 05:35 India time with the page made indexable from 06:00. That would change how publication dates are decided, so it is a separate decision.
2. **`/admin/` was both noindex and disallowed in robots.txt.** A disallowed page can't show Google its noindex and can still be indexed from links. The disallow is removed, in both `robots.txt` and the generator in `tools/build_site.py`. The page is a sign-in screen with no data in its HTML; its data comes from the authenticated API.

## Checked and correct
- **robots.txt:**
  - CSS, JS, images and every content area are crawlable;
  - the sitemap is declared;
  - only `/tools/` (build scripts) and `/CHANGELOG.md` are disallowed, and neither is a page.
- **Host:** `https://mitechshots.com/` (no `www`), enforced by a single 301 from `http://` and `www`.
- **Canonicals:** every page names itself. Guides, questions, roadmaps, practice, certification and Tech Shot pages never point at the homepage or a parent page.
- **Rendering:** content is in the static HTML. Guides carry a full plain-HTML copy, so Google doesn't need JavaScript. Each page has one H1, a title and a description.
- **Long titles:** six SQL interview-question titles are over 60 characters, because the title is the question. This is known and left as is.

## Per-URL results

Every sitemap URL, plus the variants and private pages checked:

| URL | Category | HTTP | Canonical | Robots | In sitemap | Expected | Issue | Fix | Status |
|---|---|---|---|---|---|---|---|---|---|
| / | Homepage | 200 | / | (none: indexable) | Yes | Indexable | None | - | OK |
| /data-engineering.html | Track page | 200 | /data-engineering.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /advanced-data-engineering.html | Track page | 200 | /advanced-data-engineering.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /cloud.html | Track page | 200 | /cloud.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /data-science.html | Track page | 200 | /data-science.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /gen-ai.html | Track page | 200 | /gen-ai.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /devops.html | Track page | 200 | /devops.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /interview-prep.html | Track page | 200 | /interview-prep.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /Hadoop HDFS Reference.html | Study guide | 200 | /Hadoop HDFS Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /Spark Databricks Reference.html | Study guide | 200 | /Spark Databricks Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /Databricks Advanced Reference.html | Study guide | 200 | /Databricks Advanced Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /Streaming Kafka Kinesis Reference.html | Study guide | 200 | /Streaming Kafka Kinesis Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /Data Architecture Patterns Reference.html | Study guide | 200 | /Data Architecture Patterns Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /Data Architect Reference.html | Study guide | 200 | /Data Architect Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /PyFlink Reference.html | Study guide | 200 | /PyFlink Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /Apache Airflow Reference.html | Study guide | 200 | /Apache Airflow Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /Data Warehouse Reference.html | Study guide | 200 | /Data Warehouse Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /Data Modelling Reference.html | Study guide | 200 | /Data Modelling Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /dbt Reference.html | Study guide | 200 | /dbt Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /Data Lake Reference.html | Study guide | 200 | /Data Lake Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /Incremental Load Reference.html | Study guide | 200 | /Incremental Load Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /Delta Lake Reference.html | Study guide | 200 | /Delta Lake Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /Apache Iceberg Reference.html | Study guide | 200 | /Apache Iceberg Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /Apache Hudi Reference.html | Study guide | 200 | /Apache Hudi Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /MongoDB Reference.html | Study guide | 200 | /MongoDB Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /AWS Revision Sheet Reference.html | Study guide | 200 | /AWS Revision Sheet Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /AWS Reference.html | Study guide | 200 | /AWS Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /Azure Reference.html | Study guide | 200 | /Azure Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /AWS S3 Reference.html | Study guide | 200 | /AWS S3 Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /AWS File Transfer Reference.html | Study guide | 200 | /AWS File Transfer Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /AWS DMS Reference.html | Study guide | 200 | /AWS DMS Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /AWS Glue Reference.html | Study guide | 200 | /AWS Glue Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /AWS EMR Reference.html | Study guide | 200 | /AWS EMR Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /AWS Lambda Reference.html | Study guide | 200 | /AWS Lambda Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /AWS Athena Reference.html | Study guide | 200 | /AWS Athena Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /AWS Redshift Reference.html | Study guide | 200 | /AWS Redshift Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /AWS RDS Aurora Reference.html | Study guide | 200 | /AWS RDS Aurora Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /AWS DynamoDB Reference.html | Study guide | 200 | /AWS DynamoDB Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /AWS Databases Reference.html | Study guide | 200 | /AWS Databases Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /AWS Kinesis Reference.html | Study guide | 200 | /AWS Kinesis Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /AWS MSK Reference.html | Study guide | 200 | /AWS MSK Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /AWS SQS Reference.html | Study guide | 200 | /AWS SQS Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /AWS SNS EventBridge Reference.html | Study guide | 200 | /AWS SNS EventBridge Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /AWS Step Functions Reference.html | Study guide | 200 | /AWS Step Functions Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /AWS CloudFormation Reference.html | Study guide | 200 | /AWS CloudFormation Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /AWS Migration Use Case 1 Reference.html | Study guide | 200 | /AWS Migration Use Case 1 Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /Python Reference.html | Study guide | 200 | /Python Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /Machine Learning Reference.html | Study guide | 200 | /Machine Learning Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /Generative AI Reference.html | Study guide | 200 | /Generative AI Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /Kubernetes Reference.html | Study guide | 200 | /Kubernetes Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /Jenkins Reference.html | Study guide | 200 | /Jenkins Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /Git Reference.html | Study guide | 200 | /Git Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /DevOps Reference.html | Study guide | 200 | /DevOps Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /SQL Interview Questions Reference.html | Study guide | 200 | /SQL Interview Questions Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /DE Interview Questions Reference.html | Study guide | 200 | /DE Interview Questions Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /Advanced SQL Reference.html | Study guide | 200 | /Advanced SQL Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /Python for Data Engineers Reference.html | Study guide | 200 | /Python for Data Engineers Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /Database Systems Reference.html | Study guide | 200 | /Database Systems Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /Data Warehousing Deep Dive Reference.html | Study guide | 200 | /Data Warehousing Deep Dive Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /Data Modelling Case Studies Reference.html | Study guide | 200 | /Data Modelling Case Studies Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /Data Engineering Tools Reference.html | Study guide | 200 | /Data Engineering Tools Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /Data Engineering System Design Reference.html | Study guide | 200 | /Data Engineering System Design Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /Cloud Data Services Reference.html | Study guide | 200 | /Cloud Data Services Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /DevOps for Data Engineering Reference.html | Study guide | 200 | /DevOps for Data Engineering Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /DSA for Data Engineers Reference.html | Study guide | 200 | /DSA for Data Engineers Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /GenAI for Data Engineers Reference.html | Study guide | 200 | /GenAI for Data Engineers Reference.html | (none: indexable) | Yes | Indexable | None | - | OK |
| /roadmaps/ | Roadmap | 200 | /roadmaps/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /roadmaps/junior-data-engineer/ | Roadmap | 200 | /roadmaps/junior-data-engineer/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /roadmaps/data-engineer/ | Roadmap | 200 | /roadmaps/data-engineer/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /roadmaps/senior-data-engineer/ | Roadmap | 200 | /roadmaps/senior-data-engineer/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /roadmaps/lead-data-engineer/ | Roadmap | 200 | /roadmaps/lead-data-engineer/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /roadmaps/data-architect/ | Roadmap | 200 | /roadmaps/data-architect/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /roadmaps/data-engineering-manager/ | Roadmap | 200 | /roadmaps/data-engineering-manager/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /roadmaps/aws-solutions-architect/ | Roadmap | 200 | /roadmaps/aws-solutions-architect/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /roadmaps/cloud-architect/ | Roadmap | 200 | /roadmaps/cloud-architect/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /roadmaps/databricks-data-engineer/ | Roadmap | 200 | /roadmaps/databricks-data-engineer/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /roadmaps/databricks-architect/ | Roadmap | 200 | /roadmaps/databricks-architect/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /roadmaps/cloud-data-engineer/ | Roadmap | 200 | /roadmaps/cloud-data-engineer/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /roadmaps/generative-ai-engineer/ | Roadmap | 200 | /roadmaps/generative-ai-engineer/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /questions/sql/ | Interview question | 200 | /questions/sql/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /questions/sql/row-number-vs-rank-vs-dense-rank/ | Interview question | 200 | /questions/sql/row-number-vs-rank-vs-dense-rank/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /questions/sql/running-total-and-moving-average/ | Interview question | 200 | /questions/sql/running-total-and-moving-average/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /questions/sql/last-value-window-frame-trap/ | Interview question | 200 | /questions/sql/last-value-window-frame-trap/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /questions/sql/filter-on-window-function/ | Interview question | 200 | /questions/sql/filter-on-window-function/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /questions/sql/top-n-per-group-with-ties/ | Interview question | 200 | /questions/sql/top-n-per-group-with-ties/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /questions/sql/month-over-month-growth/ | Interview question | 200 | /questions/sql/month-over-month-growth/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /questions/sql/gaps-and-islands-consecutive-days/ | Interview question | 200 | /questions/sql/gaps-and-islands-consecutive-days/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /questions/sql/remove-duplicates-keep-latest/ | Interview question | 200 | /questions/sql/remove-duplicates-keep-latest/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /questions/sql/nth-highest-distinct-salary/ | Interview question | 200 | /questions/sql/nth-highest-distinct-salary/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /questions/sql/join-fan-out-double-counting/ | Interview question | 200 | /questions/sql/join-fan-out-double-counting/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /questions/sql/not-in-with-null/ | Interview question | 200 | /questions/sql/not-in-with-null/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /questions/sql/sargable-predicates-and-indexes/ | Interview question | 200 | /questions/sql/sargable-predicates-and-indexes/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /practice/ | Practice | 200 | /practice/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /practice/sql-fundamentals-quiz/ | Practice | 200 | /practice/sql-fundamentals-quiz/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /practice/python/python-fundamentals/ | Practice | 200 | /practice/python/python-fundamentals/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /practice/python/python-oop-advanced/ | Practice | 200 | /practice/python/python-oop-advanced/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /practice/python/python-for-data-engineers/ | Practice | 200 | /practice/python/python-for-data-engineers/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /practice/python/numpy-pandas/ | Practice | 200 | /practice/python/numpy-pandas/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /practice/certification/databricks-data-engineer-associate/ | Practice | 200 | /practice/certification/databricks-data-engineer-associate/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /practice/certification/aws-data-engineer-associate/ | Practice | 200 | /practice/certification/aws-data-engineer-associate/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /practice/certification/aws-solutions-architect-associate/ | Practice | 200 | /practice/certification/aws-solutions-architect-associate/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /practice/certification/aws-solutions-architect-professional/ | Practice | 200 | /practice/certification/aws-solutions-architect-professional/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /practice/certification/databricks-data-engineer-professional/ | Practice | 200 | /practice/certification/databricks-data-engineer-professional/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /practice/spark-cluster-sizing/ | Practice | 200 | /practice/spark-cluster-sizing/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /practice/sql-exercises/ | Practice | 200 | /practice/sql-exercises/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /practice/sql-exercises/find-duplicate-emails/ | Practice | 200 | /practice/sql-exercises/find-duplicate-emails/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /practice/sql-exercises/second-highest-salary/ | Practice | 200 | /practice/sql-exercises/second-highest-salary/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /practice/sql-exercises/customers-without-orders/ | Practice | 200 | /practice/sql-exercises/customers-without-orders/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /practice/sql-exercises/paid-orders-per-customer/ | Practice | 200 | /practice/sql-exercises/paid-orders-per-customer/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /practice/sql-exercises/top-earner-per-department/ | Practice | 200 | /practice/sql-exercises/top-earner-per-department/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /practice/sql-exercises/running-total-by-day/ | Practice | 200 | /practice/sql-exercises/running-total-by-day/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /practice/sql-exercises/month-over-month-growth/ | Practice | 200 | /practice/sql-exercises/month-over-month-growth/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /practice/sql-exercises/keep-latest-row-per-key/ | Practice | 200 | /practice/sql-exercises/keep-latest-row-per-key/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /practice/sql-exercises/login-streaks/ | Practice | 200 | /practice/sql-exercises/login-streaks/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /practice/sql-exercises/join-fan-out/ | Practice | 200 | /practice/sql-exercises/join-fan-out/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /practice/python/exercises/ | Practice | 200 | /practice/python/exercises/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /practice/python/exercises/word-count/ | Practice | 200 | /practice/python/exercises/word-count/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /practice/python/exercises/balanced-brackets/ | Practice | 200 | /practice/python/exercises/balanced-brackets/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /practice/python/exercises/flatten-nested-list/ | Practice | 200 | /practice/python/exercises/flatten-nested-list/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /practice/python/exercises/merge-intervals/ | Practice | 200 | /practice/python/exercises/merge-intervals/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /practice/python/exercises/chunk-into-batches/ | Practice | 200 | /practice/python/exercises/chunk-into-batches/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /practice/python/exercises/dedupe-latest-record/ | Practice | 200 | /practice/python/exercises/dedupe-latest-record/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /practice/python/exercises/flatten-json/ | Practice | 200 | /practice/python/exercises/flatten-json/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /practice/python/exercises/csv-totals/ | Practice | 200 | /practice/python/exercises/csv-totals/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /practice/python/exercises/daily-totals-utc/ | Practice | 200 | /practice/python/exercises/daily-totals-utc/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /practice/python/exercises/sessionize-events/ | Practice | 200 | /practice/python/exercises/sessionize-events/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /challenges/ | Practice | 200 | /challenges/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /challenges/latest-row-per-customer/ | Practice | 200 | /challenges/latest-row-per-customer/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /challenges/not-in-returns-nothing/ | Practice | 200 | /challenges/not-in-returns-nothing/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /challenges/revenue-doubled-after-join/ | Practice | 200 | /challenges/revenue-doubled-after-join/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /challenges/slow-date-filter/ | Practice | 200 | /challenges/slow-date-filter/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /challenges/three-day-login-streak/ | Practice | 200 | /challenges/three-day-login-streak/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /challenges/mutable-default-argument/ | Practice | 200 | /challenges/mutable-default-argument/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /challenges/file-too-big-for-memory/ | Practice | 200 | /challenges/file-too-big-for-memory/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /challenges/daily-totals-wrong-near-midnight/ | Practice | 200 | /challenges/daily-totals-wrong-near-midnight/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /challenges/retries-create-duplicates/ | Practice | 200 | /challenges/retries-create-duplicates/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /challenges/one-task-takes-forty-minutes/ | Practice | 200 | /challenges/one-task-takes-forty-minutes/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /challenges/too-many-small-files/ | Practice | 200 | /challenges/too-many-small-files/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /challenges/join-big-fact-with-small-dimension/ | Practice | 200 | /challenges/join-big-fact-with-small-dimension/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /challenges/python-udf-is-slow/ | Practice | 200 | /challenges/python-udf-is-slow/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /challenges/driver-out-of-memory/ | Practice | 200 | /challenges/driver-out-of-memory/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /challenges/merge-multiple-source-rows/ | Practice | 200 | /challenges/merge-multiple-source-rows/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /challenges/auto-loader-new-column/ | Practice | 200 | /challenges/auto-loader-new-column/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /challenges/time-travel-after-vacuum/ | Practice | 200 | /challenges/time-travel-after-vacuum/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /challenges/unity-catalog-permission-denied/ | Practice | 200 | /challenges/unity-catalog-permission-denied/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /challenges/lambda-processes-file-twice/ | Practice | 200 | /challenges/lambda-processes-file-twice/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /challenges/athena-scans-everything/ | Practice | 200 | /challenges/athena-scans-everything/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /challenges/glue-job-reprocesses-everything/ | Practice | 200 | /challenges/glue-job-reprocesses-everything/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /challenges/lambda-hits-15-minutes/ | Practice | 200 | /challenges/lambda-hits-15-minutes/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /challenges/kinesis-throughput-exceeded/ | Practice | 200 | /challenges/kinesis-throughput-exceeded/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /challenges/events-out-of-order/ | Practice | 200 | /challenges/events-out-of-order/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /challenges/consumer-lag-keeps-growing/ | Practice | 200 | /challenges/consumer-lag-keeps-growing/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /challenges/duplicates-after-restart/ | Practice | 200 | /challenges/duplicates-after-restart/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /challenges/which-layer-does-what/ | Practice | 200 | /challenges/which-layer-does-what/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /challenges/lost-events-dual-write/ | Practice | 200 | /challenges/lost-events-dual-write/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /challenges/address-at-time-of-order/ | Practice | 200 | /challenges/address-at-time-of-order/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /challenges/rag-answers-outdated-policy/ | Practice | 200 | /challenges/rag-answers-outdated-policy/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /challenges/llm-returns-invalid-json/ | Practice | 200 | /challenges/llm-returns-invalid-json/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /challenges/summariser-follows-ticket-instructions/ | Practice | 200 | /challenges/summariser-follows-ticket-instructions/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /challenges/design-clickstream-pipeline/ | Practice | 200 | /challenges/design-clickstream-pipeline/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /challenges/backfill-two-years/ | Practice | 200 | /challenges/backfill-two-years/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /challenges/wrong-totals-after-schema-change/ | Practice | 200 | /challenges/wrong-totals-after-schema-change/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /quizzes/ | Practice | 200 | /quizzes/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /quizzes/sql/ | Practice | 200 | /quizzes/sql/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /quizzes/python/ | Practice | 200 | /quizzes/python/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /quizzes/pyspark/ | Practice | 200 | /quizzes/pyspark/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /quizzes/databricks/ | Practice | 200 | /quizzes/databricks/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /quizzes/aws/ | Practice | 200 | /quizzes/aws/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /quizzes/kafka/ | Practice | 200 | /quizzes/kafka/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /quizzes/airflow/ | Practice | 200 | /quizzes/airflow/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /quizzes/data-architecture/ | Practice | 200 | /quizzes/data-architecture/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /quizzes/generative-ai/ | Practice | 200 | /quizzes/generative-ai/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /quizzes/mixed/ | Practice | 200 | /quizzes/mixed/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /certifications/ | Certification prep | 200 | /certifications/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /certifications/aws-solutions-architect-associate/ | Certification prep | 200 | /certifications/aws-solutions-architect-associate/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /certifications/aws-solutions-architect-professional/ | Certification prep | 200 | /certifications/aws-solutions-architect-professional/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /certifications/databricks-data-engineer-associate/ | Certification prep | 200 | /certifications/databricks-data-engineer-associate/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /certifications/databricks-data-engineer-professional/ | Certification prep | 200 | /certifications/databricks-data-engineer-professional/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /daily-tech-shots/ | Daily Tech Shot | 200 | /daily-tech-shots/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /daily-tech-shots/2026-12-05/ | Daily Tech Shot | 200 | /daily-tech-shots/2026-12-05/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /daily-tech-shots/2026-12-06/ | Daily Tech Shot | 200 | /daily-tech-shots/2026-12-06/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /daily-tech-shots/idempotent-pipelines/ | Daily Tech Shot | 200 | /daily-tech-shots/idempotent-pipelines/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /privacy/ | Other | 200 | /privacy/ | (none: indexable) | Yes | Indexable | None | - | OK |
| /index.html | Track page | 200 | / | (none: indexable) | No | Alternate (intentional) | Duplicate of / | Canonical → / is correct | No change |
| /Reference Docs Index.html | Track page | 200 | / | (none: indexable) | No | Redirect (intentional) | Old index page, meta refresh to / | Keep | No change |
| /daily-tech-shots/2026-12-07/ | Daily Tech Shot | 200 | /daily-tech-shots/2026-12-07/ | noindex | No | Should be indexable today | Published today but still noindex: the scheduled rebuild did not run | Fallback schedule; check out latest main | Page fixed by the 08:50 UTC run; workflow fixes in PR |
| /admin/ | Other | 200 | /admin/ | noindex, nofollow | No | Excluded (intentional) | noindex, but robots.txt blocked Google from seeing it | Unblock in robots.txt | Fixed (not deployed) |
| /my-learning.html | Track page | 200 | /my-learning.html | noindex | No | Excluded (intentional) | Personal progress page | Keep noindex | No change |
| /promote/ | Other | 200 | /promote/ | noindex | No | Excluded (intentional) | Promotion tools | Keep noindex | No change |
| /404.html | Track page | 200 | - | noindex | No | Excluded (intentional) | Error page | Keep noindex | No change |
| /nonexistent-page | Other | 404 | - | noindex | No | Not found | Missing page returns 404 + noindex | - | OK |
| /data-engineering | Other | 200 | /data-engineering.html | (none: indexable) | No | Alternate (intentional) | Variant of /data-engineering.html | Canonical is correct | No change |
| /daily-tech-shots | Daily Tech Shot | 301>200 | /daily-tech-shots/ | (none: indexable) | No | Redirect (intentional) | Variant redirects to /daily-tech-shots/ | Keep | No change |
| https://www.mitechshots.com/ | Other | 301>200 | / | (none: indexable) | No | Redirect (intentional) | Variant redirects to / | Keep | No change |
| http://mitechshots.com/cloud.html | Other | 301>200 | /cloud.html | (none: indexable) | No | Redirect (intentional) | Variant redirects to /cloud.html | Keep | No change |
| http://www.mitechshots.com/ | Other | 301>200 | / | (none: indexable) | No | Redirect (intentional) | Variant redirects to / | Keep | No change |
| /roadmaps | Roadmap | 301>200 | /roadmaps/ | (none: indexable) | No | Redirect (intentional) | Variant redirects to /roadmaps/ | Keep | No change |
| /questions/sql/not-in-with-null | Interview question | 301>200 | /questions/sql/not-in-with-null/ | (none: indexable) | No | Redirect (intentional) | Variant redirects to /questions/sql/not-in-with-null/ | Keep | No change |
