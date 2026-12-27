-- Talking to Axo. Nothing here points at pages, ideas or verdicts: Axo has never read the book.
CREATE TABLE talks (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  title TEXT NOT NULL,
  book_id TEXT REFERENCES books(id) ON DELETE SET NULL,  -- only so the shelf and the talk can point at each other
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX ix_talks_reader ON talks(user_id, updated_at DESC);

-- Turn n is what the reader said, then what Axo said back. So Axo can never go first.
CREATE TABLE talk_turns (
  talk_id TEXT NOT NULL REFERENCES talks(id) ON DELETE CASCADE,
  n INTEGER NOT NULL CHECK (n >= 0),
  who TEXT NOT NULL CHECK (who IN ('reader', 'axo')),
  text TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY (talk_id, n, who)
);

-- A check no longer asks questions. Sessions left waiting for an answer go on to their results.
UPDATE reading_sessions SET state = 'sealing', version = version + 1 WHERE state = 'probing';
