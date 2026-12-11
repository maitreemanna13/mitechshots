# Streaming reference: implementation tracker

Resume here in any future session. Branch: `feature/streaming-reference`, in the separate worktree
`C:\Users\Maitree Manna\mitechshots-streaming`. The main checkout belongs to the course agent.

## How to rebuild

```
python tools/page_streaming.py        # Kafka page: corrections, moves, managed sections (idempotent)
python tools/page_kinesis.py          # Kinesis page: corrections and managed sections (idempotent)
python tools/build_site.py .          # re-themes the pages and regenerates their static copies (about 3 minutes)
git checkout -- . ':!tools' ':!Streaming Kafka Kinesis Reference.html' ':!AWS Kinesis Reference.html'
```

Before committing, also restore `tools/content_dates.json`, `tools/og_cards.json` and `tools/og_hashes.json`,
and delete the untracked daily-tech-shot files the build created. Only the two pages, `tools/page_streaming.py`,
`tools/page_kinesis.py`, `tools/streaming/**`, `tools/streaming_code/**`, `CHANGELOG.md` and the approved
shared edits to `tools/build_site.py` and `tools/roadmaps.py` belong in this branch.

## Pages (split on 2026-12-11 at the owner's request)

- `Streaming Kafka Kinesis Reference.html`: Kafka and stream processing. The URL is unchanged; the title is now
  "Apache Kafka & Stream Processing". It keeps the Kinesis-vs-Kafka comparisons (`compare`, `offsets`,
  `scaling`, `monitoring`). Section `kinesis` is now a short "Moved" section that links to the new home, so old
  links to `#kinesis` and `#kinesis-code` still land somewhere useful.
- `AWS Kinesis Reference.html`: Kinesis Data Streams and Amazon Data Firehose. Brief sections 6–9 (Phases 5
  and 6) are built here by `tools/page_kinesis.py`.

## Status by section of the brief

Legend: Done · Partial · Not started. Counts are from the built page, not from plans.

| Brief section | Status | Where | Notes |
|---|---|---|---|
| 1 Scope and coordination | Done | separate worktree | No files of the other agent touched |
| 2 Research and references | Partial | SOURCES.md | Kafka, Kinesis and Firehose facts verified 10–11 Dec 2026; Spark, Delta, Iceberg and the Spark sink connectors on 11 Dec 2026. Flink and pricing are still to verify |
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
| 5 Flink and PyFlink | Not started | | Phase 4; link to `PyFlink Reference.html` |
| 6 Kinesis Data Streams | Partial | `AWS Kinesis Reference.html`: `streams`, `kinesis-boto3` | Moved to the Kinesis page on 2026-12-11. Shard read calls, record size, the three capacity modes and the Managed Flink history corrected there; boto3 basics static-checked. Deep dive is Phase 5 |
| 7 PySpark with Kinesis | Not started | | Phase 5 |
| 8 Flink with Kinesis, Managed Flink | Not started | | Phase 5 |
| 9 Amazon Data Firehose | Partial | `AWS Kinesis Reference.html`: `firehose`, `firehose-lambda` | Moved to the Kinesis page on 2026-12-11. The Lambda transform is now a tested example (3 unit tests) with Ok, Dropped and ProcessingFailed records. Deep dive is Phase 6 |
| 10 Comparisons | Not started | | Phase 7; existing `compare`, `kappa` kept |
| 11 Projects | Not started | | Phase 7 |
| 12 Production scenarios | Not started | | Phase 7 |
| 13 Capacity planning | Partial | `kafka-partitioning` | Kafka sizing done; Kinesis, Spark, Flink and cost are Phase 7 |
| 14 Practice and interview | Partial | | 60 practice questions (Kafka). Interview sections are Phase 8 |
| 15 UI | Partial | `build_site.py` GUIDE_JS | Difficulty badges, expandable answers, code status badges, doc links with dates and SVG diagrams. Contents filter added to the shared guide script (approved 2026-12-11; appears on guides with 12+ sections). Copy buttons already existed on every guide. The site has no dark mode |
| 16 Code quality | Ongoing | `tools/streaming/ui.py` | Python marked tested, local or static is compiled at build, static YAML is parsed; tested code runs with its unit tests at build; slow Spark examples are recorded by `spark_kafka/record.py` and the build fails if their code changed since recording |
| 17 Example repository | Partial | `tools/streaming_code/` | `kafka_semantics/`, `kafka_sizing/`, `cdc_apply/`, `schema_compat/`, `spark_kafka/` (processing, cdc_delta, multisink, record), `firehose_transform/` |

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

## Open decisions for the owner

1. **Page size.** Phases 3 to 8 will roughly triple the page. The proposal is supporting pages for projects,
   scenarios and interview questions, linked from this URL.
2. **Shared UI:** approved 2026-12-11. The contents filter has been added to the guide script in
   `build_site.py`. Copy buttons already existed.
3. **Description:** approved 2026-12-11 and updated in the `build_site.py` reference list.
4. **Docker or a local broker.** Docker's daemon does not respond. In Phase 3 a Kafka 3.9.1 broker (runs on
   Java 8) was downloaded to the scratchpad, but starting it as a long-running background process was not
   permitted in the session. With Docker running, or permission to run that broker, the Kafka-facing Spark code
   (Phase 3) and Flink code (Phase 4) could be executed end to end.
