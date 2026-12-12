# Streaming reference: implementation tracker

Resume here in any future session. The final report is `FINAL_REPORT.md`. Branch: `feature/streaming-reference`, in the separate worktree
`C:\Users\Maitree Manna\mitechshots-streaming`. The main checkout belongs to the course agent.

## How to rebuild

```
python tools/page_streaming.py        # Kafka page: corrections, moves, managed sections (idempotent)
python tools/page_kinesis.py          # Kinesis page: corrections and managed sections (idempotent)
python tools/page_pyflink.py          # PyFlink page: Flink-with-Kafka managed sections (idempotent)
python tools/page_streaming_arch.py   # Architecture, Troubleshooting and Interview pages. Run last: it counts the questions on the other pages
python tools/build_site.py .          # re-themes the pages and regenerates their static copies (about 3 minutes)
git checkout -- . ':!tools' ':!Streaming Kafka Kinesis Reference.html' ':!AWS Kinesis Reference.html'
```

Phase 5 adds three more example folders. `kinesis_client/` runs with its 11 unit tests at every build (no setup).
`spark_kinesis/` is recorded like `spark_kafka/`: `python tools/streaming_code/spark_kinesis/record.py` (local
PySpark 3.5.0). `flink_kinesis/` is recorded with the PyFlink venv like `flink_kafka/`, with two extra variables:
`FLINK_JARS` must point to a folder holding only the Kinesis-streams, Firehose and DynamoDB 5.1.0-1.20, Kafka
3.4.0-1.20 and OpenSearch 1.2.0-1.19 SQL jars (`check_plans.py`), and `FLINK_LEGACY_JAR` to
`flink-sql-connector-kinesis-5.1.0-1.20.jar` (`check_datastream_plan.py`). Never put the legacy jar in the
`FLINK_JARS` folder: both jars register a `kinesis` factory.

If any file in `tools/streaming_code/flink_kafka/` changes, re-record its outputs first (the build fails on a stale
hash): `FLINK_PYTHON=<venv python with apache-flink==1.20.6> FLINK_JARS=<;-separated connector jars> python
tools/streaming_code/flink_kafka/record.py`. The venv's `Scripts` folder must be first on PATH, because Flink starts
its Python workers with plain `python`.

Phase 6 example folders. `firehose_client/` and `firehose_transform/` run with their unit tests at every build.
`spark_firehose/` is recorded with `python record.py` (local PySpark 3.5.0 and Delta 3.2.0). `flink_firehose/` is
recorded with `FLINK_PYTHON` and `FLINK_JARS` as for `flink_kinesis/`. `firehose_config/` is recorded with
`PYTHONPATH=<folder with botocore 1.44+> python record.py`, because older service models lack the Iceberg destination.

Phase 7 example folders. `capacity/` and `project_fanout/` run with their unit tests at every build. `project_bank/`
and `project_cdc/` are recorded with `python record.py` (local PySpark 3.5.0, Delta 3.2.0). `project_fraud/`,
`project_aws/` and `project_iot/` are recorded with `FLINK_PYTHON` and `FLINK_JARS` (Kinesis and Firehose 5.1.0-1.20,
Kafka 3.4.0-1.20). Give all these paths in their short 8.3 form (`C:/Users/MAITRE~1/...`): a space in the path stops
the PyFlink Python worker with "Process died with exit code 0". `project_aws/stack.yaml` is checked with
`cfn-lint -t stack.yaml -r ap-south-1` (1.60.1).

After this branch is merged into `main`, run `build_site.py` once and commit its output. The track page, the sitemap
and the navigation link to the two new pages only after that run, because this branch does not commit those files.

Before committing, also restore `tools/content_dates.json`, `tools/og_cards.json` and `tools/og_hashes.json`,
and delete the untracked daily-tech-shot files the build created. Only the two pages, `tools/page_streaming.py`,
`tools/page_kinesis.py`, `tools/page_pyflink.py`, `PyFlink Reference.html`, `tools/streaming/**`, `tools/streaming_code/**`, `CHANGELOG.md` and the approved
shared edits to `tools/build_site.py` and `tools/roadmaps.py` belong in this branch.

## Pages (split on 2026-12-11 at the owner's request)

