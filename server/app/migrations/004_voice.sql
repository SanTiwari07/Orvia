-- Preview calls, and staying inside the free limits.

-- Every request to the free AI, counted before it is sent. Only the time is kept.
CREATE TABLE ai_requests (at TEXT NOT NULL) STRICT;
CREATE INDEX ai_requests_at ON ai_requests (at);

-- A service that told us a limit is reached. We do not ask it again before this time.
CREATE TABLE paused (service TEXT PRIMARY KEY CHECK (service IN ('ai', 'speech')), since TEXT NOT NULL, until TEXT NOT NULL, why TEXT NOT NULL) STRICT;

-- A pass opens one live connection, once, for one signed-in person. Only its fingerprint is kept.
CREATE TABLE call_passes (
  fingerprint TEXT PRIMARY KEY,
  user_id INTEGER NOT NULL REFERENCES users (id) ON DELETE CASCADE,
  version_id INTEGER NOT NULL REFERENCES versions (id) ON DELETE CASCADE,
  call_id TEXT REFERENCES calls (id) ON DELETE CASCADE,
  expires_at TEXT NOT NULL
) STRICT;
