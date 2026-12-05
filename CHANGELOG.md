# MiTechShots changelog

Work for the "completely free learning platform" brief happens on the branch `feature/free-learning-platform`.
Nothing on this branch is live until the owner approves a deploy.

## Unreleased (feature/free-learning-platform)

### Added: engagement (phase 4, part 1)
- **Daily tech challenge** (`/challenges/`).
  - 35 original production-style challenges across SQL, Python, PySpark, Databricks, AWS, Kafka,
    data architecture, generative AI and system design.
  - Each has a difficulty, a hint, a worked solution, example code, common mistakes and links into the guides.
  - The SQL and Python solutions were run to check them.
  - Today's challenge is picked from the learner's local date in a fixed rotation, so it is the same for everyone, with no server and no AI API.
  - A Hard **weekly challenge** rotates each Monday.
  - Every challenge has its own indexable page.
- **Self-assessment** on each challenge ("I solved it" / "I needed the solution"), with challenge stats (done, streak, this week).
- **Spaced revision reminders**:
  - Completed roadmap topics, questions marked done and challenges come back after 1, 3, 7, 14, 30 and 60 days.
  - "Revise today" appears on My learning, and a due count shows on the My learning link.
- **18 achievement badges and milestones**: streaks, challenges, quizzes, exercises, roadmaps, revisions, notes and exam readiness.
- **A "Today's challenge" card** on the dashboard.

### Added: certification preparation (phase 4, part 2)
- **Study plans** (`/certifications/`) for three exams, checked against the official exam guides on 5 December 2026:
  - **AWS Solutions Architect – Associate (SAA-C03).** Exam guide v1.1 (29 October 2026). Domains 30/26/24/20.
  - **AWS Solutions Architect – Professional (SAP-C03).** SAP-C03 replaced SAP-C02 on 17 November 2026, with five new domains (25/25/15/15/20).
    It adds Amazon Bedrock and agents, post-quantum cryptography in KMS and data residency.
  - **Databricks Data Engineer Professional.** Exam guide of 9 October 2026, with nine sections (23/12/12/10/15/8/5/10/5).
    The Databricks web page still shows an older ten-section outline; the plan follows the newer PDF guide.
- Each plan has:
  - exam facts from the official guide
  - a **topic checklist** for every domain, with links to the guide sections to study
  - a **daily study plan** (6 or 8 weeks), with time shared out by domain weight, a weekly review and a final week of mocks and revision.
    The learner picks a start date, and today's task is highlighted.
  - an **exam-day checklist**
  - a **readiness indicator**: per domain, 40% from the checklist and 60% from the last practice score, weighted like the exam
- **Three new practice sets** of 20 original scenario questions each, spread across domains by weight. Quiz pages for practice sets
  with a plan have an optional **mock timer** (it counts down and warns; it never submits for you) and a link back to the plan.
- **My learning** lists each study plan with its readiness and the days done. The two Associate practice sets stay listed as before.
- Everything is unofficial, with a disclaimer on every page: original questions, no exam dumps and no claim of affiliation.
- Analytics events (names only): `cert-plan-start`, `cert-topic-done`, `cert-day-done`.
- Footer link: "Certification preparation".

### Changed: roadmaps match the site design system
- **Audit:** the roadmap pages used their own components: dotted pattern strips, a coloured band under the header,
  pill-shaped level labels, bordered boxes and sans-serif card titles. None of these appear on the homepage or the guides.
- **Roadmap cards** (roadmaps page, related roadmaps) now use the homepage guide card unchanged: solid colour strip, category label,
  serif title, technology chips and the "Explore roadmap" footer with the round arrow button. They add difficulty, topics,
  hours and weeks, plus a progress bar.
- **Category filters** on the roadmaps page: All, Data engineering, Architecture, Cloud, Databricks and Generative AI.
  All cards show without JavaScript.
