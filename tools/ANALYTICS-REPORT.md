# MiTechShots readership analytics report (6 December 2026)

## What was built
| Part | Where |
|---|---|
| Event API, counters, trending, admin report | `tools/feedback-worker/src/analytics.js` (new), routes in `src/index.js` |
| Database tables | `tools/feedback-worker/migrations/0002_analytics.sql` (new) |
| Browser tracking, public counts, Trending, GA4 with consent | `tools/analytics.py` (new), added to `assets/site.js` and `assets/guide.js` |
| Admin dashboard `/admin/` and privacy page `/privacy/` | `tools/analytics_admin.py` (new) |
| Hooks for bookmarks, quizzes and roadmaps | `tools/progress_assets.py` |
| Hooks for shares and likes | `tools/share.py` |
| Hook for MiResumeBuilder clicks | `tools/resume_promo.py` |
| Hooks for Tech Shot answers and bookmarks | `tools/build_techshots.py` |
| Build integration, footer link, catalogue | `tools/build_site.py`: scripts, footer link, `/admin/`, `/privacy/`, `robots.txt`; `assets/feedback-ids.json` now also has title, address and reading minutes |
| Documentation | `tools/feedback-worker/README.md`, `wrangler.toml` comments, `CHANGELOG.md` |

### Database changes (additive; existing votes are untouched)

**`events`**: one row per counted event.
- **Primary key:** a deduplication key (SHA-256 hash).
- **Columns:**
  - kind; content id, type and technology (all taken from the site catalogue);
  - day and time;
  - hashed visitor and session ids; Clerk user id when signed in;
  - source, referrer host, utm source/medium/campaign;
  - device category; active seconds; scroll depth.
- **Indexes:** `(day, kind)` and `(content_id, day)`.

**`totals`**: per-content counters for public display (views, reads, bookmarks, quiz starts and completions, shares).

**`marks`**: who bookmarked what, one row per visitor and page.

**`visitors`**: the first day each hashed visitor was seen, used for returning visitors.

## How the counts stay honest
**View:** recorded when the page is first actually visible.
- Cards on the home page or in lists are never counted as views.
- It counts once per page per 30-minute session.
- URL variations (query strings, `#sections`, `/index.html`) map to the same content id, because the id comes from the build, not the URL.

**Engaged read:**
- **Threshold:** 30 seconds of active time and 60% of the content scrolled. Short pages (under 3 minutes) and Tech Shot articles need 12 seconds and 50%.
- **Active time:** counts only while the tab is visible and the reader has scrolled, typed or moved the pointer within the last minute.
- **Limits:** at most once per page per session.
- **Wording:** the dashboard says plainly that this signals attention, not that the article was read or understood.

**Reading time and scroll completion:** sent once when the reader leaves (`sendBeacon`). The server keeps the highest value for that view.

**Deduplication:**
- Each event has a deduplication key, so a retried request or a reload can't count twice.
- Counters change only when the event row was inserted, in the same transaction.
- **Bookmarks** are a set: adding twice counts once, and removing never goes below zero.

**Not counted:**
- crawlers and headless or automated browsers (by user agent and `navigator.webdriver`);
- Do Not Track and Global Privacy Control;
- browsers that opted out on `/privacy/`, and the administrator's browser;
- `ADMIN_USERS`;
- local development, because the Worker only accepts mitechshots.com origins.

**Rate limits:**
- 60 event requests a minute per network address (hashed);
- at most 10 counted views of one page per address per day.

**Not stored:** IP addresses, names, emails, resume content or free text. Only hashes of random browser ids are kept, the referrer as a host name, and the device as a category.

## Tests (local Worker with a local D1 database, headless Edge)
**API: 25 of 25 passed.**
- **Counting:** first view; reload in the same session ignored; new session counted; second visitor counted.
- **Not counted:** crawler, headless browser and Global Privacy Control; unknown origin refused (403); unknown content id ignored; bad visitor id refused (400).
- **Engaged reads:** counted once per session; reading time keeps the maximum.
- **Bookmarks:** add twice and remove twice give the right count.
- **Retries:** a share retried with the same id counts once; an action without an id is ignored.
- **Quizzes and roadmaps:** quiz starts and completions counted; a roadmap start counts once per visitor.
- **Inflation cap:** the per-address daily view cap holds at 10.
- **Trending:** falls back when there isn't enough data.
- **Admin report:**
  - refused without a key, or with the wrong key;
  - per-article rows equal the counters, and the KPI total equals the sum of public counters;
  - sources (Google, LinkedIn) and device classified correctly;
  - filters work.
- **Feedback votes:** still work, and "likes" equal the Yes votes.

