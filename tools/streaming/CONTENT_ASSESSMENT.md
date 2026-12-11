# Streaming Kafka Kinesis Reference: assessment and gap analysis

Page: `Streaming Kafka Kinesis Reference.html`
URL: https://mitechshots.com/Streaming%20Kafka%20Kinesis%20Reference.html
Assessed on 2026-12-10 against the version on `origin/main` at 442f518.

## How the page is built

- **Bundled reference page.** The visible content is the JSON template inside
  `<script type="__bundler/template">`, inside `<doc-page>`.
- **Build output.** `tools/build_site.py` re-themes the template into the guide palette. It also regenerates:
  - the static SEO copy (`<article id="mt-static">`);
  - the read-time line;
  - the head metadata.
- **Content edits.** These go through a generator, as for the other reference pages
  (see `tools/page_databricks_adv.py`, `tools/docmerge.py`). The generator for this page is
  `tools/page_streaming.py`, with content in `tools/streaming/*.py`.
- **Light and dark mode.** The site has no dark mode. Guide pages are light-only, so this work adds none,
  because it would be a site-wide change.

## Existing content (before this work)

| # | id | Section | Assessment |
|---|---|---|---|
| 1 | concepts | Streaming Concepts | One paragraph. Correct, but too thin |
| 2 | kinesis | Amazon Kinesis | **Outdated names:** "Kinesis Data Firehose" (now Amazon Data Firehose) and "Kinesis Data Analytics" (SQL apps discontinued; Flink apps are now Managed Service for Apache Flink). The shard limits are still right, but the section has nothing on record size, capacity modes or EFO |
| 3 | kinesis-code | Kinesis with boto3 | Educational code: no partial-failure handling on PutRecords, a single GetRecords call, and no continuation through NextShardIterator. Must be labelled as not production grade |
| 4 | kafka | Apache Kafka | Correct but brief. "Mirroring HDFS's replication concept" is a loose analogy, because Kafka replication is leader-based and log-based |
| 5 | kafka-code | Kafka with Python | Uses kafka-python with no error handling or delivery callbacks. The consumer is never closed |
| 6 | compare | Kinesis vs Kafka | Correct. Only 4 rows |
| 7 | offsets | Offsets & Delivery Guarantees | Mostly correct. "Exactly-once requires pairing at-least-once with an idempotent write" describes effectively-once at the sink and doesn't mention Kafka transactions. The sample commits synchronously after every message (slow) |
| 8 | scaling | Resharding & Rebalancing | Correct. Doesn't cover cooperative rebalancing, static membership or the KIP-848 consumer protocol |
| 9 | firehose-ksqldb | Firehose Transforms & ksqlDB | The Lambda sets `processed_at` to the Lambda request id, which isn't a timestamp. There's no `Dropped` or `ProcessingFailed` handling. The section doesn't say ksqlDB is under the Confluent Community License |
| 10 | monitoring | Monitoring & Lag | Correct (IteratorAgeMilliseconds, WriteProvisionedThroughputExceeded). Thin |
| 11 | nifi | Apache NiFi | Good. Keep |
| 12 | kafka-vs-nifi | Kafka or NiFi as a Spark source | Good. Keep |
| 13 | kafka-cli | Kafka CLI & Web UIs | Good. Keep |
| 14 | lambda | Lambda architecture: Flink + Databricks | Good. Keep |
| 15 | kappa | Kappa vs Lambda | Good. Keep |
| 16 | watermarks | Watermarks in Flink & Spark | Good, accurate. Keep |
| 17 | kafka-engineer | The Kafka Data Engineer Role | Good. Keep |

Size before this work: 17 sections, about 2,900 words, 8 code blocks.
The page had no diagrams beyond ASCII sketches, no practice questions and no documentation links.

## Inaccurate or outdated items (corrected in Phase 1)

1. **Section 2: "Kinesis Data Firehose".** The service is now **Amazon Data Firehose** (formerly Amazon
   Kinesis Data Firehose).
2. **Section 2: "Kinesis Data Analytics: SQL or Apache Flink applications".**
   - SQL applications are discontinued: no new applications from 15 Oct 2025, deletion from 27 Jan 2026.
   - Flink applications are **Amazon Managed Service for Apache Flink**.
3. **Section 2: shard description.** It omits the 1 MB default record size, which can be raised to 10 MiB.
   It also omits the three capacity modes. Clarified.
4. **Section 9: the Lambda transform.** It wrote the request id into a field named `processed_at`.
   The field is now a real UTC timestamp, and there is a note on `Dropped` and `ProcessingFailed`.
   The full transformation is Phase 6.
5. **Section 9: ksqlDB.** Added that ksqlDB is source-available under the Confluent Community License,
   not Apache 2.0.
6. **Section 7: "exactly-once".** Changed to separate Kafka-internal exactly-once (idempotent producer plus
   transactions plus read_committed) from end-to-end effectively-once into external systems
   (idempotent sinks).

## Gap analysis against the brief

The status of each section of the brief is tracked in `TRACKER.md`. Summary of the gaps:

- **Kafka fundamentals (3.1):** about 25 concepts with no worked examples. Brief, prefaced with a full
  vocabulary.
- **Kafka internals (3.2):** missing entirely, including:
  - segments, indexes and page cache;
  - zero-copy;
  - HW, LEO and LSO;
  - KRaft and ZooKeeper migration.
- **Producer (3.3) and consumer (3.4):** no configuration tables and no verified defaults. Nothing on:
  - idempotence or transactions;
  - KIP-848, static membership or cooperative rebalancing.
- **Delivery semantics (3.5):** no failure timelines.
- **Partitioning and sizing (3.6):** missing.
- **Kafka Connect and CDC (3.7), security (3.8), monitoring and tuning (3.9):** missing or one line.
- **PySpark Structured Streaming with Kafka (4.x):** only a one-line mention.
- **Flink and PyFlink (5.x):** covered only through watermarks. There is a separate `PyFlink Reference.html`
  that later phases link to rather than duplicate.
- **Kinesis (6, 7, 8):** basic only. Partly covered by `AWS Kinesis Reference.html`, which will be linked.
- **Firehose (9):** a single Lambda example.
- **Comparisons (10):** one 4-row table.
- **Projects (11), troubleshooting scenarios (12), capacity planning (13):** missing.
- **Practice and interview questions (14):** none on the page.
  `tools/quizbank_streaming.py` feeds the site's quiz centre separately.
- **UI (15):**
  - The page already has a contents box, a site header and a sticky nav from the build.
  - Missing: a searchable TOC, difficulty badges, copy buttons and expandable solutions.
  - The site has no dark mode.

## Related pages (link, don't duplicate)

`AWS Kinesis Reference.html`, `AWS MSK Reference.html`, `PyFlink Reference.html`,
`Spark Databricks Reference.html`, `Delta Lake Reference.html`, `Apache Iceberg Reference.html`,
`MongoDB Reference.html`, `Data Architecture Patterns Reference.html`, `Incremental Load Reference.html`.
