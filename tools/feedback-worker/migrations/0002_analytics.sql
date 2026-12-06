-- MiTechShots readership analytics (Cloudflare D1, same database as the feedback votes).
--
-- events : one row per counted event. The primary key is the deduplication key, so a retried request or a second view of
--          the same page in the same session is ignored by "ON CONFLICT DO NOTHING" and never reaches the counters.
-- totals : running counters per content item, for the public counts (one row read per page).
-- marks  : who has bookmarked what (the public bookmark count is the number of rows; adding twice counts once).
-- visitors: first day each anonymous visitor was seen, for "returning visitors".
--
-- Nothing here identifies a person: visitor and session ids are salted SHA-256 hashes of random browser ids, the referrer is
-- kept as a host name only, and the device is a category (mobile, tablet, desktop), not the user agent.

CREATE TABLE IF NOT EXISTS events (
  id            TEXT PRIMARY KEY,               -- deduplication key (hash), see src/analytics.js
  kind          TEXT NOT NULL,                  -- view, read, share, bookmark, unbookmark, quiz_start, quiz_done, roadmap, resume
  content_id    TEXT NOT NULL,                  -- stable id from the site catalogue (assets/feedback-ids.json)
  content_type  TEXT NOT NULL,
  tech          TEXT NOT NULL DEFAULT '',
  day           TEXT NOT NULL,                  -- YYYY-MM-DD, UTC
  ts            TEXT NOT NULL,                  -- ISO time the server received it
  visitor       TEXT NOT NULL,                  -- salted hash of the anonymous browser id
  session       TEXT NOT NULL,                  -- salted hash of the 30-minute session id
  user_id       TEXT,                           -- Clerk user id when signed in
  source        TEXT NOT NULL DEFAULT '',       -- google, linkedin, other-search, social, referral, internal, direct, or the utm_source
  ref           TEXT NOT NULL DEFAULT '',       -- referrer host name only
  utm_source    TEXT NOT NULL DEFAULT '',
  utm_medium    TEXT NOT NULL DEFAULT '',
  utm_campaign  TEXT NOT NULL DEFAULT '',
  device        TEXT NOT NULL DEFAULT '',       -- mobile, tablet, desktop
  secs          INTEGER NOT NULL DEFAULT 0,     -- active reading seconds (views: updated when the reader leaves)
  depth         INTEGER NOT NULL DEFAULT 0      -- furthest scroll position through the content, percent
);
CREATE INDEX IF NOT EXISTS events_day ON events (day, kind);
CREATE INDEX IF NOT EXISTS events_content ON events (content_id, day);

CREATE TABLE IF NOT EXISTS totals (
  content_id    TEXT PRIMARY KEY,
  views         INTEGER NOT NULL DEFAULT 0,
  reads         INTEGER NOT NULL DEFAULT 0,
  bookmarks     INTEGER NOT NULL DEFAULT 0,
  quiz_starts   INTEGER NOT NULL DEFAULT 0,
  quiz_done     INTEGER NOT NULL DEFAULT 0,
  shares        INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS marks (
  content_id    TEXT NOT NULL,
  visitor       TEXT NOT NULL,
  created_at    TEXT NOT NULL,
  PRIMARY KEY (content_id, visitor)
) WITHOUT ROWID;

CREATE TABLE IF NOT EXISTS visitors (
  visitor       TEXT PRIMARY KEY,
  first_day     TEXT NOT NULL
) WITHOUT ROWID;
