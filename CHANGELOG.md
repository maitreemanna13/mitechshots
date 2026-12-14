# MiTechShots changelog

Work for the "completely free learning platform" brief happens on the branch `feature/free-learning-platform`.
Nothing on this branch is live until the owner approves a deploy.

## Unreleased (feature/global-design-system): one design and a dark mode for the whole site

### Added
- Light and dark mode on every page, with the colours of the Python reference. The first visit follows the system setting; a
  choice is saved in the browser, set before the first paint, and shared by all pages and open tabs.
- One design system in `tools/design/` (colour tokens, learning layout, guide content, script), put into the site files by
  `tools/design_system.py`.
- The learning layout on every content page: breadcrumb, section tabs, search box ("/"), topic list on the left, "On this page" on the right.
  `tools/page_frame.py` adds it, so the page builders did not change much.
- A search index for the whole site: guide sections, names used in code, interview questions, practice, courses and roadmaps.
- Code blocks of the guides: language label, Copy, and Collapse and Full screen on long blocks.

### Changed
- The 60 study guides are plain HTML pages. Before, a script drew each page from a bundle in the file. Their sources are in
  `tools/guides/`, and `tools/build_guides.py` builds the pages. Text, anchors, links, addresses and metadata are the same.
- Track pages show numbered cards with chapter and question counts, reading time, level and an "Opened" mark.
- Sitemap dates follow the words of a page only, so a design change no longer changes them.

### Removed
- Lists that only repeated another menu on the page: "All Python topics" on the Python reference, "Explore other tracks" on
  the track pages (now tabs) and "Other quizzes" on the quiz pages (now tabs).

## Unreleased (feature/course-page-left-menu): left menu on the course page

- The Data Architecture course page has the contents menu of the study guides on the left: modules, filter and current position.
- Its "Start with an available chapter" and "Learning paths" blocks are removed. The learning paths page stays.

## Unreleased (feature/python-advanced-link): link from the Python Reference to the advanced guide

- `Python Reference.html` ends with a button to Python for Data Engineers, the guide on the Advanced Data Engineering page.

## Unreleased (feature/python-page-end-link): practice link at the end of the Python pages

- Both Python guides and the 23 Python topic pages end with a "Practise Python" button to the Python part of the Practice page.

## Unreleased (feature/python-card-practice): Python cards link to Python practice

- Both Python guide cards have a second link, "Practise Python", to the Python part of the Practice page.
- The Practice page lists the 252-question Python bank. The Python reference links back to the exercises and practice sets.

## Unreleased (feature/python-reference): complete Python reference

### Added
- **Python for Data Engineers** (same URL) is now the entry page for 23 sections, 252 practice questions, 40 interview questions,
  28 cheat sheets and a package table: 50 new pages under `python/`.
- A Python playground in the browser on these pages. It loads only when a reader presses Run, and nothing is sent to a server.
- An optional dark view on the Python pages. Light stays the default.
- `tools/build_pyref.py` and `tools/pyref/`: text sources, recorded outputs, tests, tracker and final report.

### Changed
- `Python Reference.html`: eight code corrections, among them paginated S3 listings, file encoding and `Decimal` for money.
- The original article stays on the entry page with its old anchors. Its output now matches pandas 3.

### Known limits
- 54 of 185 code examples do not run in the browser: 41 show recorded output, 13 are labelled as not run. Details are in
  `tools/pyref/FINAL_REPORT.md`.

## Unreleased (feature/streaming-reference): two fixes for all study guides

- Copy buttons and wide tables: positions are read once for all blocks. On the Kafka page with a slowed processor, blocking time
  fell from about 12 s to between 9 and 10 s, and the time in the guide script from 2.5 s to 0.5 s.
- Code blocks and tables that scroll sideways can be reached with the Tab key and scrolled with the arrow keys. The axe scan
  (WCAG 2 A and AA) has no findings left on the six guides tested.

## Unreleased (feature/streaming-reference): validation and download, Phase 9

### Added
- `assets/downloads/streaming-examples.zip`: the streaming examples with a README, requirement files and a Docker Compose
  file. The Architecture and Interview pages link to it.
- `tools/streaming/FINAL_REPORT.md`: counts, test results, limits and pending work.

### Known limits
- Long guides keep a slow phone busy for several seconds after the text appears. Measurements are in the report.
- Code blocks and tables that scroll sideways cannot be reached with the keyboard, on all guides.

## Unreleased (feature/streaming-reference): practice and interview questions, Phase 8

### Added
- **`Streaming Interview Reference.html` (new page):**
  - a learning map of the 16 parts of the streaming reference;
  - 60 interview questions for six roles, each with a short answer and an expandable detail;
  - 55 practice questions on comparisons, projects, troubleshooting and capacity;
  - six coding exercises with hints and tested solutions;
  - quick revision cards and a table of important numbers.
- **`AWS Kinesis Reference.html`:** 15 practice questions on PySpark with Kinesis and 15 on Flink with Kinesis. The
  Firehose set grew from 12 to 15, and the Kinesis set from 15 to 16.
- **Example code:** `tools/streaming_code/exercises/`.

### Changed
- `tools/build_site.py`: one new entry in the guide list.
- The other streaming pages link to the interview page.

### Added for all study guides (approved by the owner on 2026-12-12)
- Syntax colours in code blocks, without a library. They use the CSS Custom Highlight API, so the page's elements and
  copied code stay the same. A browser without this API shows plain code, as before.
- Guides with 12 or more sections: each chapter in the contents can open a list of its subsections, the contents filter
  also finds subsections, and on small screens the contents can be hidden.
- Sections with three or more hidden answers: a button that opens or closes all of them, and for question sets a filter
  by level.
- `interview-prep.html` links to the streaming interview and troubleshooting pages.
- New files: `tools/guide_ui.py` and its test `tools/test_guide_ui.mjs`. Small edits in `tools/build_site.py` and
  `tools/interview_hub.py`.

### Not done
- Light and dark mode. Colours are written into each page, so this is a separate project for the whole site.

