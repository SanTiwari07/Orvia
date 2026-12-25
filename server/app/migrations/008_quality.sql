-- What admins see about a call: how fast it answered, in two parts, and what went wrong.
-- "words" is until the AI's first words. typical_ms and slowest_ms are until the first sound, or for a phone call until the words went to Twilio.
ALTER TABLE calls ADD COLUMN words_typical_ms INTEGER;
ALTER TABLE calls ADD COLUMN words_slowest_ms INTEGER;
ALTER TABLE calls ADD COLUMN trouble TEXT NOT NULL DEFAULT '';

-- A code read out to the number that calls are passed to. Only a fingerprint is kept, for ten minutes and five tries.
CREATE TABLE number_codes (
  business_id INTEGER PRIMARY KEY REFERENCES businesses (id),
  phone TEXT NOT NULL,
  fingerprint TEXT NOT NULL,
  tries INTEGER NOT NULL,
  expires_at TEXT NOT NULL
) STRICT;
