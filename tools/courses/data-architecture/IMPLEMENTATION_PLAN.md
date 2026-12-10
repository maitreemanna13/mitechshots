# Implementation plan

## Phase 1: foundation and three sample chapters (done, awaiting review)

- Catalogue of 20 modules and 253 chapters, 5 paths, diagnostic, refreshers, 6 capstones.
- Content schema and validator; lab test runner.
- Pages: hub, landing, learning paths, practice, projects, progress, module and chapter pages.
- "Courses" menu, home page card, footer link, `course` share-card kind.
- Three chapters in review: Spark data skew, TOGAF ADM, tool-calling data engineering agent.
- Tracking documents in this folder.

## Phase 2: publish and first learning path (after approval)

1. Apply review feedback to the three chapters; set them and the course to `published`.
2. Release the chapters of one learning path first. Suggested: Senior Data Engineer (modules 1, 2, 3, 4, 8, 14, 15),
   because it has the widest audience and reuses the most existing guides.
3. Write detailed capstone briefs for the projects that path uses.
4. Add course pages to the site search index.

## Phase 3 onwards

- Remaining paths in this order: Data Architect, Generative AI and Agentic AI Engineer, Lead or Principal Data
  Engineer, Senior or Principal Data Architect.
- Dark theme for the site (diagram colours are already variables).
- Optional: Worker event kinds for hint and solution reveals (needs a Worker deployment).
- Admin screen for content status (later; content stays in version control).

## Per-chapter workflow

Write, then validate (`build_site.py` stops on schema errors), then run the labs (`tools/test_course_code.py`), then
technical review (TECHNICAL_REVIEW.md checklist), then set to published, then refresh the tracker
(`tools/course_docs.py`).
