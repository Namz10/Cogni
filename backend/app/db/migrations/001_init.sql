-- cogni_spec_v2.md section 12, ported to Postgres.
-- Dropped: jobs (client-driven state machine) and idempotency_keys (client_request_id is unique instead).
-- Added: parse_cache, auth_attempts, reading_sessions.client_request_id and keyterms.

CREATE TABLE users (
  id TEXT PRIMARY KEY,
  handle TEXT NOT NULL UNIQUE,
  pw_hash TEXT,
  tz TEXT NOT NULL,
  speak_lang TEXT NOT NULL DEFAULT 'en-IN',
  day_cutoff_hours INTEGER NOT NULL DEFAULT 4 CHECK (day_cutoff_hours BETWEEN 0 AND 6),
  floor_pages INTEGER NOT NULL DEFAULT 2 CHECK (floor_pages > 0),
  goal_pages INTEGER NOT NULL DEFAULT 10,
  scheduler TEXT NOT NULL DEFAULT 'fsrs' CHECK (scheduler IN ('fsrs','ladder')),
  review_cap INTEGER NOT NULL DEFAULT 8 CHECK (review_cap BETWEEN 4 AND 20),
  is_demo BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CHECK (goal_pages >= floor_pages),
  CHECK (is_demo OR pw_hash IS NOT NULL)
);

CREATE TABLE auth_sessions (
  token_hash TEXT PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  expires_at TIMESTAMPTZ NOT NULL
);

