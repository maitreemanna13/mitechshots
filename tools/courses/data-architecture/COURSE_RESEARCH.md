# Course research

Read on 2026-12-10. The research covered public curriculum pages for comparable courses, then the primary sources
behind the three Phase 1 chapters. Nothing was copied from any course. Where a page could not be read, or
contradicted itself, that is recorded below rather than guessed.

## 1. Comparable courses (public pages)

| Course | Provider | Level stated | Duration stated | Notes |
|---|---|---|---|---|
| IBM Data Architect Professional Certificate | IBM on Coursera | Beginner | "4 months at 10 hours a week"; body says "less than 5 months" | 13 courses from intro RDBMS, SQL and Linux to enterprise architecture and a migration capstone |
| IBM Data Engineer Professional Certificate | IBM on Coursera | Beginner, no experience required | "6 months at 10 hours a week"; body says "less than 5 months" | 16 courses; ACE credit shown as "up to 12" in one place and 9 in another (unverified) |
| Data Engineering Zoomcamp | DataTalksClub (GitHub) | No prior DE experience | "9-week" in About, "12-week" in README | Free; tool-centred; Spark and streaming optional |
| Databricks Training | Databricks | Intermediate for the DE path | 12 h DE pathway | Vendor-specific; architect path is two items |
| AWS Skill Builder | AWS | not read | not read | The page renders with JavaScript; the fetch returned only the title, so nothing could be read |
| Agentic AI | DeepLearning.AI | Intermediate | 9 h 55 min | Agent patterns (reflection, tool use incl. MCP, evals, multi-agent); no data-platform layer |
| Full Stack Deep Learning | The Full Stack | not stated | not stated | Newest material is the 2023 LLM Bootcamp |
| LangChain Academy | LangChain | not stated | not stated | Framework-specific agent courses |
| Hugging Face Learn | Hugging Face | not stated | not stated | ML and LLM courses; no data engineering |
| TOGAF | The Open Group | n/a | n/a | "The TOGAF Standard, 10th Edition"; the standard's text is behind a sign-in |
| DAMA International | DAMA | n/a | n/a | DMBOK framework and CDMP certification, not a module curriculum |
| MIT OpenCourseWare 6.824 (2006) | MIT | Graduate | Semester | Distributed systems internals; dated labs |

**Finding.** Most offerings are beginner-level or tool-centred. None of the module lists read covers data-platform cost
(FinOps), data mesh and domain ownership, data contracts, governance at scale, migration strategy or architecture
decision records together, and none joins senior data engineering, enterprise architecture and agentic AI in one
path. That is the gap this course targets (see CURRICULUM_GAP_ANALYSIS.md).

## 2. Primary sources for the Phase 1 chapters

| Topic | Source | What was checked |
|---|---|---|
| Spark AQE and skew joins | spark.apache.org/docs/3.5.0 (performance tuning, configuration) and the latest docs (4.x) | Configuration names, defaults and "since" versions; the skew rule (factor x median and byte threshold) |
| Join types AQE can split | `OptimizeSkewedJoin.scala`, branch-3.5 | Left side: inner, cross, left semi, left anti, left outer; right side: inner, cross, right outer; full outer neither |
| Spark behaviour | Experiments with PySpark 3.5.0 (the lab) | NULL keys hash to one partition; inner joins get an inferred `isnotnull` filter, left joins do not; AQE measures compressed shuffle bytes |
| TOGAF | opengroup.org/togaf, TOGAF Library pages | 10th Edition; Fundamental Content and Series Guides; "agile enterprises and Digital Transformation" use cases |
| MCP | modelcontextprotocol.io/specification/2026-07-28 | Server features (resources, prompts, tools), elicitation, deprecated sampling and roots, stdio and Streamable HTTP, consent before tool invocation |
| A2A | a2a-protocol.org specification | v1.0; Linux Foundation, Agentic AI Foundation; Agent Card, Task, Message, Part, Artifact, contextId |
| Tool-use API shape | docs.claude.com tool-use overview | `input_schema`, `tool_use`, `stop_reason`, `tool_result` with `tool_use_id` |

## 3. Limitations

- AWS Skill Builder could not be read (script-rendered page).
- The TOGAF standard's full text requires registration; it was not read. The 10th Edition's publication date was not
  confirmed and is not stated anywhere in the course. ADM phase names are used as widely published facts; all
  explanations, diagrams and templates are original.
- IBM and Zoomcamp pages contradict themselves on duration and credits; both values are recorded above.
- No performance figures are claimed. The Spark lab reports row counts per partition, which are deterministic;
  wall-clock timings on a laptop would not say anything about a cluster.
