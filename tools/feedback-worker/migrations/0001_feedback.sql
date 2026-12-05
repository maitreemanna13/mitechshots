-- MiTechShots feedback votes (Cloudflare D1). One row per content item and visitor; counts are computed from the rows,
-- so a vote change can never leave a counter out of step.
CREATE TABLE IF NOT EXISTS feedback (
  id            INTEGER PRIMARY KEY AUTOINCREMENT,              -- feedback id
  content_id    TEXT NOT NULL,                                  -- stable id: "homepage", "spark-databricks-reference", ...
  content_type  TEXT NOT NULL,                                  -- guide, roadmap, quiz, dailyq, post, cert, ... (from the site catalogue)
  tech          TEXT NOT NULL DEFAULT '',                       -- technology (from the site catalogue)
  vote          TEXT NOT NULL CHECK (vote IN ('up', 'down')),
  visitor       TEXT NOT NULL,                                  -- 'a:<salted hash of the anonymous id>' or 'u:<Clerk user id>'
  user_id       TEXT,                                           -- Clerk user id when signed in
  comment       TEXT,                                           -- optional
  created_at    TEXT NOT NULL,
  updated_at    TEXT NOT NULL,
  UNIQUE (content_id, visitor)                                  -- one vote per content item per identity
);
CREATE INDEX IF NOT EXISTS feedback_content ON feedback (content_id);

-- fixed-window rate limiting (per network address and per identity)
CREATE TABLE IF NOT EXISTS rate (
  k    TEXT PRIMARY KEY,
  win  INTEGER NOT NULL,
  n    INTEGER NOT NULL
);