## Unreleased (feature/streaming-reference): comparisons, projects, scenarios and capacity, Phase 7

### Added
- **`Streaming Architecture Reference.html` (new page):**
  - 14 comparison tables, such as Kafka vs Kinesis, Kinesis vs Firehose and Spark vs Flink, each with the questions
    that decide the choice;
  - six end-to-end projects: banking, fraud detection, AWS-native analytics, database CDC, multi-destination delivery
    and IoT, with code, tests or recorded runs, failure handling, security and cost;
  - capacity planning for 10,000, 100,000 and 1 million events/s and for 1, 5 and 10 TB a day, with AWS list prices
    for Mumbai of 12 December 2026.
- **`Streaming Troubleshooting Reference.html` (new page):** 35 simulated production incidents, from the first symptom
  to the root cause, the fix, the prevention and an interview-ready answer.
- **Example code:** `tools/streaming_code/capacity/` and `project_bank/`, `project_fraud/`, `project_aws/`,
  `project_cdc/`, `project_fanout/`, `project_iot/`.
- **Generator:** `tools/page_streaming_arch.py`.

### Changed
- `tools/build_site.py`: two new entries in the guide list.
- The Kafka, Kinesis and PyFlink pages link to the new pages.
- Comment lines in code blocks keep their indentation.

### Known limits
- Nothing ran against AWS, a Kafka broker or MongoDB. Cost and size figures are estimates from stated assumptions.
- The new pages appear in the navigation, track page and sitemap after the merge and one site build.

## Unreleased (feature/streaming-reference): Amazon Data Firehose, Phase 6

### Added
- **Seven sections on `AWS Kinesis Reference.html`:**
  - architecture: sources, buffering, format conversion, prefixes, dynamic partitioning, failures, encryption,
    IAM, metrics, latency and cost;
  - destinations: S3, Redshift, OpenSearch Service and Serverless, Iceberg, HTTP endpoints and partners, with
    complete configurations and a list of stores that Firehose does not support;
  - producing with boto3: batching, partial failures, bounded retries, newline-delimited JSON, alarms;
  - PySpark to Firehose with `foreachBatch`, including a failed and restarted run;
  - Flink to Firehose with the official connector;
  - reading Firehose output from S3 with Spark and Auto Loader;
  - 12 practice questions.
- **Example code:** `tools/streaming_code/firehose_client/`, `firehose_config/`, `spark_firehose/` and
  `flink_firehose/`.
- **Three code labels** in `tools/streaming/ui.py`: local Spark with Firehose-shaped files, recorded offline runs,
  and configurations checked against the AWS API model.

### Changed
- `firehose-lambda` now shows a complete handler: validation, cleansing, derived columns, masking, partition keys
  and logging (9 unit tests).
- PyFlink page: the Firehose sink is now listed as at-least-once, based on Flink's `AsyncSinkBase` documentation.

### Fixed
- Spark to DynamoDB example (Phase 5): a replayed micro-batch raised `ConditionalCheckFailedException` and stopped
  the query on every restart. The example now treats that error as "already written".

### Known limits
- Nothing ran against AWS.

## Unreleased (feature/streaming-reference): Kinesis with Spark and Flink, Phase 5

### Added
- **Seven sections on `AWS Kinesis Reference.html`:**
  - Kinesis Data Streams architecture and limits: 27 concepts, capacity modes, keys and sequence numbers,
    resharding, hot shards, encryption, cross-account and private access, with current quotas;
  - producers in Python: batching, partial failures, retries with full-jitter backoff, duplicates, KPL vs boto3;
  - consumers: iterators and their expiry, checkpoints, KCL leases, Lambda event source mapping, EFO, resharding;
  - PySpark Structured Streaming with Kinesis on EMR, Glue, Databricks and open-source Spark, with 10 pipelines;
  - Apache Flink with Kinesis: connectors, SQL source, deduplication, windows, 7 sink pipelines, recovery;
  - Amazon Managed Service for Apache Flink: packaging, IAM, deployment, snapshots, scaling, metrics and cost;
  - 15 practice questions.
- **Example code:** `tools/streaming_code/kinesis_client/` (an in-memory fake Kinesis, producer and consumer, 11
  unit tests run at every build), `spark_kinesis/` (local Spark run, recorded) and `flink_kinesis/` (local
  PyFlink run and plan checks against the real connector jars, recorded).
- **Two code labels** in `tools/streaming/ui.py` for the local Kinesis runs.

### Known limits
- Nothing ran against AWS. Code that needs streams, EMR, Glue, Databricks or Managed Flink is labelled
  static-checked, plan-checked or illustrative.
- The awslabs Spark connector is not on Maven Central, so it was not run locally; connector-shaped rows stand in.

## Unreleased (feature/streaming-reference): Flink with Kafka, Phase 4

### Added
- **Seven Flink sections on `PyFlink Reference.html`** (the owner asked for Flink on its own page; the 11
  original sections are unchanged):
  - Flink architecture for Kafka pipelines, with 3 diagrams;
  - local setup: verified version matrix (Flink 1.20.6 LTS), Docker Compose and run commands;
  - PyFlink DataStream and Flink SQL with Kafka: validation, dead-letter output, deduplication with TTL, event-time
    windows, late events and an exactly-once Kafka sink;
  - eight destinations: Kafka, S3, Iceberg, PostgreSQL (JDBC), MongoDB, Kinesis, Firehose and OpenSearch
    (no 1.20 connector exists, so alternatives are shown);
  - advanced use cases: alerts, repeated transactions, a fraud state machine, enrichment and sessions;
  - Spark Structured Streaming versus Flink (16 dimensions);
  - 15 practice questions.
- **Example code** in `tools/streaming_code/flink_kafka/`. The processing logic, use cases and SQL windows ran
  on a local PyFlink 1.20.6 mini cluster; `record.py` stores their output with a hash, and the build fails if the
  code changes without a re-record. The job graph and the sink DDLs are plan-checked against the real connector
  jars.