- `Streaming Kafka Kinesis Reference.html`: Kafka and stream processing. The URL is unchanged; the title is now
  "Apache Kafka & Stream Processing". It keeps the Kinesis-vs-Kafka comparisons (`compare`, `offsets`,
  `scaling`, `monitoring`). Section `kinesis` is now a short "Moved" section that links to the new home, so old
  links to `#kinesis` and `#kinesis-code` still land somewhere useful.
- `AWS Kinesis Reference.html`: Kinesis Data Streams and Amazon Data Firehose. Brief sections 6–9 (Phases 5
  and 6) are built here by `tools/page_kinesis.py`.
- `PyFlink Reference.html`: brief section 5 (Flink with Kafka, Phase 4), added on 2026-12-11 at the owner's
  request ("separate the flink in a new page"). Seven generated sections sit beside the page's 11 original
  sections, which are unchanged. The Kafka page has a short `flink` section that links to them.

- `Streaming Architecture Reference.html` and `Streaming Troubleshooting Reference.html`: brief sections 10, 11 and 13,
  and brief section 12 (Phase 7), added on 2026-12-12. Both are new pages, registered in `GUIDES` in `build_site.py`.

## Status by section of the brief

Legend: Done · Partial · Not started. Counts are from the built page, not from plans.

| Brief section | Status | Where | Notes |
|---|---|---|---|
| 1 Scope and coordination | Done | separate worktree | No files of the other agent touched |
| 2 Research and references | Partial | SOURCES.md | Kafka, Kinesis and Firehose facts verified 10–11 Dec 2026; Spark, Delta, Iceberg and the Spark sink connectors on 11 Dec 2026. Flink and Spark-vs-Flink facts on 11 Dec 2026. AWS prices for ap-south-1 from the Price List API on 12 Dec 2026 |
| 3.1 Kafka fundamentals | Done | `kafka-fundamentals` | 23 concepts with examples, 2 diagrams, compaction walkthrough, 15 questions |
| 3.2 Internals | Done | `kafka-internals` | Segments, indexes, page cache, zero-copy, request handling, HW/LEO/LSO, election, KRaft, ZooKeeper migration, 2 diagrams |
| 3.3 Producer | Done | `kafka-producer` | 12 settings with verified defaults, partitioning, idempotence, transactions, 1 diagram, 2 static-checked clients |
| 3.4 Consumer | Done | `kafka-consumer` | 17 settings with protocol applicability, rebalancing protocols, failure and replay, share groups note, 1 static-checked client |
| 3.5 Delivery semantics | Done | `kafka-semantics` | 5 failure timelines, tested simulation (5 unit tests) |
| 3.6 Partitioning and sizing | Done | `kafka-partitioning` | Key choice, hot keys, resizing, reassignment, formulas, tested calculator (4 unit tests) for all required workloads, with and without tiered storage |
| 3.7 Connect and CDC | Done | `kafka-connect`, `kafka-schemas`, `kafka-cdc`, `kafka-connect-practice` | Connect architecture, REST and offsets, errors and DLQ, SMTs, licensing; Schema Registry with tested compatibility checker; Debezium PostgreSQL and MySQL, S3, MongoDB and JDBC sinks (JSON-validated, not deployed); tested CDC applier |
| 3.8 Security and governance | Done | `kafka-security` | Auth options, secure client config, ACLs, MSK IAM (Java and Python), IAM policy, governance controls, 1 diagram |
| 3.9 Monitoring and tuning | Done | `kafka-monitoring`, `kafka-ops-practice` | Metrics with MBeans, MSK CloudWatch levels, Prometheus/Grafana, decision tree, tuning levers |
| 4 PySpark with Kafka | Done (no broker test) | `spark-kafka-setup`, `-read`, `-processing`, `-sinks`, `-cdc-delta`, `-multisink`, `-tuning`, `-practice` | Versions verified (Spark 4.1.4 chosen for connector support); Docker Compose, producer, shared module; all read variants; processing, CDC to Delta (SCD1 + SCD2) and multi-sink logic run on local Spark 3.5.0 + Delta 3.2.0 with a file source in place of Kafka (recorded output, hash-checked); 12 destination pipelines static-checked; tuning; 15 questions. Kafka source and sink code not run against a broker |
| 5 Flink and PyFlink | Done (no broker test) | `PyFlink Reference.html`: `flink-architecture`, `-setup`, `-kafka`, `-sinks`, `-use-cases`, `flink-vs-spark`, `flink-practice` | Flink 1.20.6 LTS chosen (only line with Kafka, JDBC, MongoDB, Kinesis and Firehose connectors on Maven Central). DataStream pipeline, use cases and SQL windows run on a local PyFlink mini cluster (recorded, hash-checked); job graph and 8 sink DDLs plan-checked with the real connector jars (S3 Parquet plan failed locally for lack of Hadoop classes, documented); OpenSearch has no 1.20 connector, alternatives given; Spark vs Flink (16 dimensions); 15 questions. Kafka I/O not run against a broker |
| 6 Kinesis Data Streams | Done (fake Kinesis, no AWS) | `AWS Kinesis Reference.html`: `streams`, `kinesis-fundamentals`, `kinesis-boto3`, `kinesis-producers`, `kinesis-consumers` | Limits and quotas re-verified 11 Dec 2026 (27-row concept table, capacity modes, keys, iterators, KCL leases, Lambda ESM parameters, EFO). Producer (batching, partial-failure retry, full-jitter backoff) and consumer (iterators, expiry, checkpoints, resharding parent-first, dedup) tested against an in-memory fake Kinesis with 11 unit tests; create-stream lab, VPC endpoint policy and Lambda handler static-checked; boto3 polling marked educational only |
| 7 PySpark with Kinesis | Done (no AWS) | `spark-kinesis` | Platform matrix for EMR (awslabs connector), Glue, Databricks and open-source Spark (14 aspects); reader per platform; IAM; processing, dedup and restart-from-checkpoint run on local Spark 3.5.0 with connector-shaped rows (recorded); 10 pipelines static-checked; Kafka offsets vs sequence numbers |
| 8 Flink with Kinesis, Managed Flink | Done (no AWS) | `flink-kinesis`, `managed-flink`, `kinesis-practice` | Connector matrix; SQL source, dedup and window run locally (recorded); 7 sink pipelines plan-checked with real jars; legacy DataStream job plan-checked; Java source illustrative; EFO known issues. Managed Flink: architecture, runtimes, Python packaging, properties, IAM (trust + permissions, VPC), create-application JSON, CLI deploy, checkpoints and snapshots, scaling and KPUs, metrics, cost example, 9-step guide. 15 practice questions |
| 9 Amazon Data Firehose | Done (no AWS) | `AWS Kinesis Reference.html`: `firehose`, `firehose-architecture`, `-destinations`, `-producers`, `-lambda`, `-spark`, `-flink`, `-readers`, `-practice` | Producer tested against an in-memory fake (13 unit tests); Lambda transform tested (9 unit tests); 7 CreateDeliveryStream requests checked against the botocore 1.44.23 service model; PySpark foreachBatch writer (failure, restart, duplicates) and S3 reader (Bronze, Silver) run on local Spark and recorded; PyFlink job plan-checked with the real connector jars; Auto Loader, EMR job, alarms and IAM policies static-checked; 12 practice questions |
| 10 Comparisons | Done | `Streaming Architecture Reference.html`: `choose`, `compare-brokers`, `compare-messaging`, `compare-delivery`, `compare-engines`, `compare-guarantees` | All 14 matrices, each with 14 dimensions and selection criteria |
| 11 Projects | Done (no AWS, no broker) | `Streaming Architecture Reference.html`: `project-bank`, `-fraud`, `-aws`, `-cdc`, `-fanout`, `-iot` | Banking and CDC run on local Spark; fraud, AWS-native and IoT run on a local Flink cluster with in-memory or file sources, and their production jobs are plan-checked; fan-out logic is unit-tested, its Spark job is static-checked; CloudFormation template is lint-checked, not deployed |
| 12 Production scenarios | Done | `Streaming Troubleshooting Reference.html` | All 35, with every field of the brief, labelled as simulated; index table by symptom; disaster-recovery pattern table |
| 13 Capacity planning | Done | `Streaming Architecture Reference.html`: `capacity`, `capacity-results`; `kafka-partitioning` | Tested planner (9 unit tests) for six workloads: brokers, partitions, shards, executors, KPUs, state, storage and monthly cost in ap-south-1; 5 exercises |
| 14 Practice and interview | Done | `Streaming Interview Reference.html`; practice sections on each page | 217 practice questions and exercises over the six pages, 4/4/4/3 by level in every full set; 60 interview questions for six roles with a short answer and an expandable detail; 6 coding exercises with tested solutions |
| 15 UI | Partial | `build_site.py` GUIDE_JS | Difficulty badges, expandable answers, code status badges, doc links with dates and SVG diagrams. Contents filter added to the shared guide script (approved 2026-12-11; appears on guides with 12+ sections). Copy buttons already existed on every guide. The site has no dark mode. Phase 8 added the learning map of the 16 parts and the quick revision. Added to all guides on 2026-12-12 with the owner's approval (`tools/guide_ui.py`, test: `node tools/test_guide_ui.mjs`): syntax colours, chapters with subsections in the contents, filter by level, show all answers. Not built: light/dark mode, which needs a site-wide project |
| 16 Code quality | Ongoing | `tools/streaming/ui.py` (labels `local-spark-kinesis` and `local-flink-kinesis` added in Phase 5; `local-spark-firehose`, `recorded` and `schema` in Phase 6) | Python marked tested, local or static is compiled at build, static YAML is parsed; tested code runs with its unit tests at build; slow Spark examples are recorded by `spark_kafka/record.py` and the build fails if their code changed since recording |
| 17 Example repository | Done | `tools/streaming_code/`; download built by `tools/streaming/bundle.py` | `kafka_semantics/`, `kafka_sizing/`, `cdc_apply/`, `schema_compat/`, `spark_kafka/` (processing, cdc_delta, multisink, record), `firehose_client/`, `firehose_transform/`, `firehose_config/`, `spark_firehose/`, `flink_firehose/`, `flink_kafka/` (pipeline, job, SQL, use cases, plan checks, record), `kinesis_client/` (fake Kinesis, producer, consumer, tests), `spark_kinesis/` (decode, local run, record), `flink_kinesis/` (SQL pipelines, local run, plan checks, DataStream job, record) |

