-- What Jugnu searches: one vector for each passage of a part, as 768 32-bit numbers. For Cogni's own four books too, so no foreign key.
CREATE TABLE part_vectors (
  slug TEXT NOT NULL,
  n INTEGER NOT NULL,
  vectors BYTEA NOT NULL,
  PRIMARY KEY (slug, n)
);

-- Pages added to ask about. They start no check, and the photo itself is never stored. The text goes after 24 hours.
CREATE TABLE doubt_pages (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  book_id TEXT NOT NULL REFERENCES books(id) ON DELETE CASCADE,
  page_no INTEGER NOT NULL CHECK (page_no > 0),
  sha256 TEXT NOT NULL,
  position INTEGER,                     -- place in the submitted PDF, from 1
  remote_job_id TEXT,
  status TEXT NOT NULL CHECK (status IN ('reading', 'ready', 'failed')),
  page_text TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  purge_after TIMESTAMPTZ NOT NULL DEFAULT now() + INTERVAL '24 hours'
);
CREATE INDEX ix_doubt_pages_book ON doubt_pages(user_id, book_id);
CREATE INDEX ix_doubt_pages_purge ON doubt_pages(purge_after);

-- A doubt and its answer. Of the page itself, only the short line the answer rests on is kept.
CREATE TABLE doubts (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  book_id TEXT NOT NULL REFERENCES books(id) ON DELETE CASCADE,
  kind TEXT NOT NULL,
  question TEXT NOT NULL,
  answer TEXT NOT NULL,
  found BOOLEAN NOT NULL,               -- false for a fixed reply
  quote TEXT,
  page_no INTEGER,
  sitting INTEGER,                      -- where in a library book it was asked, so "even simpler" sees the same pages and no more
  spot INTEGER[],                       -- page and paragraph that were tapped
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ix_doubts_book ON doubts(user_id, book_id, created_at DESC);
