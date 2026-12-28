-- The end of a reading is a choice now: check it, talk about it, or read on. Only a check that was asked for is waited for.
ALTER TABLE reading_sessions ADD COLUMN checking BOOLEAN NOT NULL DEFAULT TRUE;

-- A check no longer needs a sentence to finish. `takeaway` and `recap` stay for what readers wrote before 29 December 2026.
DO $$
DECLARE rule TEXT;
BEGIN
  SELECT conname INTO STRICT rule FROM pg_constraint
    WHERE conrelid = 'reading_sessions'::regclass AND contype = 'c' AND pg_get_constraintdef(oid) LIKE '%takeaway%';
  EXECUTE format('ALTER TABLE reading_sessions DROP CONSTRAINT %I', rule);
END $$;

-- The question that waits at a place in a book. One row for each place a reader stopped at.
CREATE TABLE hooks (
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  book_id TEXT NOT NULL REFERENCES books(id) ON DELETE CASCADE,
  after_page INTEGER NOT NULL CHECK (after_page > 0),
  picks JSONB NOT NULL DEFAULT '[]',    -- the best first: [{question, quote, page_no}]
  context TEXT,                         -- what they were written from, as a hash, so they are written again only if that changed
  made INTEGER NOT NULL DEFAULT 0,
  lease_until TIMESTAMPTZ,
  at INTEGER NOT NULL DEFAULT 0,        -- which one is being asked now
  shown_at TIMESTAMPTZ,                 -- when that one was last put in front of the reader
  guess TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY (user_id, book_id, after_page)
);
CREATE INDEX ix_hooks_book ON hooks(book_id);

-- A browser that agreed to be called back. Only its push service can deliver, and only it can read what we send.
CREATE TABLE push_devices (
  endpoint TEXT PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  p256dh TEXT NOT NULL,
  auth TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ix_push_user ON push_devices(user_id);

-- When to call this reader back, and how often we already did for the place they stopped at.
CREATE TABLE nudges (
  user_id TEXT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
  session_id TEXT NOT NULL REFERENCES reading_sessions(id) ON DELETE CASCADE,
  sent INTEGER NOT NULL DEFAULT 0,
  due_at TIMESTAMPTZ
);
CREATE INDEX ix_nudges_due ON nudges(due_at) WHERE due_at IS NOT NULL;
CREATE INDEX ix_nudges_session ON nudges(session_id);
