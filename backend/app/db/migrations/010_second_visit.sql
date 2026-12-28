-- When a finished book is read again, its place counts from here (books.last_page). Empty for a first reading.
ALTER TABLE books ADD COLUMN begun_at TIMESTAMPTZ;
-- What a reader said they would do, once they have answered whether they did.
ALTER TABLE reading_sessions ADD COLUMN action_done BOOLEAN;
