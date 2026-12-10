# Curriculum gap analysis

What the course covers that the comparable courses in COURSE_RESEARCH.md do not, and what it deliberately leaves out.

## Gaps the course fills

| Gap seen in comparable courses | Where the course covers it |
|---|---|
| Most material is beginner-level | 226 of 253 chapters are Advanced or Expert; refreshers link to existing MiTechShots guides instead of re-teaching basics |
| Tools taught without production failure modes | Every chapter has at least three simulated production scenarios with 17 fields, from symptoms to interview answer |
| Enterprise architecture taught apart from engineering | Modules 5 to 7 (fundamentals, TOGAF, patterns) sit next to Spark, streaming and lakehouse modules, and capstones combine them |
| Data contracts, governance at scale, cost (FinOps) | Modules 13 to 15 and the platform modules (10, 11) |
| Migration strategy | Module 12 and capstone 4 |
| Architecture decisions and leadership | Module 19 (ADRs, stakeholder management, estimates, team design) |
| Agents taught without the data layer | Modules 16 to 18 use data-platform cases: pipeline investigation, catalogue tools, quality checks |
| Agent safety treated as a footnote | Least privilege, approvals, injection, evaluation and audit are part of the first agent chapter and have their own chapters |
| No tested code, or code with no version | Labs are run by `tools/test_course_code.py`; every code block is labelled tested, illustrative or untested; every chapter lists versions |

## Deliberately out of scope

- Beginner programming, SQL and cloud basics (linked refreshers instead).
- Vendor certification preparation (the site's certification centre covers this separately).
- Accredited TOGAF or CDMP training: the course explains and applies the frameworks, it does not prepare for their exams
  and makes no accreditation claim.
- Paid features, certificates and live cohorts (the brief excludes them).

## Risks to watch

- Breadth: 253 chapters at this depth is a multi-year writing effort. Release by learning path, not by module number.
- Currency: agent protocols and cloud services change quickly. Every chapter carries a review date and versions; the
  agent chapters need a review at least every six months.
