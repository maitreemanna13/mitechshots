# System Design track: progress against the brief

Built by `tools/build_sysdesign.py` (called from `tools/build_site.py`). Hub: `System Design Reference.html`;
track pages: `system-design/<slug>/`. Python examples run at build time (`kit.py`); a failing assertion stops the build.

## Counts (phase 1)

| Item | Target in brief | Written | Notes |
|---|---|---|---|
| Tracks | 8 | 8 | Fundamentals, Distributed, HLD, LLD, Data Engineering, Cloud, AI & GenAI, Interview Prep |
| HLD case studies (23-step) | 30 | 5 | URL shortener, rate limiter, news feed, chat, ticket booking |
| Data engineering case studies | 35 | 4 | CDC framework, 1 TB batch, fraud detection, risk reporting |
| AI case studies | 10 | 14 | Enterprise RAG, real-time recommendations, pipeline incident assistant; 11 more on the AI Case Studies track (`ai_studies.py`, `ai_studies_b.py`) |
| LLD problems (tested) | 25 | 8 | Plus 22 design patterns with tested code |
| Interview questions | 200 | 30 | Knowledge vs Design labelled |
| Troubleshooting scenarios | 50 | 12 | Hypothetical, 10-part format |
| Mock interviews | 20 | 4 | Written examples, not real interviews |
| Capacity exercises | 20 | 12 | Answer keys computed at build time |
| Roadmaps | 4 | 4 | 15 / 30 / 45 / 90 days, links checked at build |

## Not executed here (labelled "Not run here" on the page)

SQL (MERGE, DDL, Unity Catalog row filters and masks), PySpark / Auto Loader, Terraform, HTTP API contracts, and the
`ProcessPoolExecutor` example (process pools are unreliable when the build runs examples via `exec`).

## Remaining gaps (next phases)

- More case studies toward the targets: e.g. search autocomplete, distributed cache, notification system, payment system,
  video streaming, ride matching, web crawler, metrics platform; DE: clickstream platform, data mesh, SCD at scale,
  multi-tenant SaaS analytics, Kafka to lakehouse; AI: document extraction, LLM gateway, semantic search, ML feature platform.
- More LLD problems (library, hotel booking, rate limiter class, logger, pub/sub, in-memory KV with transactions...).
- Grow question bank, scenarios and mocks with the same quality bar; no placeholders.
