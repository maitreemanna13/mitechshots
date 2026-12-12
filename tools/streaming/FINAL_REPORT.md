# Streaming reference: final report

Written on 2026-12-12 for the owner. Branch `feature/streaming-reference`. Counts come from the built pages and from
test runs, not from plans. The owner approved the merge into `main` on 2026-12-12.

## Result in numbers

| Item | Count |
|---|---|
| Pages | 6: three extended, three new |
| Words, code included | about 133,700 |
| Labelled code blocks | 246 |
| of these, run by us | 40: 19 at each build, 21 recorded local runs |
| checked without running | 128: 94 syntax, 26 Flink plans with the real connector jars, 7 against the AWS API model, 1 with cfn-lint |
| illustrative fragments and exercise starters | 72 and 6 |
| Diagrams | 44 |
| Production scenarios | 35, all simulated and labelled as such |
| End-to-end projects | 6 |
| Comparison tables with 14 dimensions | 14 |
| Practice questions | 211, and 6 coding exercises |
| Interview questions | 60, ten for each of six roles |
| Unit tests | 79, all passing |
| External links | 266 distinct, all returned 200 |

## Pages

| Page | Content |
|---|---|
| `Streaming Kafka Kinesis Reference.html` (URL unchanged) | Kafka from fundamentals to security, Connect, CDC and PySpark. All 17 original sections have kept their links |
| `AWS Kinesis Reference.html` | Kinesis Data Streams, PySpark and Flink with Kinesis, Managed Flink, Firehose |
| `PyFlink Reference.html` | Flink architecture, Kafka jobs, destinations, Flink versus Spark |
| `Streaming Architecture Reference.html` (new) | Comparisons, six projects, capacity and cost |
| `Streaming Troubleshooting Reference.html` (new) | 35 incidents, from symptom to prevention |
| `Streaming Interview Reference.html` (new) | Learning map, interview and practice questions, exercises, revision |

The first assessment, the gap analysis and the six corrected inaccuracies are in `CONTENT_ASSESSMENT.md`. Sources with dates are
in `SOURCES.md`. The connector matrices are on the pages, in the Spark, Flink and Kinesis setup sections.

## Validation

| Check | Result |
|---|---|
| Unit tests, also from the unpacked download | 79 passed |
| Eight local Spark scripts run again from the unpacked download | Same output as recorded |
| Flink scripts | Recorded in earlier phases on PyFlink 1.20.6. The build fails if their code changes. Not run again in Phase 9 |
| Python rules on all page code | No bare `except`. The one empty handler is intended: a newer row is already stored. `collect()` appears only in local runs with sample data |
| Secrets | None found |
| Internal links, anchors, SEO audit | No broken links, no orphans, no duplicate titles or descriptions. Six old SQL question titles are still too long |
| Headings, titles, descriptions, canonical links | One `h1` per page, no skipped levels, all present and unique |
| Trial merge with `main` on 2026-12-12 | No conflict. The merged site builds, and its sitemap lists the new pages |
| Page features in Microsoft Edge, seven guides, 1280 and 390 px | Work as intended, no script errors, no sideways scrolling |

## Not tested

- **AWS:** no example has run against an AWS account.
- **Kafka broker and MongoDB:** no example has connected to either. Docker's daemon does not respond on this machine.
- **Browsers:** Firefox and Safari were not tried.
- **Link fragments:** nine links to parts of `kafka.apache.org/documentation/` open the right page, but the exact part could not be
  confirmed, because that page loads with a script.

## Page weight

| Page | HTML | Compressed (gzip) |
|---|---|---|
| Kafka | 1,390 KB | 373 KB |
| Kinesis | 1,145 KB | 329 KB |
| Architecture | 993 KB | 306 KB |
| Troubleshooting | 685 KB | 243 KB |
| PyFlink | 671 KB | 229 KB |
| Interview | 644 KB | 226 KB |

Measured in Microsoft Edge with a 390 px screen, processor slowed 4 times, 1.6 Mbit/s and 150 ms delay, from a local server, one run
per page:

| Page | Main content visible (LCP) | Layout shift (CLS) | Blocking time (TBT) |
|---|---|---|---|
| Kafka | 1.4 s | 0.03 | 12.8 s |
| Kinesis | 1.6 s | 0.05 | 9.9 s |
| Troubleshooting | 1.5 s | 0.02 | 9.0 s |
| Architecture | 1.2 s | 0.04 | 6.9 s |
| Interview | 1.1 s | 0.04 | 5.6 s |
| PyFlink | 1.6 s | 0.05 | 5.4 s |
| Before: the Kafka page | 2.1 s | 0.04 | 2.3 s |
| For comparison: Data Architect | 1.2 s | 0.03 | 11.1 s |

The text appears early, but a slow phone reacts late to taps while a long page is being prepared. A profile of the Kafka page shows
that most of this time is the page renderer of the site. About 2.3 s is the older Copy-button code, which asks for the layout
again for every code block. The new reading aids do not appear among the slow functions.

Accessibility scan (axe 4.10.2, WCAG 2 A and AA) on these eight pages: one kind of finding, on old and new guides alike. Code blocks and
tables that scroll sideways cannot be reached with the keyboard. No contrast, label or structure problems were found.

For comparison, the largest guide before this work, Data Architect, has 1,328 KB (392 KB compressed). The Kafka page is close to the
1.5 MB limit set in this project, so new Kafka content should go to another page.

## Interface and SEO changes

- All guides: syntax colours without a library. Guides with 12 or more sections: contents filter, chapters that open their
  subsections, and a button to hide the contents on small screens.
- Question sets: filter by level, and open or close all answers.
- `assets/downloads/streaming-examples.zip`: the example code with a README.
- New pages have structured data, share images and links from the track pages, the interview hub and the other streaming pages.

## Shared files changed

`tools/build_site.py` (guide list, contents filter, loading the reading aids), `tools/interview_hub.py` (three links),
`tools/roadmaps.py` and `assets/` files that the build creates. New shared file: `tools/guide_ui.py`, with its test.

**Other agent:** no file was changed on both sides, so there is no conflict. After the merge, the course pages change only
in the version number of the shared CSS and JS.

## Possible infrastructure cost

The site itself needs no new service. Running the AWS examples costs money: the Architecture page gives monthly estimates
for Mumbai from AWS list prices of 2026-12-12. MSK clusters, Managed Flink applications and Kinesis shards are billed while
they exist, also without traffic.

## Pending

1. Shared guide script: ask for the layout once for all Copy buttons, and make scrolling code blocks and tables reachable with
   the keyboard. Both need the owner's approval, because they affect every guide.
2. Live runs with a Kafka broker and with AWS, if the owner wants them.
3. Light and dark mode, as a separate project for the whole site.
