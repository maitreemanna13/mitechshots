# Content guidelines

Rules for every chapter. `tools/course_schema.py` enforces the structural ones; reviewers check the rest.

## Structure (enforced)

Each chapter module (`ch_*.py`) defines `CHAPTER` with:

- **A. Overview:** why it matters, objectives, prerequisites, roles, outcomes.
- **B. Concepts** at four depths: simple, intermediate, advanced, architect.
- **C. Diagrams:** inline SVG with `role="img"`, `<title>` and `<desc>`, styled only with the `dg-*` classes so colours
  come from CSS variables (readable on the light theme today, ready for a dark theme).
- **D. Lab:** goal, setup, steps, code, how to verify, how to go further.
- **E. Scenarios:** at least 3, each with all 17 fields, labelled as simulated.
- **F. Practice questions:** at least 15: 4 Easy, 4 Intermediate, 4 Advanced, 3 Expert. Each has tags, format, hint,
  solution, why, alternatives, mistakes, interview answer and related links; coding questions also have expected output.
- **G. Common mistakes:** at least 3, each with why, how to detect, what to do instead, and the exception.
- **H. Decision guide:** at least 4 rows of situation, choice and reason.
- **I. Assessment:** at least 6 multiple-choice questions that are not practice questions, plus an assignment,
  scoring and pass mark.
- **J. Revision notes:** key points, terms, quick reference, practices, interview talking points.
- **K. References:** at least 3, https, with version; plus the chapter's versions, update and review dates.

## Accuracy

- Every configuration name, default and version is checked against the official documentation for the stated version.
- Do not state a fact you could not verify. Record it as a limitation instead (see COURSE_RESEARCH.md).
- No invented APIs. Where a provider's SDK is involved, describe the mapping in prose unless the code is tested.
- No performance claims. Use deterministic measures (rows per partition, counts) or tell readers to benchmark on
  their own systems. Figures inside simulated scenarios are illustrative and the scenario says so.

## Code labels

- **Tested:** a file in `tools/course_code/<lab>/` run by `tools/test_course_code.py`; recorded output is shown from
  `expected/*.out`, so a chapter cannot show output the code did not produce.
- **Illustrative:** a pattern to adapt; not run.
- **Untested:** code that should be tested but is not yet. Avoid in published chapters.

## Originality

- Do not copy text, diagrams or exercises from courses, books or standards. Framework terms (for example TOGAF phase
  names) are used as facts; explanations, examples, templates and drawings are original.
- No accreditation or endorsement claims.

## Style

- Plain British English, short sentences, active voice. Define a term before using it.
- Explain why, not only how. Prefer one worked example over three abstract ones.
- Avoid green as a primary UI colour; use the site's tokens.
