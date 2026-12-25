-- Retelling, the student, Seal and review.
ALTER TABLE reading_sessions
  ADD COLUMN retold_at TIMESTAMPTZ,                         -- the reader finished their retelling
  ADD COLUMN retell_note TEXT CHECK (retell_note IN ('speech_failed','no_speech','not_judged','ai_paused')),
  ADD COLUMN judge_attempts INTEGER NOT NULL DEFAULT 0,
  ADD COLUMN probe_ideas JSONB NOT NULL DEFAULT '[]',       -- idea ids the student will ask about, in order
  ADD COLUMN recap TEXT;                                    -- "Previously, in your words", written once at Seal

-- Audio waits here only until it is transcribed, and is deleted in the transaction that saves the words.
CREATE TABLE audio_chunks (
  session_id TEXT NOT NULL REFERENCES reading_sessions(id) ON DELETE CASCADE,
  seq INTEGER NOT NULL CHECK (seq BETWEEN 0 AND 11),
  data BYTEA NOT NULL,
  claimed_until TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  PRIMARY KEY (session_id, seq)
);
CREATE INDEX ix_audio_age ON audio_chunks(created_at);

-- For the student's turns: what it said it understood, and exactly what it was shown.
ALTER TABLE utterances
  ADD COLUMN understanding TEXT,
  ADD COLUMN context JSONB;

-- The idea in the reader's language, when that isn't English.
ALTER TABLE ideas ADD COLUMN text_local TEXT;
