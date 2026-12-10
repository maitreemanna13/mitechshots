# Course architecture

How the course is stored, built, validated and served. The course is part of the static MiTechShots site; there is
no server, database, account or payment involved.

## Files

| Path | Role |
|---|---|
| `tools/course_catalog.py` | Structure: levels, sections, 20 modules and 253 chapters, which chapters have content and their status, learning paths, refreshers, diagnostic, capstones |
| `tools/courses/data-architecture/ch_*.py` | One chapter each: a `CHAPTER` dict (content in light HTML) |
| `tools/course_schema.py` | Validator: required sections and fields, question mix, code labels, references, dates |
| `tools/course_code/<lab>/` | Lab code and recorded output (`expected/*.out`) |
| `tools/test_course_code.py` | Runs every lab and compares output with the recording; `--update` re-records |
| `tools/build_courses.py` | Generates every course page, the practice data file, and the course CSS and JS |
| `tools/course_docs.py` | Regenerates MASTER_CURRICULUM.md and CONTENT_TRACKER.md |
| `tools/build_site.py` | Calls `build_courses.build()`, adds its CSS and JS, its indexable pages to the sitemap and share cards, and the home page card |
| `tools/site_nav.py`, `tools/share.py` | "Courses" menu; the `course` share-card kind |

## Pages

```
courses/                                        hub
courses/data-architecture/                      landing: curriculum, counts, paths, refreshers
courses/data-architecture/learning-paths/       five paths and the diagnostic
courses/data-architecture/practice/             all questions, filters; answers loaded from practice.json on demand
courses/data-architecture/projects/             capstones
courses/data-architecture/progress/             personal progress (always noindex)
courses/data-architecture/<module>/             only for modules with at least one chapter in review or published
courses/data-architecture/<module>/<chapter>/   chapter pages
```

Modules without content have no page, so there are no thin pages; the landing page lists their chapters as
"Coming later".

## Status and indexing

| Status | Page | Robots | Sitemap and share card |
|---|---|---|---|
| planned, draft | none | n/a | no |
| review | built, with a review banner | noindex | no |
| published | built | indexable, self-canonical | yes |

The course itself also has a status (`COURSES[0]['status']`, default `review`). While the course is in review every
course page is noindex. `MT_COURSE_PREVIEW=published` builds review content as published; use it only on a copy of
the site, to check canonicals, titles, descriptions, JSON-LD and share cards before publishing.

Counts on pages (modules, chapters available, questions) are computed from the catalogue and chapter modules.

## Progress and analytics

- Progress lives in the browser under `mt_course_v1`: completed chapters, solved and bookmarked questions, assessment
  scores, the suggested path. The progress page reads it; nothing leaves the browser.
- Chapter visits and bookmarks also go to the site-wide `MT_P` store, so they appear in My learning.
- Events use the existing `MT_P.event` (GoatCounter): `course-chapter-complete`, `course-question-solved`,
  `course-solution-reveal`, `course-assessment`, `course-diagnostic`.
- View, read, share and helpfulness counts come from the feedback Worker for pages listed in `feedback-ids.json`,
  which includes only indexable pages; course pages get these counts once published. New Worker event kinds would
  need a Worker deployment and are not part of Phase 1.
- "Report an issue" opens a pre-filled issue in the public GitHub repository.

## Adding a chapter

1. Write `tools/courses/data-architecture/ch_<name>.py` following CONTENT_GUIDELINES.md.
2. Put tested code in `tools/course_code/<lab>/`, add it to `LABS` in `tools/test_course_code.py`, run it to record output.
3. Add the chapter to `CONTENT` in `tools/course_catalog.py` with status `review`.
4. Build; the validator stops the build on any problem. Review the page.
5. Change the status to `published` (and the course status, the first time).
6. Run `tools/course_docs.py` to refresh the tracker.

## Admin (later)

Content is edited as Python modules under version control, which gives review through pull requests and full
history. An admin screen is not part of Phase 1.