- **Roadmap pages** use the homepage section heading (a "Stage 1 of 3" kicker and a serif heading) for each level.
  Boxes use the shared card surface (paper, `--radius`, `--shadow`), and buttons match `.btn-line`. The extra band under the header is gone.
  The vertical path, numbered stages, expandable topics, done, in-progress and upcoming states, Mark as done and Continue are unchanged.
- **No new colours, fonts or dependencies.** Only existing tokens are used. The homepage is unchanged.
- **Light and dark mode:** the site has a single cream theme and no theme switch (the owner chose not to add a dark theme),
  so there is nothing to keep in sync between pages.

### Changed: design
- **Roadmaps** have each roadmap's colour band (dotted pattern) and coloured levels (olive, gold and rust from the track palette).
  Topics are back on the original vertical timeline, now with a coloured dashed line, coloured numbered nodes and a colour strip on each topic card.
- **Top navigation** has a "Roadmaps" link first (highlighted on roadmap pages). Nav spacing is tightened between 1021 and 1599 px wide so nothing overflows.
- **Roadmap cards** on the roadmaps page are coloured cards in the guide-card style.
  The home page keeps its original "Pick your role" chips (the owner preferred them to cards).
- **Popular guides** on the home page slide sideways, with arrows, and now show 12 guides.
- **Challenge cards** use the same colour bands, with one colour per subject.

### Added
- **Learning roadmaps** (`/roadmaps/`), with 12 role-based paths: Junior Data Engineer, Data Engineer,
  Senior Data Engineer, Lead Data Engineer, Data Architect, Data Engineering Manager, AWS Solutions Architect,
  Cloud Architect, Databricks Data Engineer, Databricks Architect, Cloud Data Engineer and Generative AI Engineer.
  - Each roadmap has prerequisites, beginner, intermediate and advanced levels, and study-hour and week estimates.
  - Each topic links to existing guide sections, interview questions, exercises, production scenarios and knowledge checks.
    No content is duplicated.
  - Every link is checked at build time; a broken guide section or page fails the build.
  - The path is interactive: topics show as done, in progress or upcoming, and a learner can start a roadmap,
    mark topics as done and continue from the next topic. Topics are shared between roadmaps, so finishing one counts everywhere.
  - The pages are public, need no login and are fully crawlable. They have unique titles and descriptions,
    breadcrumbs, `ItemList` and `BreadcrumbList` structured data, and are listed in the sitemap.
  - A contextual MiResumeBuilder link appears on the roadmap pages.
  - The roadmaps are linked from the home page (hero button and a "Pick your role" section) and from the footer.
- **My learning dashboard**:
  - Study time: this week and today, with a last-7-days chart.
  - Recommended next topic, taken from the roadmap the learner started.
  - Daily (minutes) and weekly (items) study goals.
  - Roadmap progress.
  - Topics to revise: quiz topics scored under 60% on the last attempt.
  - Certification preparation readiness.
  - Personal study notes.
  - A list of completed topics.
  - It keeps the existing streak, continue learning, track progress, bookmarks, quizzes, exercises, SQL questions and recently viewed sections.
- **Quiz review**: quizzes save each topic's score and the answers chosen on the last attempt.
  "Review my last attempt" replays them without counting a new attempt.
- **Analytics events** (names only, nothing personal): `roadmap-start`, `roadmap-topic-done`, `roadmap-complete`,
  `goal-set` and `note-add`.

### Changed
- **The sign-in wall is removed.** Every guide is readable without an account, and sign-in stays optional.
  The guide structured data no longer marks content as paywalled.
  (`FREE_GUIDES = 0` in `tools/build_site.py`; the wall code is kept but switched off.)

### Earlier on main
- SEO fixes: a share image, `lang` set on the guide pages, unique topic page titles, a single canonical on the old index
  redirect, and a custom 404 page.

## Audit of the existing site (4 December 2026)

