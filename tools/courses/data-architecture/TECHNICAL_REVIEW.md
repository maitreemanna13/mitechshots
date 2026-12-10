# Technical review

## Checklist for every chapter

- [ ] Every configuration name, default and version matches the official documentation for the stated version.
- [ ] Every claim about behaviour is either documented or shown by the lab.
- [ ] Lab runs from a clean folder with the stated versions; `tools/test_course_code.py` passes.
- [ ] Illustrative code is plausible and labelled; no invented APIs.
- [ ] Scenarios are labelled simulated; figures in them are not presented as measurements.
- [ ] Questions: the answer is correct, the hint does not give it away, the interview answer is concise.
- [ ] Assessment questions do not repeat practice questions and have one defensible answer.
- [ ] References resolve and carry versions.
- [ ] Diagrams have a title and description, and match the text.

## Phase 1 review (2026-12-10)

### Data Skew and Production Troubleshooting in Spark

- Spark 3.5 AQE settings and defaults checked against the 3.5.0 docs; unchanged in the 4.x docs at review time.
- Splittable join types checked in `OptimizeSkewedJoin` (branch-3.5). The documentation mentions sort-merge joins;
  the source also handles shuffled hash joins. The chapter says both, and which source says what.
- Lab (PySpark 3.5.0, Java 8, Python 3.10): partition counts, the NULL partition, salting results and AQE detection
  with and without payload columns are recorded output. `exceptAll` in both directions confirms all three fixes return
  the baseline rows.
- Verified by experiment: an inner join gets an inferred `isnotnull` filter before the shuffle; a left join does not.
- Not claimed: timings or speed-ups.

### The TOGAF ADM for Enterprise Data Architecture

- Edition and structure (Fundamental Content, Series Guides) from The Open Group's pages. The standard text was not
  read (registration required); publication date not stated.
- Phase names used as facts; all diagrams and templates are original. No accreditation claim.
- Lab (Python 3.10, standard library): gap matrix, traceability and transition waves recorded; 4 unit tests pass.

### Building a Tool-Calling Data Engineering Agent

- MCP facts from the 2026-07-28 specification; A2A facts from the v1.0 specification.
- Provider mapping described in prose, checked against Anthropic's tool-use documentation; no SDK code.
- Lab (Python 3.10, standard library): demo output recorded; 15 unit tests pass, covering approval, injection,
  validation, redaction, budgets, repeated calls, tool errors and report rejection.
- The model in the lab is a deterministic rule-based stand-in, labelled as not a language model.

### Open points for the reviewer

- Confirm the tone and depth suit 3 to 15 years of experience.
- Confirm the assessment pass marks (6 of 8, 5 of 7, 5 of 6).
- Decide whether module pages for partly written modules should be indexable once their first chapter is published
  (they currently are, when the course is published).