## Content counts (Phase 1, from the built page on 2026-12-11)

- **Generated sections:** 7. The page has 24 sections in total, and all 17 originals are kept.
- **Corrections to existing sections:** 6 items (11 text edits).
- **SVG diagrams:** 5.
- **Practice questions:** 30 (8 beginner, 8 intermediate, 8 advanced, 6 architect).
- **Code blocks:** 17 (2 tested, 3 static-checked, 12 illustrative).
- **Unit tests:** 9, all passing.
- **Failure timelines:** 5.
- **Configuration settings documented:** 29 (12 producer, 17 consumer).
- **Documentation link blocks:** 6. All links checked and returning 200 on 2026-12-11.
- **Size:** about 11,000 words in generated sections; the page is about 14,100 words. The HTML file is 685 KB,
  up from 323 KB.

## Content counts (Phase 2, from the built page on 2026-12-11)

| | Phase 1 | Phase 2 | Total |
|---|---|---|---|
| Generated sections | 7 | 7 | 14 (31 on the page) |
| SVG diagrams | 5 | 2 | 7 |
| Practice questions | 30 | 30 | 60 |
| Tested code blocks (with unit tests) | 2 (9 tests) | 2 (8 tests) | 4 (17 tests) |
| Static-checked code blocks | 3 | 7 | 10 |
| Illustrative code blocks | 12 | 12 | 24 |
| Documentation link blocks | 6 | 5 | 11 |

