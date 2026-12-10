# SEO checklist

## Rules built into the builder

- [x] Self-canonical on every course page (from `head()`).
- [x] Only published pages are indexable; review pages carry `noindex` and are kept out of the sitemap, share cards
      and `feedback-ids.json`.
- [x] The progress page is always `noindex` (personal, no content of its own).
- [x] No thin pages: modules without chapters have no page; the practice page holds question text but loads answers
      on demand, so chapter pages stay the canonical home of the full answers.
- [x] Sitemap `lastmod` comes from `tools/content_dates.py` (the day the page's main content changed).
- [x] Titles under about 65 characters via `seo_title()`; descriptions 50 to 160 characters (validated for chapters).
- [x] JSON-LD: `Course` on the landing page, `TechArticle` (with `isPartOf` Course, `datePublished`, `dateModified`,
      image) on chapters, `BreadcrumbList` everywhere.
- [x] Existing URLs, sitemap entries and analytics unchanged.

## Phase 1 results (2026-12-10)

- Normal build: course pages are noindex and absent from the sitemap (187 URLs, none of them course pages).
- Validation build with `MT_COURSE_PREVIEW=published` on a copy: 11 course URLs in the sitemap; share cards drawn;
  `tools/seo_audit.py` reports no problems on course pages (the 6 it reports are long titles on existing SQL question
  pages, present before this work).

## Before publishing

- [ ] Set chapter and course statuses to `published` and build.
- [ ] Run `tools/seo_audit.py`; fix any course-page problem.
- [ ] Check the share cards in `assets/og/` for the course pages.
- [ ] After deployment, request indexing of the landing page in Search Console and watch coverage for a week.
