# Streaming reference: implementation tracker

Resume here in any future session. Branch: `feature/streaming-reference`, in the separate worktree
`C:\Users\Maitree Manna\mitechshots-streaming`. The main checkout belongs to the course agent.

## How to rebuild

```
python tools/page_streaming.py        # applies corrections, regenerates managed sections (idempotent)
python tools/build_site.py .          # re-themes the page and regenerates its static copy (about 3 minutes)
git checkout -- . ':!tools' ':!Streaming Kafka Kinesis Reference.html'   # drop the build's unrelated churn
```

Before committing, also restore `tools/content_dates.json`, `tools/og_cards.json` and `tools/og_hashes.json`,
and delete the untracked daily-tech-shot files the build created. Only the page, `tools/page_streaming.py`,
`tools/streaming/**`, `tools/streaming_code/**` and `CHANGELOG.md` belong in this branch.

## Status by section of the brief

Legend: Done · Partial · Not started. Counts are from the built page, not from plans.

| Brief section | Status | Where | Notes |
|---|---|---|---|
| 1 Scope and coordination | Done | separate worktree | No files of the other agent touched |
| 2 Research and references | Partial | SOURCES.md | Kafka, Kinesis and Firehose facts verified 10–11 Dec 2026. Spark, Flink, connectors and pricing are still to verify |
| 3.1 Kafka fundamentals | Done | `kafka-fundamentals` | 23 concepts with examples, 2 diagrams, compaction walkthrough, 15 questions |
| 3.2 Internals | Done | `kafka-internals` | Segments, indexes, page cache, zero-copy, request handling, HW/LEO/LSO, election, KRaft, ZooKeeper migration, 2 diagrams |
| 3.3 Producer | Done | `kafka-producer` | 12 settings with verified defaults, partitioning, idempotence, transactions, 1 diagram, 2 static-checked clients |
| 3.4 Consumer | Done | `kafka-consumer` | 17 settings with protocol applicability, rebalancing protocols, failure and replay, share groups note, 1 static-checked client |
| 3.5 Delivery semantics | Done | `kafka-semantics` | 5 failure timelines, tested simulation (5 unit tests) |
| 3.6 Partitioning and sizing | Done | `kafka-partitioning` | Key choice, hot keys, resizing, reassignment, formulas, tested calculator (4 unit tests) for all required workloads, with and without tiered storage |
| 3.7 Connect and CDC | Not started | | Phase 2 |
| 3.8 Security and governance | Not started | | Phase 2 |
| 3.9 Monitoring and tuning | Not started | | Phase 2; existing section `monitoring` kept |
| 4 PySpark with Kafka | Not started | | Phase 3; needs Docker running |
| 5 Flink and PyFlink | Not started | | Phase 4; link to `PyFlink Reference.html` |
| 6 Kinesis Data Streams | Partial | `kinesis` corrected | Names, limits and modes corrected; deep dive is Phase 5 |
| 7 PySpark with Kinesis | Not started | | Phase 5 |
| 8 Flink with Kinesis, Managed Flink | Not started | | Phase 5 |
| 9 Amazon Data Firehose | Partial | `firehose-ksqldb` corrected | Name and Lambda corrected; deep dive is Phase 6 |
| 10 Comparisons | Not started | | Phase 7; existing `compare`, `kappa` kept |
| 11 Projects | Not started | | Phase 7 |
| 12 Production scenarios | Not started | | Phase 7 |
| 13 Capacity planning | Partial | `kafka-partitioning` | Kafka sizing done; Kinesis, Spark, Flink and cost are Phase 7 |
| 14 Practice and interview | Partial | | 30 practice questions (Kafka). Interview sections are Phase 8 |
| 15 UI | Partial | | Difficulty badges, expandable answers, code status badges, doc links with dates and SVG diagrams added. The sticky contents sidebar already exists. Searchable TOC and copy buttons need shared JS, so report before Phase 8. The site has no dark mode |
| 16 Code quality | Ongoing | `tools/streaming/ui.py` | Python marked tested or static is compiled at build; tested code runs with its unit tests at build |
| 17 Example repository | Partial | `tools/streaming_code/` | `kafka_semantics/`, `kafka_sizing/` |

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

## Open decisions for the owner

1. **Page size.** Phases 3 to 8 will roughly triple the page. The proposal is supporting pages for projects,
   scenarios and interview questions, linked from this URL.
2. **Shared UI.** A searchable contents box and copy-code buttons need changes to the shared guide JS and CSS
   in `build_site.py`. These need approval because they affect every guide page.
3. **Description.** The page's meta description is set in the `build_site.py` reference list (shared file):
   "Topics, partitions and offsets, NiFi, Lambda vs Kappa, watermarks and the Kafka engineer role." It should
   be updated to match the new content. This is a one-line change in a shared file.
4. **Docker.** Starting Docker Desktop would allow broker-backed tests in Phases 3 and 4.