-- Per-address throttle for login, register and demo. Stores a keyed hash, never the address.
CREATE TABLE auth_attempts (
  id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  ip_hash TEXT NOT NULL,
  kind TEXT NOT NULL CHECK (kind IN ('login','register','demo')),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE books (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  title TEXT NOT NULL,
  author TEXT,
  total_pages INTEGER CHECK (total_pages > 0),
  book_lang TEXT NOT NULL DEFAULT 'en-IN',
  lens TEXT NOT NULL CHECK (lens IN ('absorb','hunt','story')),
  hunt_question TEXT,
  status TEXT NOT NULL DEFAULT 'reading' CHECK (status IN ('reading','finished','paused','quit')),
  quit_reason TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CHECK (lens <> 'hunt' OR hunt_question IS NOT NULL)
);

CREATE TABLE reading_sessions (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  book_id TEXT NOT NULL REFERENCES books(id) ON DELETE CASCADE,
  client_request_id TEXT,
  page_from INTEGER NOT NULL CHECK (page_from > 0),
  page_to INTEGER NOT NULL,
  pages_counted INTEGER NOT NULL CHECK (pages_counted >= 0),
  verified_pages INTEGER NOT NULL DEFAULT 0 CHECK (verified_pages >= 0),
  is_reread BOOLEAN NOT NULL DEFAULT FALSE,
  lens TEXT NOT NULL CHECK (lens IN ('absorb','hunt','story')),
  hunt_question TEXT,
  keyterms JSONB NOT NULL DEFAULT '[]',
  local_day DATE NOT NULL,
  state TEXT NOT NULL CHECK (state IN
    ('logged','capturing','retelling','judging','probing','sealing','sealed')),
  takeaway TEXT,
  action_line TEXT,
  open_question TEXT,
  version INTEGER NOT NULL DEFAULT 0,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  sealed_at TIMESTAMPTZ,
  UNIQUE (user_id, client_request_id),
  CHECK (page_to >= page_from),
  CHECK (lens <> 'hunt' OR hunt_question IS NOT NULL),
  CHECK (state <> 'sealed' OR takeaway IS NOT NULL)
);

CREATE TABLE page_assets (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  session_id TEXT NOT NULL REFERENCES reading_sessions(id) ON DELETE CASCADE,
  page_no INTEGER NOT NULL CHECK (page_no > 0),
  path TEXT,
  sha256 TEXT NOT NULL,
  remote_job_id TEXT,
  status TEXT NOT NULL DEFAULT 'uploaded'
    CHECK (status IN ('uploaded','parsing','parsed','failed','purged')),
  ocr_text TEXT,
  purge_after TIMESTAMPTZ NOT NULL
);

-- Keyed by user as well as content, so one reader's page text can never be served to another.
CREATE TABLE parse_cache (
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  sha256 TEXT NOT NULL,
  book_lang TEXT NOT NULL,
  ocr_json JSONB NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  expires_at TIMESTAMPTZ NOT NULL,
  PRIMARY KEY (user_id, sha256, book_lang),
  CHECK (expires_at <= created_at + INTERVAL '24 hours')
);

CREATE TABLE ideas (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  book_id TEXT NOT NULL REFERENCES books(id) ON DELETE CASCADE,
  session_id TEXT NOT NULL REFERENCES reading_sessions(id) ON DELETE CASCADE,
  text TEXT NOT NULL,
  quote TEXT,
  page_no INTEGER,
  origin TEXT NOT NULL CHECK (origin IN ('page','own_words')),
  kind TEXT NOT NULL,
  importance INTEGER NOT NULL CHECK (importance BETWEEN 1 AND 3),
  in_queue BOOLEAN NOT NULL DEFAULT FALSE,
  cue TEXT NOT NULL,
  answer_terms JSONB NOT NULL DEFAULT '[]',
  verify_score DOUBLE PRECISION,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  deleted_at TIMESTAMPTZ,
  CHECK (origin <> 'page' OR (quote IS NOT NULL AND page_no IS NOT NULL))
);

CREATE TABLE idea_memory (
  idea_id TEXT PRIMARY KEY REFERENCES ideas(id) ON DELETE CASCADE,
  card_json JSONB NOT NULL,
  ladder_step INTEGER NOT NULL DEFAULT 0,
  due_at TIMESTAMPTZ NOT NULL,
  version INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE utterances (
  id TEXT PRIMARY KEY,
  session_id TEXT NOT NULL REFERENCES reading_sessions(id) ON DELETE CASCADE,
  idea_id TEXT REFERENCES ideas(id) ON DELETE SET NULL,
  role TEXT NOT NULL CHECK (role IN ('reader','student','listener')),
  seq INTEGER NOT NULL,
  text TEXT NOT NULL,
  lang TEXT,
  input TEXT NOT NULL CHECK (input IN ('voice','typed','generated')),
  UNIQUE (session_id, seq)
);

CREATE TABLE verdicts (
  id TEXT PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  session_id TEXT NOT NULL REFERENCES reading_sessions(id) ON DELETE CASCADE,
  idea_id TEXT NOT NULL REFERENCES ideas(id) ON DELETE CASCADE,
  label TEXT NOT NULL CHECK (label IN
    ('recalled','partial','contradicted','absent','unsure',
     'recalled_after_cue','still_contradicted','could_not_answer')),
  probabilities_json JSONB,
  threshold DOUBLE PRECISION,
  transcript_excerpt TEXT,
  evidence_note TEXT,
  source TEXT NOT NULL CHECK (source IN ('initial','probe','override')),
  is_current BOOLEAN NOT NULL DEFAULT TRUE,
  override_note TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- Append-only: the source of truth that idea_memory is rebuilt from.
CREATE TABLE review_events (
  id TEXT PRIMARY KEY,
  idea_id TEXT NOT NULL REFERENCES ideas(id) ON DELETE CASCADE,
  session_id TEXT REFERENCES reading_sessions(id) ON DELETE SET NULL,
  previous_event_id TEXT REFERENCES review_events(id) ON DELETE SET NULL,
  verdict TEXT NOT NULL,
  probabilities JSONB,
  cued BOOLEAN NOT NULL,
  rating INTEGER CHECK (rating BETWEEN 1 AND 4),
  model TEXT,
  threshold DOUBLE PRECISION,
  override_note TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  idempotency_key TEXT NOT NULL UNIQUE
);

CREATE FUNCTION refuse_review_event_update() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  -- Foreign keys may null a reference when its parent is deleted. Nothing else may change.
  IF (to_jsonb(NEW) - 'session_id' - 'previous_event_id') IS DISTINCT FROM (to_jsonb(OLD) - 'session_id' - 'previous_event_id')
     OR (NEW.session_id IS NOT NULL AND NEW.session_id IS DISTINCT FROM OLD.session_id)
     OR (NEW.previous_event_id IS NOT NULL AND NEW.previous_event_id IS DISTINCT FROM OLD.previous_event_id) THEN
    RAISE EXCEPTION 'review_events is append-only';
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER review_events_append_only BEFORE UPDATE ON review_events
  FOR EACH ROW EXECUTE FUNCTION refuse_review_event_update();

CREATE TABLE day_plans (
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  local_day DATE NOT NULL,
  plan_json JSONB NOT NULL,
  PRIMARY KEY (user_id, local_day)
);

CREATE TABLE relays (                   -- P2, unused in v1
  token_hash TEXT PRIMARY KEY,
  user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  idea_id TEXT NOT NULL REFERENCES ideas(id) ON DELETE CASCADE,
  listener_lang TEXT NOT NULL,
  audio_path TEXT,
  question TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  used_at TIMESTAMPTZ,
  expires_at TIMESTAMPTZ NOT NULL,
  revoked_at TIMESTAMPTZ
);

-- user_id becomes NULL when an account is deleted: its spend must still count towards the global cap.
CREATE TABLE api_calls (
  id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  user_id TEXT REFERENCES users(id) ON DELETE SET NULL,
  session_id TEXT REFERENCES reading_sessions(id) ON DELETE SET NULL,
  purpose TEXT NOT NULL,
  product TEXT NOT NULL,
  units DOUBLE PRECISION,
  est_inr DOUBLE PRECISION NOT NULL CHECK (est_inr >= 0),
  latency_ms INTEGER,
  status INTEGER,                       -- NULL while in flight; 0 for a timeout or dropped connection
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE agent_traces (
  id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  session_id TEXT NOT NULL REFERENCES reading_sessions(id) ON DELETE CASCADE,
  agent TEXT NOT NULL,
  step INTEGER NOT NULL,
  tool TEXT,
  summary TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX ix_auth_user      ON auth_sessions(user_id);
CREATE INDEX ix_auth_attempts  ON auth_attempts(ip_hash, kind, created_at);
CREATE INDEX ix_books_user     ON books(user_id);
CREATE INDEX ix_sessions_day   ON reading_sessions(user_id, local_day);
CREATE INDEX ix_sessions_book  ON reading_sessions(book_id);
CREATE INDEX ix_pages_session  ON page_assets(session_id);
CREATE INDEX ix_pages_purge    ON page_assets(purge_after) WHERE ocr_text IS NOT NULL OR path IS NOT NULL;
CREATE INDEX ix_ideas_book     ON ideas(user_id, book_id) WHERE deleted_at IS NULL;
CREATE INDEX ix_ideas_queue    ON ideas(user_id) WHERE deleted_at IS NULL AND in_queue;
CREATE INDEX ix_ideas_session  ON ideas(session_id);
CREATE UNIQUE INDEX ix_verdicts_curr ON verdicts(session_id, idea_id) WHERE is_current;
CREATE INDEX ix_events_idea    ON review_events(idea_id, created_at);
CREATE INDEX ix_due            ON idea_memory(due_at);
CREATE INDEX ix_api_session    ON api_calls(session_id);
CREATE INDEX ix_api_spend      ON api_calls(created_at, user_id);
CREATE INDEX ix_traces_session ON agent_traces(session_id);