**Browser: 20 of 20 passed.**
- **Reading a long guide:** the view is recorded when the page is visible; no engaged read at first; an engaged read after 30 s and 60%; reading time and depth saved on leaving the page.
- **Home page:** counted as its own view, without counting the article cards.
- **Same-session reload:** still one view; the counts show on the guide ("1 view · 1 engaged read").
- **Other checks:**
  - a guide bookmark is recorded;
  - a URL with utm tags and `#section` maps to one id;
  - a phone browser adds a second view as a LinkedIn mobile session;
  - a Tech Shot day page view is counted;
  - a headless browser with its default user agent is not counted;
  - public counts equal the database.
- **Admin dashboard:** shows KPIs, excludes the administrator's browser, and doesn't count admin visits.

**Visual checks:**
- counts beside the guide's reading time;
- Trending on desktop and mobile, above "Recently published";
- dashboard tiles, charts with tooltips, and tables.

**Site checks:**
- the SEO audit is unchanged: 0 errors, `/privacy/` added to the sitemap, `/admin/` noindex and disallowed;
- the build is repeatable.

**Performance:**
- `site.js` grows by about 19 KB (about 6 KB compressed).
- Per page: one small `POST` for the view, one `GET` for the counts, and one beacon when leaving. Requests are batched and asynchronous, and the page doesn't wait for any of them.
- No data is sent on scroll or mouse movement; those only update numbers in memory.

## Cost estimate (Cloudflare free plan: 100,000 Worker requests a day; D1 5 million rows read and 100,000 rows written a day, 5 GB)
**Per page view:** about 3.5 Worker requests, including the existing feedback vote count, and about 9–10 D1 rows written (indexes and rate limits included). Assumes 5 page views per monthly active user.

| Monthly active users | Page views a day | Worker requests a day | D1 rows written a day | Storage growth | Cost |
|---|---|---|---|---|---|
| 5,000 | ~830 | ~3,000 | ~8,000 | ~12 MB a month | free |
| 10,000 | ~1,700 | ~6,000 | ~16,000 | ~25 MB a month | free |
| 50,000 | ~8,300 | ~29,000 | ~80,000 | ~120 MB a month | free on average, but busy days would pass the 100,000-writes limit |

**What happens at the limit:** counting stops for the rest of that day (UTC). Nothing breaks and nothing is billed. Pages still load, and counts simply don't move.

**At around 50,000 users,** the options are:
- the Workers Paid plan, **US$5 a month**, which includes 50 million rows written a month. Not done: it needs your approval.
- trimming writes: dropping the per-address view cap row, or the end-of-page summary.

**Storage:** 5 GB lasts years at these rates. A clean-up job for raw events older than 13 months can be added later.

## Google Analytics 4
**Audit:** GA4 is not configured. The site uses GoatCounter (cookieless) and now the first-party counts above. The GA4 code is in place but switched off.

**To turn it on (free):**
1. At analytics.google.com, create a property, then **Data streams → Web**, with `https://mitechshots.com`. Copy the measurement id (`G-XXXXXXXXXX`).
2. Set `GA4_ID = 'G-XXXXXXXXXX'` in `tools/analytics.py`, then rebuild and push.
3. Visitors then see a small consent notice, and GA4 loads only after **Allow analytics**. The privacy page updates itself to describe it.
4. In GA4, go to **Admin → Custom definitions** and add event-scoped dimensions `content_id`, `content_type` and `tech`.

**What it sends:**
- **Events:** `article_view`, `article_engaged_read`, `article_share_click`, `article_like`, `article_bookmark`, `quiz_completed`, `roadmap_started`, `resume_builder_click`.
- **Page views:** sent once by GA4's own config; no manual page views, so nothing is duplicated.
- **Parameters:** content ids and categories only. Google signals and ad personalisation are off.

**Legal note (not legal advice):**
- GA4 uses cookies, so the consent notice is needed for visitors in the UK and EU.
- The first-party counter keeps a random id in local storage. It is disclosed on `/privacy/`, can be switched off there, and respects Do Not Track and Global Privacy Control. If you want the strictest reading of EU rules, it can be made consent-based as well.

## Blockers and decisions for you
1. **Deploy (needs your approval):**
   - apply the database migration;
   - set the `ADMIN_KEY` secret;
   - deploy the Worker;
   - then push the site.

   The site part must not go live before the Worker. Otherwise pages send events to an endpoint that doesn't exist yet. Nothing breaks, but those visits aren't counted.
2. **Administrator key:** I can generate a random key and set it. You keep it, for example in a password manager; it is never committed.
3. **GA4:** optional. Send me the measurement id if you want it.
4. **Accounts:** Clerk is still on its development instance, so "signed-in accounts" stays near zero until production keys are set up.
