-- Free books that a reader asked for by name. One copy, shared by everyone who reads it.
CREATE TABLE works (
  slug TEXT PRIMARY KEY,                -- pg-1342, or ws-hi- and a hash
  title TEXT NOT NULL,
  author TEXT NOT NULL,
  lang TEXT NOT NULL,
  lens TEXT NOT NULL CHECK (lens IN ('absorb', 'story')),
  source_url TEXT NOT NULL,
  sittings INTEGER NOT NULL CHECK (sittings > 0),
  words INTEGER NOT NULL CHECK (words > 0),
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- One sitting. The text is there from the start. Its ideas are found a little ahead of the first reader.
CREATE TABLE work_parts (
  slug TEXT NOT NULL REFERENCES works(slug) ON DELETE CASCADE,
  n INTEGER NOT NULL CHECK (n > 0),
  chapter TEXT,
  chapter_part INTEGER NOT NULL,
  chapter_parts INTEGER NOT NULL,
  pages JSONB NOT NULL,                 -- two pages, each a list of paragraphs
  words INTEGER NOT NULL,
  prepared JSONB,                       -- {ideas, keyterms, rejected_count, trace}
  attempts INTEGER NOT NULL DEFAULT 0,
  lease_until TIMESTAMPTZ,
  PRIMARY KEY (slug, n)
);