- **Words:** about 18,400 in generated sections and 21,800 on the page.
- **HTML file:** 949 KB.

## Content counts (Phase 3, from the built page on 2026-12-11)

| | Phases 1–2 | Phase 3 | Total |
|---|---|---|---|
| Generated sections | 14 | 8 | 22 (39 on the page) |
| SVG diagrams | 7 | 12 | 19 |
| Practice questions | 60 | 15 | 75 |
| Tested code blocks (run at build, with unit tests) | 4 (17 tests) | 0 | 4 |
| Tested locally (recorded Spark output, hash-checked) | 0 | 3 | 3 |
| Static-checked code blocks | 10 | 22 | 32 |
| Illustrative code blocks | 24 | 6 | 30 |
| Documentation link blocks | 11 | 7 | 18 |

- Words: about 13,000 in the Phase 3 sections and 38,600 on the page.
- HTML file: 1,397 KB, up from 949 KB. This is close to the 1.5 MB point where the plan moves later groups
  to supporting pages (decision 1).
- Links: all 31 new documentation links returned 200 on 2026-12-11.

## Content counts (page split, from the built pages on 2026-12-11)

| | Kafka page | Kinesis page |
|---|---|---|
| Sections | 38 (23 generated) | 7 (2 generated) |
| Practice questions | 75 | 0 (the page's own interview list is unchanged) |
| Tested code blocks | 4 | 1 (Firehose Lambda, 3 unit tests) |
| Tested locally | 3 | 0 |
| Static-checked code blocks | 32 | 1 (boto3 basics) |
| Illustrative code blocks | 30 | 0 |
| Documentation link blocks | 18 | 2 |
| Words | about 38,200 | about 5,100 |
| HTML file | 1,385 KB (was 1,397 KB) | 285 KB (was 264 KB) |

## Content counts (Phase 4, from the built pages on 2026-12-11)

Counted in the seven generated Flink sections of `PyFlink Reference.html`.

| | Phase 4 |
|---|---|
| Generated sections | 7 (the page now has 18; all 11 originals kept) |
| Code blocks | 35: 3 tested locally (PyFlink 1.20.6 mini cluster, recorded), 22 plan-checked, 7 static-checked, 3 illustrative |
| Recorded outputs | 5 (`processing_local`, `usecases_local`, `sql_local`, `check_plans`, `check_job_plan`) |
| SVG diagrams | 12 |
| Tables | 22 |
| Practice questions | 15 (4 beginner, 4 intermediate, 4 advanced, 3 architect) |
| Documentation link blocks | 6; 36 distinct links, all returned 200 on 2026-12-11 |
| Words | about 9,900 in the new sections; about 11,900 on the page |
| HTML file | 684 KB, up from 299 KB |

The Kafka page gained the `flink` pointer section: 39 sections (24 generated), 1,422 KB.
SEO audit: 6 problems, the same pre-existing SQL question titles as before.

## Content counts (Phase 5, from the built page on 2026-12-11)

Counted in the seven new generated sections of `AWS Kinesis Reference.html` (`kinesis-fundamentals`,
`kinesis-producers`, `kinesis-consumers`, `spark-kinesis`, `flink-kinesis`, `managed-flink`, `kinesis-practice`).

| | Phase 5 |
|---|---|
| Generated sections | 7 new (the page now has 14 sections, 9 of them generated) |
| Code blocks | 38: 2 tested at build (fake Kinesis, 11 unit tests), 3 tested locally (Spark 3.5.0 and PyFlink 1.20.6, recorded), 5 plan-checked, 24 static-checked, 4 illustrative |
| Recorded outputs | 4 (`processing_local`, `sql_local`, `check_plans`, `check_datastream_plan`) plus 2 outputs produced at build |
| SVG diagrams | 3 |
| Tables | 19 |
| Practice questions | 15 (4 beginner, 5 intermediate, 4 advanced, 2 architect) |
| Documentation link blocks | 6; 75 distinct links, all returned 200 on 2026-12-11; internal anchors all resolve |
| Words | about 13,400 in the new sections; about 15,100 on the page |
| HTML file | 757 KB, up from 292 KB |

Screenshots at 1280 and 390 px: no horizontal overflow; all 14 sections present.
SEO audit: 6 problems, the same pre-existing SQL question titles as before.

## Open decisions for the owner

1. **Page size.** Phases 3 to 8 will roughly triple the page. The proposal is supporting pages for projects,
   scenarios and interview questions, linked from this URL.
2. **Shared UI:** approved 2026-12-11. The contents filter has been added to the guide script in
   `build_site.py`. Copy buttons already existed.
3. **Description:** approved 2026-12-11 and updated in the `build_site.py` reference list.
4. **Docker or a local broker.** Docker's daemon does not respond. In Phase 3 a Kafka 3.9.1 broker (runs on
   Java 8) was downloaded to the scratchpad, but starting it as a long-running background process was not
   permitted in the session. With Docker running, or permission to run that broker, the Kafka-facing Spark code
   (Phase 3) and Flink code (Phase 4) could be executed end to end. Phase 4 also needs the PyFlink venv, which
   currently lives in the session scratchpad and is not durable.
