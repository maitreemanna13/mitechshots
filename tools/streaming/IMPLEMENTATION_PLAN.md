# Implementation plan: Streaming Kafka Kinesis Reference

## Rules for this work

- Work in the separate worktree `mitechshots-streaming` on branch `feature/streaming-reference`. Another
  agent works on the course in the main checkout, so this work never touches its files.
- Change only:
  - `Streaming Kafka Kinesis Reference.html`;
  - `tools/page_streaming.py`;
  - `tools/streaming/**`;
  - `tools/streaming_code/**`.
- Report any shared change before making it: `build_site.py`, `site_nav.py`, shared CSS and JS, and the
  page description in the `build_site.py` reference list.
- Keep every existing section, id and URL. New sections are inserted, and the numbering is regenerated.
- Keep the head metadata, analytics, canonical URL and share card unchanged. The build regenerates them.
- Mark code as:
  - **tested:** it ran at build time or under `tools/streaming_code/test_*.py`, and its output is shown;
  - **static-checked:** it compiles and imports, but needs a broker or cloud;
  - **illustrative:** a sketch.
- Create no AWS resources and introduce no paid services.
- Every version-specific number comes from `SOURCES.md`.
- No deployment without approval.

## Generator

`python tools/page_streaming.py` does three things:

1. Loads the page's bundled template.
2. Applies the corrections in `tools/streaming/corrections.py`. These are exact replacements, asserted, and
   safe to rerun.
3. Inserts or replaces each managed section (`tools/streaming/sec_*.py`) at a fixed anchor, then renumbers
   the h2 headings and the contents box.

Then `python tools/build_site.py .` re-themes the page and regenerates the static copy. Commit only this
page's HTML. The daily build regenerates everything else.

## Target structure (16 groups from the brief)

The existing sections are kept and placed in these groups:

1. **Kafka fundamentals:** concepts (existing 1, 4), the fundamentals walkthrough, and Kafka with Python
   (existing 5).
2. **Advanced Kafka:**
   - internals;
   - producer;
   - consumer;
   - delivery semantics (with existing 7);
   - partitioning and sizing (with existing 8);
   - security;
   - monitoring (with existing 10);
   - CLI (existing 13).
3. **Kafka Connect and CDC:** Connect, Schema Registry, Debezium, plus NiFi (existing 11, 12).
4. **Kafka with PySpark:** setup, reading, processing, 12 destinations, CDC to Delta, multi-sink, tuning.
5. **Kafka with Flink:** architecture, setup, sources and sinks, SQL, advanced use cases, and Spark versus
   Flink. Existing 16 stays, with links to the PyFlink page. Built on `PyFlink Reference.html` instead
   (owner's request, 2026-12-11).
6. **Kinesis Data Streams:** existing 2 and 3 plus a deep dive.
7. **Kinesis with PySpark.**
8. **Kinesis with Flink, plus Managed Flink.**
9. **Amazon Data Firehose:** existing 9 plus a deep dive.
10. **Architecture comparisons:** existing 6, 14 comparisons, plus Lambda and Kappa (existing 14, 15).
11. **End-to-end projects:** six projects.
12. **Production troubleshooting:** 35 scenarios.
13. **Capacity planning.**
14. **Interview questions:** six roles, plus existing 17.
15. **Practice questions:** after each chapter, collected here.
16. **Quick revision.**

If the page grows past about 1.5 MB of template, the later groups (projects, scenarios, interview
questions) move to supporting pages linked from this URL. The URL stays the entry point.

## Phases

| Phase | Scope | Status |
|---|---|---|
| 0 | Assessment, gap analysis, plan, tracker, verified facts | Done 2026-12-10 |
| 1 | Kafka fundamentals and internals (3.1–3.6), corrections to existing sections, 30 practice questions, tested simulations and sizing calculator | Done 2026-12-10 (awaiting review) |
| 2 | Kafka Connect, CDC, Schema Registry, security, monitoring (3.7–3.9), contents filter | Done 2026-12-11 (awaiting review) |
| 3 | PySpark with Kafka (4.1–4.7) | Done 2026-12-11 (awaiting review). Logic tested on local Spark with a file source; Kafka I/O static-checked (no broker) |
| 3a | Page split: Kafka on this URL, Kinesis and Firehose on `AWS Kinesis Reference.html` | Done 2026-12-11 (awaiting review) |
| 4 | Flink and PyFlink (5.x), on `PyFlink Reference.html` | Done 2026-12-11 (awaiting review). Logic run on a local PyFlink 1.20.6 mini cluster (Java 8 worked); connectors plan-checked with real jars; Kafka I/O not run (no broker) |
| 5 | Kinesis Data Streams plus Spark and Flink (6–8), on `AWS Kinesis Reference.html` | Done 2026-12-11 (awaiting review). Producer and consumer tested against an in-memory fake Kinesis; Spark processing and Flink SQL run locally and recorded; Flink connectors plan-checked with real jars; nothing run against AWS |
| 6 | Amazon Data Firehose (9), on `AWS Kinesis Reference.html` | Done 2026-12-12 (awaiting review). Producer and Lambda unit-tested; destination configurations checked against the AWS service model; Spark writer and reader run locally and recorded; Flink job plan-checked; nothing run against AWS |
| 7 | Comparisons, projects, scenarios, capacity planning (10–13), on two new pages: `Streaming Architecture Reference.html` and `Streaming Troubleshooting Reference.html` | Done 2026-12-12 (awaiting review). Projects run locally, plan-checked or unit-tested; template lint-checked; nothing run against AWS, a Kafka broker or MongoDB |
| 8 | Interview and practice questions, UI (14–15), on `Streaming Interview Reference.html` and the Kinesis page | Done 2026-12-12 (awaiting review), without light/dark mode, which is a separate site-wide project |
| 9 | Validation, performance, SEO review | Mostly done 2026-12-12, see `FINAL_REPORT.md`. Open: load speed, accessibility scan, one date |

## Local validation environment (found 2026-12-10)

- Python 3.10.11, PySpark 3.5.0, confluent-kafka 2.15.1.
- Java 1.8. Kafka 4.x brokers need Java 17, so no local broker is possible without Docker.
- Docker 28.1.1 is installed, but the daemon was not responding. Phases 3 and 4 need Docker Desktop
  running, or the broker examples stay static-checked.
