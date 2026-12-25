-- "Talk to it yourself": a pass can belong to a visitor who is not signed in. A pass lasts 30 seconds, so none is worth keeping.
DROP TABLE call_passes;
CREATE TABLE call_passes (
  fingerprint TEXT PRIMARY KEY,
  user_id INTEGER REFERENCES users (id) ON DELETE CASCADE,
  visitor TEXT,
  version_id INTEGER NOT NULL REFERENCES versions (id) ON DELETE CASCADE,
  call_id TEXT REFERENCES calls (id) ON DELETE CASCADE,
  expires_at TEXT NOT NULL,
  CHECK ((user_id IS NULL) <> (visitor IS NULL))
) STRICT;
