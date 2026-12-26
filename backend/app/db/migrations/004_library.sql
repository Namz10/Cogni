-- Books that come with Cogni, and a link between today's session and an idea kept from another book.
ALTER TABLE books ADD COLUMN library_slug TEXT;
CREATE UNIQUE INDEX ix_books_library_once ON books(user_id, library_slug) WHERE library_slug IS NOT NULL;

ALTER TABLE reading_sessions ADD COLUMN spark JSONB;  -- {idea_id, relation, line}