5. **AWS account.** Phase 5 code that talks to AWS (streams, EMR, Glue, Databricks, Managed Flink) was
   static- or plan-checked only. Running it needs an AWS account and creates paid resources, so it waits for
   the owner's approval.

## Content counts (Phase 6, from the built page on 2026-12-12)

| | Phase 6 sections |
|---|---|
| Generated sections | 8: 7 new, and `firehose-lambda` rewritten (21 sections on the page, was 14) |
| SVG diagrams | 2 |
| Tables | 13 |
| Practice questions | 12 (3 beginner, 4 intermediate, 4 advanced, 1 architect) |
| Tested code blocks | 3 (producer 13 unit tests, Lambda 9 unit tests, configuration checker) |
| Tested locally (recorded, hash-checked) | 3 (Spark writer, Spark run, Spark reader) |
| Plan-checked code blocks | 1 (PyFlink job) |
| Schema-checked configurations | 7 |
| Static-checked code blocks | 7 |
| Documentation links | 41, all returned 200 on 2026-12-12 |

- Words: about 10,300 in the Phase 6 sections (code included) and 25,100 on the page.
- HTML file: 1,044 KB, up from 757 KB.
- Checks: no missing internal anchors, no horizontal page overflow at 1280 px and 390 px, SEO audit unchanged (6 known problems).
- Fixed in this phase: the Phase 5 Spark-to-DynamoDB example did not catch `ConditionalCheckFailedException`.

