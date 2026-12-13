# Python reference: sources

## Read for facts

| Source | Used for |
|---|---|
| Python documentation: What's New in 3.15 | Version notes |
| pandas: What's New in 3.0 and 3.1 | Copy-on-Write, `str` type, datetime units, removed aliases |
| Polars: version 2 upgrade guide | Current API names |
| DuckDB: 2.0 migration notes | Current behaviour |

These were read through web search results. All other facts were settled by running the code: the recorded outputs on the
pages come from real runs with the versions in `requirements-record.txt`.

## Linked from the pages

201 external links. All were requested on 2026-12-13 and 200 answered normally.
Being reachable was checked, and not that each linked page supports every sentence near it.

- One broken Arrow link was found and corrected.
- **Could not be verified:** `https://dev.mysql.com/doc/connector-python/en/` answers 403 to automated requests.
  Open it once in a browser.

## Benchmarks

See `GAP_ANALYSIS.md`. **Could not be verified:** Real Python and LeetCode (bot check, 403).

## Not confirmed by a run

The 13 examples labelled "Not run here" on the pages were only checked for valid syntax: PostgreSQL, MySQL, Redshift, Glue, EMR and
Athena jobs, SQS, SNS and Kinesis, Schema Registry, Spark and Flink streaming, Great Expectations, Airflow, and two calls to an LLM API.
