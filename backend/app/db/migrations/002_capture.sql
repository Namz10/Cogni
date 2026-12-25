-- Page capture runs one small step per status poll. A lease stops two polls doing the same step.
ALTER TABLE reading_sessions
  ADD COLUMN lease_until TIMESTAMPTZ,
  ADD COLUMN extract_attempts INTEGER NOT NULL DEFAULT 0,
  ADD COLUMN rejected_count INTEGER NOT NULL DEFAULT 0,
  ADD COLUMN capture_note TEXT CHECK (capture_note IN ('nothing_for_question','nothing_found','unreadable','ai_paused','ai_failed')),
  ADD COLUMN retake_request JSONB;

ALTER TABLE page_assets
  ADD COLUMN created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  ADD COLUMN position INTEGER,                              -- place in the submitted PDF, from 1
  ADD COLUMN attempts INTEGER NOT NULL DEFAULT 0,           -- Document AI submissions
  ADD COLUMN extracted BOOLEAN NOT NULL DEFAULT FALSE;      -- the Archivist has read this page

CREATE UNIQUE INDEX ix_pages_once ON page_assets(session_id, page_no) WHERE status IN ('uploaded','parsing','parsed');