- **Two code labels:** "Tested locally" for Flink runs and "Plan-checked" (`tools/streaming/ui.py`).
- **Kafka page:** a short "Apache Flink with Kafka" section that links to the new sections.

### Changed
- **PyFlink description** in the `build_site.py` reference list (a shared file).

### Known limits
- No Kafka broker was available, so no code read from or wrote to Kafka.
- The S3 Parquet plan failed locally because Hadoop classes were missing; the page says so.

## Unreleased (feature/streaming-reference): Kafka and Kinesis pages split

### Changed
- **Two pages instead of one:**
  - `Streaming Kafka Kinesis Reference.html` keeps its URL and is now the Kafka page, titled
    "Apache Kafka & Stream Processing", with a new heading, subtitle and description.
  - `AWS Kinesis Reference.html` is now the home of the Kinesis and Firehose material.
- **What moved:**
  - The boto3 producer and consumer code moved to a new section, "Python Producers and Consumers with
    boto3". It is now static-checked and has official doc links.
  - The Firehose Lambda moved to a new section, "Firehose Lambda Transformation". It is now a tested example:
    3 unit tests, run at build, showing Ok, Dropped and ProcessingFailed records.
  - The Kinesis overview on the Kafka page duplicated the Kinesis page, so it was removed. Its three verified
    corrections were applied to the Kinesis page's tables: shard read calls and record size, the three capacity
    modes, and the history of Managed Flink and Kinesis Data Analytics for SQL.
- **Old links keep working:** section `kinesis` on the Kafka page is now a short "Moved" section with links to
  the new sections, so links to `#kinesis` and `#kinesis-code` still land somewhere useful. The ksqlDB section
  keeps its `firehose-ksqldb` anchor.
- **Kinesis page description** updated in the `build_site.py` reference list (a shared file).
- **Roadmaps:** the streaming step now links to the Kinesis page for the Kinesis family (`tools/roadmaps.py`,
  a shared file).

### Fixed
- **Duplicated notes:** the Phase 1 notes under the kafka-python and boto3 code were added again on every
  rebuild, because the build restyles them and the check no longer matched. They are now detected by their
  text, and the duplicates are removed.
- **Firehose failure location:** the text said "error output prefix". It now says the `processing-failed`
  folder, as the Firehose docs do.

## Unreleased (feature/streaming-reference): Kafka & Kinesis reference, Phase 3

### Added
- **Eight PySpark-with-Kafka sections:**
  - local setup: versions verified to work together (Spark 4.1.4, Delta 4.3.1, Iceberg 1.12.0), Docker Compose,
    a producer and a shared module;
  - reading topics: every offset and timestamp option;
  - processing: validation, dead-letter routing, joins, windows, watermarks and deduplication;
  - 12 destination pipelines, each with a diagram;
  - a CDC pipeline into Delta Lake with complete SCD Type 1 and Type 2 MERGEs;
  - writing to several destinations, with failure and recovery;
  - performance tuning;
  - a practice set.
- **Locally tested Spark examples** in `tools/streaming_code/spark_kafka/`: processing, CDC to Delta, and
  multi-sink recovery. They ran on local Spark with a file source in place of Kafka. `record.py` stores each
  output with a hash of the code, and the page build fails if the code changes without a re-record.
- **12 SVG diagrams and 15 practice questions.**

### Not tested
- The Kafka-facing Spark code and the 12 destination pipelines are static-checked only. No broker or cloud
  account was used.

## Unreleased (feature/streaming-reference): Kafka & Kinesis reference, Phase 2

### Added
- **Seven more Kafka sections:**
  - security and governance: TLS, SASL mechanisms, ACLs, and MSK IAM with secrets read from the environment;
  - monitoring, tuning and troubleshooting: key MBeans, MSK monitoring levels and a troubleshooting tree;
  - Kafka Connect: workers, tasks, the REST API, error handling and connector licences;
  - schema registry and data contracts: formats, wire format and compatibility modes;
  - Debezium CDC from PostgreSQL and MySQL, with S3, MongoDB and JDBC sinks;
  - two practice sets.
- **2 SVG diagrams and 30 practice questions.**
- **Tested examples** in `tools/streaming_code/`: a CDC apply simulation and a schema-compatibility checker
  (8 unit tests). Connector and client configurations are static-checked and marked as not cloud-tested.
- **Contents filter** (shared guide script in `tools/build_site.py`): guide pages with 12 or more sections get a
  search box above the contents list.

### Changed
- The meta description of the Kafka & Kinesis reference now mentions security, Connect and CDC.

## Unreleased (feature/streaming-reference): Kafka & Kinesis reference, Phase 1

Plan, sources and tracker: `tools/streaming/`. Generator: `tools/page_streaming.py`.

### Added
- **Seven Kafka sections** on the Kafka & Kinesis reference:
  - fundamentals, with every core concept shown on a banking example;
  - internals: storage, replication, the high watermark and last stable offset, KRaft, and ZooKeeper migration;
  - producer and consumer internals, with tables of verified Kafka 4.4 defaults;
  - delivery semantics, with five failure timelines;
  - partitioning and sizing;
  - an advanced practice set.
- **5 SVG diagrams and 30 practice questions** with expandable answers and difficulty levels.
- **Code-status badges** (tested, static-checked, illustrative) on every new code block, and an official
  documentation list with the verification date at the end of each new section.
- **Tested examples** in `tools/streaming_code/`: a delivery-semantics simulation and a Kafka sizing
  calculator (9 unit tests). Both run at build time, so the output shown on the page is real.

### Fixed
- **Outdated AWS names.** "Kinesis Data Firehose" is now Amazon Data Firehose, and "Kinesis Data Analytics" is
  now Managed Service for Apache Flink. The page notes that the SQL applications were discontinued.
- **Kinesis limits.** Added the record size, capacity modes and read limits.
- **Firehose Lambda example.** It wrote the Lambda request id as `processed_at`; it now writes a UTC timestamp
  and documents the `Dropped` and `ProcessingFailed` results.
- **Exactly-once.** The explanation now separates Kafka transactions from idempotent sinks.
- **Labels and licensing.** The educational boto3 and kafka-python samples are labelled as such, and the
  ksqlDB licence is stated.

