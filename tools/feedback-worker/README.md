# MiTechShots feedback API

Stores the "Was this helpful?" Yes/No votes for every page in one shared database. It runs on Cloudflare's free plan:
Workers (100,000 requests a day) and D1 (5 GB). Nothing here is paid.

## How it works
- **What the page does:** the page (`tools/share.py`, `feedback()`) asks this Worker for the counts. It sends a vote and only
  shows "Thanks" once the Worker confirms the vote was saved. If saving fails, the page rolls the count back and offers "Try again".
- **One vote per visitor per page:** enforced by `UNIQUE (content_id, visitor)`. Votes are written with one atomic upsert.
  Counts are computed from the rows, so they can't drift.
- **Anonymous visitors:** the browser keeps a random id (`localStorage.mt_vid`). Only a salted hash of it is stored.
- **Signed-in visitors:** Clerk session tokens are verified against Clerk's public keys. Signed-in visitors are counted per
  account, and an earlier anonymous vote from the same browser is merged into the account's vote.
- **Content ids:** come from the canonical page address. `https://mitechshots.com/` and `/index.html` are both `homepage`.
  Query strings and #fragments are ignored. The build writes the valid ids to `assets/feedback-ids.json`, and the Worker
  refuses any other id. Content type and technology are taken from that list, not from the browser.
- **Protection:**
  - Only requests from mitechshots.com are accepted.
  - Rate limits: 30 writes a minute per network address and 12 per visitor.
  - Size and format checks on every request.
  - Every response is sent with `Cache-Control: no-store`.
  - Failed writes are logged to Workers Logs.
- **Statistics:** `/v1/stats` returns aggregate counts only, with no visitor data. The Promote page (`/promote/`) shows them
  by page, content type and technology.

## Readership analytics (`src/analytics.js`, `migrations/0002_analytics.sql`)
The same Worker and database also count page views, engaged reads and learning actions. The page side is in `tools/analytics.py`.
- **Endpoints:** `POST /v1/events` (batched, `text/plain`, also used by `navigator.sendBeacon`), `GET /v1/counts?ids=`, `GET /v1/trending`
  and `GET /v1/admin/report` (needs `Authorization: Bearer <ADMIN_KEY>`).
- **No double counting:** every event has a deduplication key, which is the primary key of `events`.
  - A view or an engaged read counts once per page per 30-minute session.
  - A roadmap start counts once per visitor.
  - Every other action counts once per client event id, so a retried request can't count twice.
  - Counters in `totals` move only when the event row was really inserted (`changes() = 1` in the same transaction).
- **Not counted:**
  - crawlers and automated browsers (by user agent), Do Not Track and Global Privacy Control;
  - browsers that opted out on `/privacy/`, and the administrator's browser;
  - `ADMIN_USERS`, and origins not on the allow-list (which excludes local development);
  - more than 10 views of one page from one network address in a day.
- **Public counts** read one row from `totals`. Trending runs one indexed query and is cached in the Worker for 10 minutes.
- **Stored privately:** visitor and session ids are salted hashes. The referrer is kept as a host name only, the device as a category, and no IP address is stored.

Deploy the analytics part (after the first deploy below):
```
npx wrangler d1 migrations apply mitechshots-feedback --remote     # adds events, totals, marks, visitors (existing votes untouched)
npx wrangler secret put ADMIN_KEY                                   # a long random string; keep it in a password manager
npx wrangler deploy
```

## Deploy (once)
```
cd tools/feedback-worker
npx wrangler login                                   # opens the browser; free Cloudflare account
npx wrangler d1 create mitechshots-feedback          # copy the database_id it prints into wrangler.toml
npx wrangler d1 migrations apply mitechshots-feedback --remote
npx wrangler secret put VID_SALT                     # paste a long random string (e.g. python -c "import secrets;print(secrets.token_hex(32))")
npx wrangler deploy                                  # prints https://mitechshots-feedback.<your-subdomain>.workers.dev
```
Then set `FEEDBACK_API` in `tools/share.py` to that address, rebuild the site and push.

## Check the data
```
npx wrangler d1 execute mitechshots-feedback --remote --command "SELECT content_id, vote, COUNT(*) FROM feedback GROUP BY 1, 2"
```

## Local testing
Create `.dev.vars` (not committed) with SITE, ALLOWED_ORIGINS, VID_SALT and, optionally, RATE_IP, CLERK_ISSUER and
CLERK_JWKS_URL. Then run:
```
npx wrangler d1 migrations apply mitechshots-feedback --local
npx wrangler dev --port 8787
MT_FEEDBACK_API=http://127.0.0.1:8787 python tools/build_site.py .
```