| Area | Status before this branch |
|---|---|
| Google indexing, sitemap, crawlable guides, SEO-friendly URLs | Done. The sitemap is regenerated on every build. Search Console is set up by the owner. |
| Structured data, breadcrumbs, canonical URLs, share previews | Done. |
| Quizzes, calculators, SQL and Python exercises in the browser | Done: 7 quizzes and practice sets, 10 SQL and 10 Python exercises, and a Spark sizing calculator. |
| Unofficial certification practice | Done for Databricks DE Associate and AWS Data Engineer Associate. |
| Traffic analytics | GoatCounter. It counts page views and event names only. |
| Progress tracking | Browser only (localStorage): visits, bookmarks, streak, quiz scores and solved exercises. |
| Sign-in | Clerk, in development mode (test keys). It was used only for the reading wall. |
| MiResumeBuilder integration | **Missing.** The brief lists it as done, but there was no link to miresumebuilder.com anywhere. It is now on the roadmap pages. |
| maitreemanna.com link | **Missing.** Not linked anywhere yet. |
| Dark theme, navy/blue colours | Not present. The owner chose to keep the cream and rust design. |
| Feedback, sharing buttons, daily challenge, interview centre filters | Not present. |

## Plan (in priority order)

1. **Roadmaps and dashboard.** Done on this branch and awaiting review.
2. **Engagement**: daily and weekly challenges, revision reminders and badges are done. Certification preparation (item 4) is done too.
   Original plan:
   - A daily tech challenge: a deterministic pick from a bank of original questions, the same for everyone each day, with no AI API.
   - Weekly challenges, milestones and badges.
   - Revision reminders shown inside the site.
3. **Interview preparation centre.** The guides already hold 294 interview questions. Build:
   - filters by technology, level, role and round
   - random practice and mock assessments
   - confidence ratings and readiness tracking
4. **Certification preparation.** Done for SAA-C03, SAP-C03 and Databricks DE Professional. Original plan: add AWS Solutions Architect Associate and Professional, and Databricks DE Professional
   (checked against the official exam guides; unofficial and original questions only), with daily study plans and readiness indicators.
5. **Traffic growth**:
   - Landing pages for the target searches (PySpark, Databricks, AWS and data architect interview questions,
     Spark optimisation and executor sizing).
   - Share buttons: LinkedIn, WhatsApp, copy link and native share.
   - Downloadable revision notes.
6. **Feedback.** Needs a decision: a free form service or GitHub issues. A static site cannot rate-limit on its own.
7. **QA pass** across all phases.

## Blockers and limitations
- **Cross-device sync** is deferred by the owner's decision. Progress lives in one browser. Syncing later through Clerk
  needs a Clerk production instance (DNS records on mitechshots.com).
- **Feedback with spam protection** needs a backend or a third-party form. GitHub Pages cannot accept submissions.
- **Admin growth dashboard**: GoatCounter's own dashboard already shows visitors, top pages, referrers and the named events.
  DAU and MAU, retention and session length can only be approximated without identifying users, which the brief rules out.
- **Data Engineering Manager content**: the site has little material on people management. That roadmap leans on architecture,
  delivery and behavioural content.

## Running-cost estimate

Assumptions per monthly active user: about 8 pages a month at roughly 0.3 MB each. 5% run a Python exercise
(the Pyodide engine is a 13 MB download, cached after the first run).

| Monthly active users | Bandwidth per month | Cost with the current stack |
|---|---|---|
| 5,000 | about 15 GB | Rs 0: GitHub Pages, GoatCounter and the Clerk free tier |
| 10,000 | about 30 GB | Rs 0 |
| 50,000 | about 150 GB | Rs 0 in fees, but above GitHub Pages' documented soft limit of 100 GB a month. Options then: put Cloudflare's free CDN in front (no fee, needs approval), or slim pages further. |

GoatCounter's free plan is meant for non-commercial use. Check its current limits before 50,000 users.
No paid service has been added.