## Unreleased (feature/courses-phase1): Courses section, Phase 1

Course: "Data Architecture, Advanced Data Engineering & Agentic AI Masterclass". Design and status rules: `tools/courses/data-architecture/ARCHITECTURE.md`.

### Added
- **Courses section** at `/courses/`, with the course landing page, learning paths with an optional diagnostic, practice questions with filters, capstone projects, and a progress page. Module and chapter pages are built only for modules that have content.
- **Course catalogue** (`tools/course_catalog.py`): 20 modules, 253 chapters, 5 learning paths, refreshers and 6 capstones. Counts on pages are computed from it.
- **Three complete chapters, in review:** Spark data skew and production troubleshooting; the TOGAF ADM for enterprise data architecture; building a tool-calling data engineering agent. Each has concepts at four depths, diagrams, a lab, 3 simulated scenarios, 15 practice questions, mistakes, a decision guide, an assessment, revision notes and references.
- **Validator and tests:**
  - `tools/course_schema.py` stops the build if a chapter breaks the content rules.
  - `tools/test_course_code.py` runs the three labs (6 runs, 19 unit tests) against recorded output.
- **Course progress** saved in the browser only: completed chapters, solved and bookmarked questions, assessment scores and the suggested path. Chapter visits and bookmarks also show in My learning.
- **Navigation and home page:** a "Courses" menu, a featured course card on the home page and a footer link. The menu uses compact spacing up to 1599 px so the header still fits at 1440 px.
- **Share cards:** a `course` kind.
- **Tracking documents** in `tools/courses/data-architecture/`.

### Not live yet
- The course and its chapters are in review: every course page is noindex and outside the sitemap until they are set to published.

## Unreleased (fix/indexing-audit): Search Console indexing audit

- **robots.txt no longer blocks `/admin/`.** The page already has noindex, but Google can't read a noindex on a page it is told not to fetch. It is a sign-in screen; its data stays behind the authenticated API.
- **Daily build gets a fallback run at 09:05 India time.** GitHub ran the 06:05 schedule over 8 hours late on 7 December, and until a run happens the day's Tech Shot stays noindex and out of the sitemap. The second run does nothing if the first already built the day.
- **Daily build checks out the latest `main`.** A run queued behind another built the commit that triggered it, so its push was rejected.

## Unreleased (feature/seo): readership analytics

Full details, costs and test results: `tools/ANALYTICS-REPORT.md`.

### Added
- **View and engaged-read counting:**
  - It is stored centrally in the existing Cloudflare Worker and D1 database (new tables `events`, `totals`, `marks` and `visitors`). Nothing is paid.
  - One view per page per 30-minute session.
  - An engaged read means 30 seconds of active reading and 60% scrolled (12 seconds and 50% for short pages and Tech Shot articles). Time only counts while the tab is visible and the reader is active.
  - Retries and repeat views never count twice. Crawlers, automation, Do Not Track, Global Privacy Control, opted-out browsers and the administrator are not counted.
- **Public counts** on guides, Tech Shots, articles, questions, challenges, roadmaps, certification pages and quizzes:
  - views and engaged reads, plus likes, bookmarks and quiz attempts when there are any;
  - small icons in the existing colours, shown only once a page has at least one view.
- **Trending on MiTechShots** on the home page: the five most viewed articles of the last seven days, with views and reading time. Until five articles have at least three views each, the home page shows only "Recently published", as before.
- **Private dashboard at `/admin/`:**
  - protected by an administrator key checked by the Worker; marked noindex and blocked in `robots.txt`;
  - views, estimated unique visitors (shown apart from signed-in accounts), returning visitors, engaged reads, reading time and scroll depth;
  - trends by day, week or month, top articles, technologies, traffic sources (Google, LinkedIn and others), campaigns, devices, quizzes and MiResumeBuilder clicks;
  - filters and CSV export.
- **`/privacy/` page**, linked from the footer, with a "Don't count my visits" switch.
- **Optional Google Analytics 4:** off until a measurement id is set in `tools/analytics.py`. It then loads only after the visitor agrees in a consent notice, and sends custom events with content ids only.

## Earlier (feature/seo): technical SEO

Full audit and numbers: `tools/SEO-REPORT.md`. Run the audit any time with `python tools/seo_audit.py . --live`.

### Fixed
- **Tech Shot pages for future days were indexable.**
  - 62 pages (60 days and 2 articles) are written ahead of their publication date. They were not in the sitemap and not linked from anywhere.
  - They now carry `noindex` until the first build after they are published. Their share cards are still made in advance.