## Content counts (Phase 7, from the built pages on 2026-12-12)

| | Architecture page | Troubleshooting page |
|---|---|---|
| Sections | 14 | 10 |
| Main content | 14 comparison matrices, 6 projects, 6 sized workloads | 35 scenarios, 1 disaster-recovery table |
| Code blocks | 24: 4 tested at build, 9 tested locally, 3 plan-checked, 1 lint-checked, 4 static-checked, 3 illustrative | 51: 19 static-checked, 32 illustrative |
| SVG diagrams | 8 | 0 |
| Tables | 46 | 2 |
| Exercises | 5 | an interview-ready answer in each scenario |
| Distinct external links | 52 | 29 |
| Words (code included) | about 24,100 | about 17,700 |
| HTML file | 989 KB | 683 KB |

- Unit tests: 19 (planner 9, alert application 2, fan-out 4, IoT partitioning 4), all passing.
- Links: all pages behind the 265 distinct external links of the five streaming pages returned 200 on 2026-12-12.
  The `kafka.apache.org/documentation/#...` fragments could not be checked, because that page loads with a script.
- Internal links and anchors across the five pages all resolve. SEO audit: 0 broken links, 0 orphans, the same 6
  known SQL question titles. No horizontal page overflow at 1280 px and 390 px.
- A review of the numbers in all 35 scenarios corrected nine of them (1, 2, 5, 12, 14, 16, 25, 26, 27).
- Two bugs found by running the projects: the banking totals added different currencies, and a very late reading
  could mark a silent IoT device as online. Both are fixed and covered by the recorded runs.

## Content counts (Phase 8, from the built pages on 2026-12-12)

| | Added in Phase 8 | Total on the six pages |
|---|---|---|
| Practice questions | 89 | 211 |
| Coding exercises with tested solutions | 6 | 6 |
| Interview questions (six roles, ten each) | 60 | 60 |
| Revision cards | 11, and a table of numbers | 11 |

- Practice questions by page: Kafka 75, Kinesis 61, PyFlink 15, Architecture 5, Interview 55.
- `Streaming Interview Reference.html`: 13 sections, 640 KB. `AWS Kinesis Reference.html`: 23 sections, 1,142 KB.
- Unit tests: 10 for the coding exercises, all passing. They need only Python.
- Links: the five new external links returned 200. The `#configuration` part of the Kafka documentation link could not
  be checked, because that page loads with a script. All internal links and anchors resolve.
- Copy buttons measured on four pages (214 code blocks, 12 of them in closed sections): all in the right place.
- No horizontal page overflow at 1280 px and 390 px. SEO audit unchanged (6 known problems).
- The answers were written from the facts in SOURCES.md. Nothing ran on AWS, a Kafka broker or MongoDB.
