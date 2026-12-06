# MiTechShots technical SEO report (6 December 2026)

Produced by `tools/seo_audit.py`. It reads every built page the way a crawler sees it: static HTML only, scripts ignored. The `--live` option checks mitechshots.com over HTTP. No paid tools or APIs were used.

## Totals

| | Before | After |
|---|---|---|
| HTML pages built | 247 | 248 |
| Indexable (public, self-canonical, no noindex) | 243 | 182 |
| In the sitemap | 181 | 182 |
| Indexable but not in the sitemap | 62 | 0 |
| Orphan pages (no static HTML link to them) | 58 | 0 |
| Broken internal links | 0 | 0 |
| Missing titles / descriptions | 0 / 0 | 0 / 0 |
| Duplicate titles / descriptions | 0 / 1 group of 7 | 0 / 0 |
| Pages without a viewport tag | 58 | 0 |
| Structured data warnings (missing image or datePublished) | 140 | 0 |
| Titles over 70 characters / descriptions over 170 | 92 / 54 | 6 / 0 |
| Canonical errors | 0 | 0 |
| JSON-LD syntax errors, fabricated ratings or reviews | 0 | 0 |
| Thin pages (under 250 words) | 0 | 0 |

The indexable count fell on purpose. The difference is the Tech Shot days and articles that have not been published yet; each becomes indexable on its publication day. The six long titles left are SQL interview questions, where the title is the question itself.

**Not indexable on purpose:**
- `404.html`, `my-learning.html` and `promote/` (noindex);
- `Reference Docs Index.html` (redirect);
- 62 scheduled Tech Shot pages (noindex until published).

**Live checks (mitechshots.com):**
- every sitemap URL returns 200;
- `http://` and `www.` both 301 to `https://mitechshots.com/`;
- a missing page returns 404;
- `/index.html` declares `/` as its canonical;
- HTTPS is enforced.

## What was already right
- **robots.txt:** allows everything and points to the sitemap. Googlebot is not blocked anywhere.
- **Guide content without JavaScript:** guides load their text through a script. Each guide also carries a full plain-HTML copy (`<article id="mt-static">`), so Google sees all of the text and code without running JavaScript.
- **Day pages without JavaScript:** they render the question, answer, explanation and insight as HTML.
- **Per page:** one H1, a self-referencing canonical, Open Graph and Twitter tags, a 1200×630 share image, and BreadcrumbList data. The home page has WebSite data.
- **No fake ratings or reviews**, and no pop-ups or ads. The MiResumeBuilder promotion is a single end-of-page banner and was left unchanged.

## Fixes made, in priority order
1. **Future Tech Shot pages were indexable.** They are now noindex until published; share cards are still prepared in advance.
2. **No viewport tag on the 58 guides' served HTML.** Added.
3. **Guide and question structured data lacked `image` and `datePublished`.** Added: the share card, and the first commit date.
4. **Seven identical day-page descriptions.** Descriptions are now unique, naming the technology, date and topic.
5. **Long titles and descriptions.** Titles drop their category label first, then the site name; descriptions are cut at a word boundary.
6. **Sitemap `lastmod`** now records real content changes, not every rebuild.
7. **Day pages and articles** get a byline, a date and plain-HTML "Keep learning" links.
8. **`/tools/` and `/CHANGELOG.md`** are no longer crawled.

## Needs your decision
1. **Daily rebuild (`.github/workflows/daily-build.yml`).**
   - **Why:** without it, a Tech Shot published at 06:00 stays noindex and out of the sitemap until the next manual build.
   - **What it does:** runs at 06:05 India time, rebuilds, and commits to `main` only if something changed. It is free on a public repository.
   - **Caveat:** it has not been run on GitHub yet, so the first run must be watched (Actions tab → "Daily build" → "Run workflow").
   - **Trade-off:** the bot commits to `main`, so before each of my pushes I'd first update the branch from `main`.
2. **Author profile.**
   - **Now:** articles say "By MiTechShots".
   - **Google's advice:** a named author with a profile page strengthens trust for technical content.
   - **What I need:** I won't write experience on your behalf. If you want a named author, send your name, role, years of experience, the technologies you've worked with, and a LinkedIn URL you're happy to publish. Leave out employer names and anything confidential. I'll then add an About page and Person author data.

## Indexed vs indexable
- **Indexable:** 182 pages, all in the sitemap.
- **Actually indexed:** only Search Console knows. The sitemap was first submitted on 6 December 2026. Check *Indexing → Pages* after Google has processed it, which usually takes days to a few weeks.
- **What to look for:** "Crawled – currently not indexed" and "Discovered – currently not indexed". These are normal for a new site; they shrink as the site earns links.
- **Core Web Vitals:** field data (*Experience → Core Web Vitals*) appears only once Chrome has enough real visits. Until then, PageSpeed Insights gives lab numbers for free.

## Keyword targets and the content behind them

| Search topic | Best existing page | Gap |
|---|---|---|
| PySpark tuning, data skew, salting, executor sizing, memory | `Spark Databricks Reference.html` (tuning sections), Tech Shot "Salting a skewed join" | none |
| Delta Lake internals | `Delta Lake Reference.html` | none |
| SQL interview questions | `SQL Interview Questions Reference.html`, 12 pages under `questions/sql/` | none |
| Data engineering system design | `Data Engineering System Design Reference.html`, the system design challenges | none |
| Data engineering manager interview | `roadmaps/data-engineering-manager/` | no dedicated interview-question guide |
| AWS and Databricks certifications | `certifications/` (four exams) | none |
| Databricks interview questions | sections in `Databricks Advanced Reference.html` and `DE Interview Questions Reference.html` | **no dedicated page** |
| Metadata-driven architecture | sections in the Data Architect, Databricks Advanced and Azure guides | **no dedicated page** |
| AWS Glue troubleshooting | `AWS Glue Reference.html` (tuning, bookmarks) | **no troubleshooting section** (common errors and their fixes) |

Recommendation: write the three missing pieces as normal guides or Tech Shot articles, with tested code and the service version they apply to, rather than generating many thin pages. They would also give the daily Tech Shots something new to link to.

## What helps from here (free)
- Post the day's Tech Shot on LinkedIn. The share buttons and per-page cards are ready.
- Links from your own profiles (LinkedIn, GitHub README) are the first backlinks Google sees.
- In Search Console, use *URL inspection → Request indexing* for the most important new guides; you can request only a few a day.