- **Guides had no viewport tag in the served HTML.** All 58 guides now have one, so Google's mobile check sees a mobile page before any script runs.
- **Structured data:**
  - Guide and SQL-question TechArticle data now includes `image` (the page's share card) and `datePublished` (the date the page was first committed).
  - Day pages' LearningResource data also includes `image`.
- **Duplicate meta descriptions:**
  - Seven day pages shared one description, because the question text was generic.
  - Day-page descriptions now name the technology, the date and the topic.
- **Titles and descriptions too long for search results:**
  - Titles drop their middle category label when they run over 65 characters.
  - Descriptions are cut at a word boundary at 160 characters.
  - Social cards keep the full text.
  - Certification titles no longer repeat the exam name (they read "Data Engineer Associate" before, with the name repeated in brackets).
- **Sitemap dates:**
  - `lastmod` was the last commit date. Every build rewrites every file, so that date said nothing about the content.
  - It is now the day the page's main content last changed (`tools/content_dates.py`, stored in `tools/content_dates.json`).
- **robots.txt:** `/tools/` (build scripts) and `/CHANGELOG.md` are excluded from crawling.

### Added
- **Day pages:**
  - a byline and date: "By MiTechShots · Sunday, 6 December 2026 · Advanced";
  - a plain-HTML "Keep learning" section: the guide section the question comes from, the day's insight, up to three earlier Tech Shots on the same technology, and the archive.
- **Tech Shot articles:** a byline, and links to up to three other articles (same technology first).
- `tools/seo_audit.py`: an offline audit of every built page. It also has a live HTTP check.
- `.github/workflows/daily-build.yml`: a rebuild at 06:05 India time each day, so the new day's page becomes indexable and enters the sitemap. **Not active until the owner approves it** (see the report).

## Earlier (feature/home-refine): feedback votes fix

### Fixed: "Was this helpful?" votes were never shared
- **Root cause:** the site had no backend. Votes were saved only in each visitor's own browser (localStorage) and sent as a GoatCounter event. No shared count existed, and none was fetched or shown, so other visitors' likes could never appear.
- **Fix:** a new free Cloudflare Worker and D1 database (`tools/feedback-worker/`).
  - One vote per visitor (or signed-in account) per page, written atomically.
  - Live counts on every page's Yes/No buttons.
  - Change or remove a vote.
  - "Thanks" appears only after the server confirms the save. Failures roll back and offer "Try again".
  - Rate limits and an allow-list of content ids (`assets/feedback-ids.json`).
  - `/` and `/index.html` share the id `homepage`.
- **Also:** the Tech Shot "Useful?" buttons now use the same shared counts as their day page. The Promote page has a live "Feedback votes" table by page, type and technology.
- **Deployed:** the Worker runs at `https://mitechshots-feedback.mitechshots.workers.dev` (D1 database `mitechshots-feedback`). Votes are accepted once this site build, which includes `assets/feedback-ids.json`, is live.

## Earlier (feature/home-refine)

### Added: Daily Tech Shot (`tools/techshots.py`, `tools/build_techshots.py`)
- **Home page section** after the hero:
  - Question of the Day with options, a submit button, the result, the answer, the explanation, a production note, the related guide, a bookmark, feedback and share buttons.
  - Today's Technical Insight with its image, reading time, "Read full article" and share buttons.
  - A "Missed a Tech Shot?" carousel, newest first.
- **Pages:**
  - `daily-tech-shots/` is the archive, with search, filters (technology, type, difficulty, month) and "Load more".
  - Each day has its own page at `daily-tech-shots/<date>/`.
  - Each original article has its own page at `daily-tech-shots/<slug>/`.
  - Only published days are listed or included in the sitemap. Share previews never show the answer.
- **Scheduling:**
  - Content publishes daily at 06:00 Asia/Kolkata. The browser picks the newest published entry, so new days appear without a rebuild (the schedule is built 60 days ahead).
  - Edit the schedule with `SCHEDULE` overrides (draft, scheduled, archived). View it with `python tools/techshots.py list|calendar`.
  - `MT_NOW` (build) and `?ts_now=` (browser) simulate a different time for testing.
- **Progress:**
  - Answers are saved in the browser (`qc.tsd`) and count in the quiz history, accuracy, results by technology, weak topics and bookmarks.
  - My learning shows the number answered, the streak and accuracy.
- **Analytics:** GoatCounter `techshot/...` events: view, attempt, correct or wrong, bookmark, feedback, insight-click, related-click, carousel-click, archive-filter.
- **Share types:** "Question of the Day" (`dailyq`) and "Tech Shot" (`post`). Share links keep a guide section's `#anchor`.

### Changed: home page
- Content is narrower (1240px) and centred.
- Track tiles are a 4-column grid, with an 8th tile for Certifications.
- Popular guide cards are compact, with reading time and difficulty.
- A new "Recently published" section is ordered by first-commit date.
- The MiResumeBuilder banner now also appears on the home page.
- The out-of-date "Free" text in the stats band is corrected.

## Earlier (feature/resume-builder-promo)

### Added: MiResumeBuilder banner (`tools/resume_promo.py`)
- **Where it appears:**
  - At the end of every public page except the home page, after the "Was this helpful? / Share" block and before the footer.
  - On quiz pages, only with the result, once the quiz is finished. It never appears while a quiz is in progress.
- **Contents:** "From the creator of MiTechShots", a headline that fits the page, the description, three benefits,
  "Build Your Resume for Free" (`/build`), "Check Your ATS Compatibility" (`/ats-resume-checker`) and a small drawn resume preview.
- **Headlines** come from fixed templates chosen by page type and technology, for example:
  - Spark: "Turn your Spark expertise into a job-ready resume."
  - SQL: "Showcase your SQL skills with a professional resume."
  - Interview questions: "Ready for your next interview? Upgrade your resume."
  - Everything else: "You've built your skills. Now build your resume."
- **Claims checked against miresumebuilder.com (FAQ and pricing, 5 December 2026):**
  - Templates, edits, PDF and Word downloads, and the ATS checker are free.
  - Downloads need a free sign-in.
  - AI suggestions use daily free credits: 5 a day when signed in, 3 without an account. The banner says "free daily credits" and never "unlimited AI".
- **Styling:** MiResumeBuilder's plum (`#702d55`) and rose (`#a45380`) are used as accents on the site's own card style.
  - The preview has a fixed size, so the layout does not shift.
  - There is no animation and no pop-up.
  - Links open in a new tab.
- **Tracked links:** `utm_source=mitechshots&utm_medium=referral&utm_campaign=resume_builder&utm_content=<page>`, plus `utm_term=page_end` or `utm_term=quiz_result`.
- **GoatCounter events** (page key only):
  - `promo/view/<type>/<technology>/<page>`: counted when half the banner is on screen.
  - `promo/click/build/...` and `promo/click/ats/...`.
  - `/promote/` lists the filters and explains how to work out the click-through rate.
- **Settings** in `CONFIG`: a global switch, which page types show the banner, headlines, button text, links, benefits and an optional preview image.
- The footer has a new **"Our products"** section linking to MiResumeBuilder.

## Unreleased (feature/content-sharing)

### Added: a social preview for every public page
- Each of the 178 public pages has its own 1200x630 card in `assets/og/`, for example `assets/og/spark-databricks-reference.png`.
  - The card shows the logo, the page title, the technology and page type, a one-line summary, an icon and "100% free · no sign-up".
  - Long titles shrink and wrap so they are never cut off.
- **How the cards are made:**
  - `tools/og_render.mjs` draws them in headless Edge, using the site's own fonts (stored in `tools/og-fonts/`) and colours.
  - The build runs it automatically and only redraws cards whose content changed. It needs no npm packages and no paid service.
  - If Edge is not available, the page keeps the site-wide image instead of a broken link.
- **Meta tags in the HTML itself,** not added by JavaScript:
  - `og:image`, `og:image:alt`, `twitter:title`, `twitter:description`, `twitter:image` and `twitter:image:alt` for every page.
  - The existing canonical, `og:title`, `og:description` and `og:url` are kept.
- My learning, the 404 page and the promotion page keep the site-wide image and get no share buttons.

### Added: share buttons on every public page
- **Below the title and description:** LinkedIn, WhatsApp and Copy link.
  - A **More** menu holds X, Facebook, Telegram, Reddit, Email and "Create a LinkedIn post".
  - On guides the buttons sit next to Bookmark.
  - On phones the buttons show icons only, and a native **Share** button appears where the device supports it.
- **At the end of every page:** "Was this content helpful?" with Yes and No, then "Found this useful? Share it with your network."
- **Section links on guides:** a link icon beside each section heading copies or shares a link straight to that section.
- **Share links carry UTM tags,** so visits from them show as campaigns in GoatCounter: `utm_source=<platform>&utm_medium=social&utm_campaign=share`.
- Only the platforms' public share URLs are used. No social account needs to be connected, and nothing is posted automatically.

### Added: post generator
- "Create a LinkedIn post" opens a dialog with the preview card, an editable suggested post, the direct link, and buttons to:
  - copy the text and open LinkedIn;
  - copy the post text;
  - copy the link;
  - download the image;
  - share on other platforms.
- The suggested post is built from fixed templates using the page's own title, description and technology hashtags. No AI is used.
- LinkedIn does not let other sites fill in the text of a post, so the text is copied for the visitor to paste.

### Added: content promotion page (`/promote/`)
- Search all 178 public pages and filter them by technology and page type, newest first or A to Z.
- Each page shows its preview card and has buttons to write a post, copy the link, download the image or open LinkedIn.
- The page is `noindex`, not in the sitemap and not linked from the site. It shows public content only.

### Added: analytics (GoatCounter events, no personal data)
- `share/<platform>/<technology>/<page>`: a click on a share button. A click does not prove that a post was published.
- `share/copy-link`, `share/copy-post`, `share/image-download` and `share/linkedin-post`.
- `feedback/up` and `feedback/down`, per page.
- `referral/new` and `referral/returning`, per source and page, for visits that arrive from a shared link.
- `referral/engaged`: the visitor was still on the page after 30 seconds.

## Unreleased (feature/nav-quiz-cert-centres)

### Changed: navigation
- **Six menus in the header**: Learn, Roadmaps, Practice, Quizzes, Certifications, Interview Prep. Each has a dropdown.
  - Keyboard: Enter or Arrow Down opens a menu, arrow keys move through it, Escape closes it and returns focus.
  - The current section is highlighted, and the exact current page gets `aria-current`.
  - At 1199px and below the menus fold into a burger menu. On phones the profile links move inside the burger menu.
- **Search and a profile menu** in the header. The profile menu has My dashboard, Progress, Bookmarks, Quiz results and Certifications.
  Account settings and sign-out stay in the sign-in widget.
- The same header is used on guide pages.
- No URLs moved, so no redirects are needed.

### Added: Quiz Centre (`/quizzes/`)
- **331 original questions** across SQL, Python, PySpark, Databricks, AWS, Kafka, Airflow, data architecture and generative AI.
  - Each question has an id, technology, topic, difficulty, type, explanation, related article, roles, certifications and an updated date.
  - Question types: single choice, multiple choice, true/false, code output, SQL, scenario and architecture decision.
  - The existing practice sets are reused under stable ids, so earlier scores are kept.
- **Answers checked by running them.** `tools/verify_quizbank.py` runs 14 PySpark answers on a local Spark session and 15 SQL answers in SQLite.
  All 29 pass.
- **Building a quiz**: choose technology, difficulty, topic and 10, 20, 30 or 50 questions.
  - Practice mode shows the answer after each question. Timed mode counts down and submits when time runs out.
  - Questions and options are shuffled.
- **Daily quiz** (10 questions, the same for everyone on a given day) and **weekly challenge** (20 harder questions, timed, new every Monday).
- **Resume** an unfinished quiz; **retry missed questions**; **bookmark questions**; attempt history.
- **Results page**: score, accuracy, time, explanations, a score per topic, weak areas, what to read next,
  and a comparison with your previous attempt.
- One indexable page per technology, with Quiz structured data and breadcrumbs.

### Added: Certification Centre
- **Databricks Data Engineer Associate** added as the fourth exam.
  - Seven sections from the May 2026 exam guide (updated 6 August 2026).
  - 26-question practice mock; 11 of the questions are new.
- **15, 30 or 60-day study plans**, plus a daily goal (30, 60 or 90 minutes).
  Anyone already following the original week-based plan keeps it and their ticks.
- **On each exam page**:
  - Topic practice and a timed mock built from the question bank.
  - Retry missed questions.
  - Flashcards.
  - A printable revision sheet.
  - Personal notes.
- Readiness now combines practice-set scores and Quiz Centre results for each domain.
- Exams are defined in `tools/certs.py`. To add an exam, add an entry there and give it a question set.
- No real exam questions are used, and no affiliation with AWS or Databricks is claimed.

### Added: dashboard (My learning)
- **"Continue your preparation"**: unfinished quizzes and study plans you have started.
- **Quiz results** (`#quizzes`):
  - Totals and an accuracy trend over your last 10 attempts.
  - Accuracy by technology.
  - Recent mock exams.
  - Weak topics.
  - Bookmarked questions.
- Direct links to `#progress`, `#bookmarks`, `#quizzes` and `#certifications`.
- My learning stays `noindex` and is not in the sitemap.

### Added: interview prep by category
- The Interview Prep page has a hub with six categories, each linking to existing content:
  by technology, by role, scenario-based, production troubleshooting, architecture and system design, and mock interviews.
  The build fails if any of those links is broken.
- The Practice hub has a Quiz Centre card. The footer links to the Quiz Centre and to Interview Prep.

### Known limits
- No dark theme. The cream and rust colours stay as they are.
- Answer keys are in the downloaded question files. A static site cannot hide them.
- PySpark code cannot run in the browser. PySpark is covered by output questions whose answers were checked on real Spark.
- Live mock interviews with a person are not available. Timed quizzes and mock exams are the closest thing.
- Progress is saved in the browser only.

## Unreleased (feature/free-learning-platform)

### Added: engagement (phase 4, part 1)
- **Daily tech challenge** (`/challenges/`).
  - 35 original production-style challenges across SQL, Python, PySpark, Databricks, AWS, Kafka,
    data architecture, generative AI and system design.
  - Each has a difficulty, a hint, a worked solution, example code, common mistakes and links into the guides.
  - The SQL and Python solutions were run to check them.
  - Today's challenge is picked from the learner's local date in a fixed rotation, so it is the same for everyone, with no server and no AI API.
  - A Hard **weekly challenge** rotates each Monday.
  - Every challenge has its own indexable page.
- **Self-assessment** on each challenge ("I solved it" / "I needed the solution"), with challenge stats (done, streak, this week).
- **Spaced revision reminders**:
  - Completed roadmap topics, questions marked done and challenges come back after 1, 3, 7, 14, 30 and 60 days.
  - "Revise today" appears on My learning, and a due count shows on the My learning link.
- **18 achievement badges and milestones**: streaks, challenges, quizzes, exercises, roadmaps, revisions, notes and exam readiness.
- **A "Today's challenge" card** on the dashboard.

### Added: certification preparation (phase 4, part 2)
- **Study plans** (`/certifications/`) for three exams, checked against the official exam guides on 5 December 2026:
  - **AWS Solutions Architect – Associate (SAA-C03).** Exam guide v1.1 (29 October 2026). Domains 30/26/24/20.
  - **AWS Solutions Architect – Professional (SAP-C03).** SAP-C03 replaced SAP-C02 on 17 November 2026, with five new domains (25/25/15/15/20).
    It adds Amazon Bedrock and agents, post-quantum cryptography in KMS and data residency.
  - **Databricks Data Engineer Professional.** Exam guide of 9 October 2026, with nine sections (23/12/12/10/15/8/5/10/5).
    The Databricks web page still shows an older ten-section outline; the plan follows the newer PDF guide.
- Each plan has:
  - exam facts from the official guide
  - a **topic checklist** for every domain, with links to the guide sections to study
  - a **daily study plan** (6 or 8 weeks), with time shared out by domain weight, a weekly review and a final week of mocks and revision.
    The learner picks a start date, and today's task is highlighted.
  - an **exam-day checklist**
  - a **readiness indicator**: per domain, 40% from the checklist and 60% from the last practice score, weighted like the exam
- **Three new practice sets** of 20 original scenario questions each, spread across domains by weight. Quiz pages for practice sets
  with a plan have an optional **mock timer** (it counts down and warns; it never submits for you) and a link back to the plan.
- **My learning** lists each study plan with its readiness and the days done. The two Associate practice sets stay listed as before.
- Everything is unofficial, with a disclaimer on every page: original questions, no exam dumps and no claim of affiliation.
- Analytics events (names only): `cert-plan-start`, `cert-topic-done`, `cert-day-done`.
- Footer link: "Certification preparation".

### Changed: roadmaps match the site design system
- **Audit:** the roadmap pages used their own components: dotted pattern strips, a coloured band under the header,
  pill-shaped level labels, bordered boxes and sans-serif card titles. None of these appear on the homepage or the guides.
- **Roadmap cards** (roadmaps page, related roadmaps) now use the homepage guide card unchanged: solid colour strip, category label,
  serif title, technology chips and the "Explore roadmap" footer with the round arrow button. They add difficulty, topics,
  hours and weeks, plus a progress bar.
- **Category filters** on the roadmaps page: All, Data engineering, Architecture, Cloud, Databricks and Generative AI.
  All cards show without JavaScript.
- **Roadmap pages** use the homepage section heading (a "Stage 1 of 3" kicker and a serif heading) for each level.
  Boxes use the shared card surface (paper, `--radius`, `--shadow`), and buttons match `.btn-line`. The extra band under the header is gone.
  The vertical path, numbered stages, expandable topics, done, in-progress and upcoming states, Mark as done and Continue are unchanged.
- **No new colours, fonts or dependencies.** Only existing tokens are used. The homepage is unchanged.
- **Light and dark mode:** the site has a single cream theme and no theme switch (the owner chose not to add a dark theme),
  so there is nothing to keep in sync between pages.

### Changed: design
- **Roadmaps** have each roadmap's colour band (dotted pattern) and coloured levels (olive, gold and rust from the track palette).
  Topics are back on the original vertical timeline, now with a coloured dashed line, coloured numbered nodes and a colour strip on each topic card.
- **Top navigation** has a "Roadmaps" link first (highlighted on roadmap pages). Nav spacing is tightened between 1021 and 1599 px wide so nothing overflows.
- **Roadmap cards** on the roadmaps page are coloured cards in the guide-card style.
  The home page keeps its original "Pick your role" chips (the owner preferred them to cards).
- **Popular guides** on the home page slide sideways, with arrows, and now show 12 guides.
- **Challenge cards** use the same colour bands, with one colour per subject.

### Added
- **Learning roadmaps** (`/roadmaps/`), with 12 role-based paths: Junior Data Engineer, Data Engineer,
  Senior Data Engineer, Lead Data Engineer, Data Architect, Data Engineering Manager, AWS Solutions Architect,
  Cloud Architect, Databricks Data Engineer, Databricks Architect, Cloud Data Engineer and Generative AI Engineer.
  - Each roadmap has prerequisites, beginner, intermediate and advanced levels, and study-hour and week estimates.
  - Each topic links to existing guide sections, interview questions, exercises, production scenarios and knowledge checks.
    No content is duplicated.
  - Every link is checked at build time; a broken guide section or page fails the build.
  - The path is interactive: topics show as done, in progress or upcoming, and a learner can start a roadmap,
    mark topics as done and continue from the next topic. Topics are shared between roadmaps, so finishing one counts everywhere.
  - The pages are public, need no login and are fully crawlable. They have unique titles and descriptions,
    breadcrumbs, `ItemList` and `BreadcrumbList` structured data, and are listed in the sitemap.
  - A contextual MiResumeBuilder link appears on the roadmap pages.
  - The roadmaps are linked from the home page (hero button and a "Pick your role" section) and from the footer.
- **My learning dashboard**:
  - Study time: this week and today, with a last-7-days chart.
  - Recommended next topic, taken from the roadmap the learner started.
  - Daily (minutes) and weekly (items) study goals.
  - Roadmap progress.
  - Topics to revise: quiz topics scored under 60% on the last attempt.
  - Certification preparation readiness.
  - Personal study notes.
  - A list of completed topics.
  - It keeps the existing streak, continue learning, track progress, bookmarks, quizzes, exercises, SQL questions and recently viewed sections.
- **Quiz review**: quizzes save each topic's score and the answers chosen on the last attempt.
  "Review my last attempt" replays them without counting a new attempt.
- **Analytics events** (names only, nothing personal): `roadmap-start`, `roadmap-topic-done`, `roadmap-complete`,
  `goal-set` and `note-add`.

### Changed
- **The sign-in wall is removed.** Every guide is readable without an account, and sign-in stays optional.
  The guide structured data no longer marks content as paywalled.
  (`FREE_GUIDES = 0` in `tools/build_site.py`; the wall code is kept but switched off.)

### Earlier on main
- SEO fixes: a share image, `lang` set on the guide pages, unique topic page titles, a single canonical on the old index
  redirect, and a custom 404 page.

## Audit of the existing site (4 December 2026)

| Area | Status before this branch |
|---|---|
| Google indexing, sitemap, crawlable guides, SEO-friendly URLs | Done. The sitemap is regenerated on every build. Search Console is set up by the owner. |
| Structured data, breadcrumbs, canonical URLs, share previews | Done. |
| Quizzes, calculators, SQL and Python exercises in the browser | Done: 7 quizzes and practice sets, 10 SQL and 10 Python exercises, and a Spark sizing calculator. |
| Unofficial certification practice | Done for Databricks DE Associate and AWS Data Engineer Associate. |
| Traffic analytics | GoatCounter. It counts page views and event names only. |
| Progress tracking | Browser only (localStorage): visits, bookmarks, streak, quiz scores and solved exercises. |
| Sign-in | Clerk, in development mode (test keys). It was used only for the reading wall. |
| MiResumeBuilder integration | **Missing.** The brief lists it as done, but there was no link to miresumebuilder.com anywhere. It is now on the roadmap pages. |
| maitreemanna.com link | **Missing.** Not linked anywhere yet. |
| Dark theme, navy/blue colours | Not present. The owner chose to keep the cream and rust design. |
| Feedback, sharing buttons, daily challenge, interview centre filters | Not present. |

## Plan (in priority order)

1. **Roadmaps and dashboard.** Done on this branch and awaiting review.
2. **Engagement**: daily and weekly challenges, revision reminders and badges are done. Certification preparation (item 4) is done too.
   Original plan:
   - A daily tech challenge: a deterministic pick from a bank of original questions, the same for everyone each day, with no AI API.
   - Weekly challenges, milestones and badges.
   - Revision reminders shown inside the site.
3. **Interview preparation centre.** The guides already hold 294 interview questions. Build:
   - filters by technology, level, role and round
   - random practice and mock assessments
   - confidence ratings and readiness tracking
4. **Certification preparation.** Done for SAA-C03, SAP-C03 and Databricks DE Professional. Original plan: add AWS Solutions Architect Associate and Professional, and Databricks DE Professional
   (checked against the official exam guides; unofficial and original questions only), with daily study plans and readiness indicators.
5. **Traffic growth**:
   - Landing pages for the target searches (PySpark, Databricks, AWS and data architect interview questions,
     Spark optimisation and executor sizing).
   - Share buttons: LinkedIn, WhatsApp, copy link and native share.
   - Downloadable revision notes.
6. **Feedback.** Needs a decision: a free form service or GitHub issues. A static site cannot rate-limit on its own.
7. **QA pass** across all phases.

## Blockers and limitations
- **Cross-device sync** is deferred by the owner's decision. Progress lives in one browser. Syncing later through Clerk
  needs a Clerk production instance (DNS records on mitechshots.com).
- **Feedback with spam protection** needs a backend or a third-party form. GitHub Pages cannot accept submissions.
- **Admin growth dashboard**: GoatCounter's own dashboard already shows visitors, top pages, referrers and the named events.
  DAU and MAU, retention and session length can only be approximated without identifying users, which the brief rules out.
- **Data Engineering Manager content**: the site has little material on people management. That roadmap leans on architecture,
  delivery and behavioural content.

## Running-cost estimate

Assumptions per monthly active user: about 8 pages a month at roughly 0.3 MB each. 5% run a Python exercise
(the Pyodide engine is a 13 MB download, cached after the first run).

| Monthly active users | Bandwidth per month | Cost with the current stack |
|---|---|---|
| 5,000 | about 15 GB | Rs 0: GitHub Pages, GoatCounter and the Clerk free tier |
| 10,000 | about 30 GB | Rs 0 |
| 50,000 | about 150 GB | Rs 0 in fees, but above GitHub Pages' documented soft limit of 100 GB a month. Options then: put Cloudflare's free CDN in front (no fee, needs approval), or slim pages further. |

GoatCounter's free plan is meant for non-commercial use. Check its current limits before 50,000 users.
No paid service has been added.
