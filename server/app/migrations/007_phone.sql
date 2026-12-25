-- Real calls through Twilio.

-- A number is shown as forwarded only after a real call came through it.
ALTER TABLE phone_numbers ADD COLUMN forwarded_from TEXT;
ALTER TABLE phone_numbers ADD COLUMN forwarded_at TEXT;

-- What admins see about a call's quality. Milliseconds from the caller's last word to the agent's first.
ALTER TABLE calls ADD COLUMN replies INTEGER NOT NULL DEFAULT 0;
ALTER TABLE calls ADD COLUMN typical_ms INTEGER;
ALTER TABLE calls ADD COLUMN slowest_ms INTEGER;
ALTER TABLE calls ADD COLUMN interruptions INTEGER NOT NULL DEFAULT 0;
