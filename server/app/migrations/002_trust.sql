-- Security and trust. The rules that matter most are triggers, so a mistake in the program cannot skip them.

ALTER TABLE businesses ADD COLUMN status TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'approved', 'suspended'));
ALTER TABLE businesses ADD COLUMN status_reason TEXT NOT NULL DEFAULT '';
UPDATE businesses SET status = 'approved' WHERE is_demo = 1;

-- Only an approved business can have a live agent or a live number.
CREATE TRIGGER live_version_needs_approval BEFORE UPDATE OF status ON versions
WHEN NEW.status = 'live' AND (SELECT status FROM businesses WHERE id = NEW.business_id) <> 'approved' BEGIN
  SELECT RAISE(ABORT, 'This business is not approved, so nothing can go live.');
END;
CREATE TRIGGER new_live_version_needs_approval BEFORE INSERT ON versions
WHEN NEW.status = 'live' AND (SELECT status FROM businesses WHERE id = NEW.business_id) <> 'approved' BEGIN
  SELECT RAISE(ABORT, 'This business is not approved, so nothing can go live.');
END;
CREATE TRIGGER live_number_needs_approval BEFORE UPDATE OF status, business_id ON phone_numbers
WHEN NEW.status = 'live' AND (SELECT status FROM businesses WHERE id = NEW.business_id) <> 'approved' BEGIN
  SELECT RAISE(ABORT, 'This business is not approved, so nothing can go live.');
END;
CREATE TRIGGER new_live_number_needs_approval BEFORE INSERT ON phone_numbers
WHEN NEW.status = 'live' AND (SELECT status FROM businesses WHERE id = NEW.business_id) <> 'approved' BEGIN
  SELECT RAISE(ABORT, 'This business is not approved, so nothing can go live.');
END;

-- A new name needs a new approval.
CREATE TRIGGER new_name_needs_approval AFTER UPDATE OF name ON businesses
WHEN NEW.name <> OLD.name AND OLD.status = 'approved' BEGIN
  UPDATE businesses SET status = 'pending', status_reason = 'The name changed from ' || OLD.name WHERE id = NEW.id;
END;

-- When approval ends, everything live stops in the same step. Nothing restarts by itself.
CREATE TRIGGER stop_when_not_approved AFTER UPDATE OF status ON businesses WHEN NEW.status <> 'approved' BEGIN
  UPDATE phone_numbers SET status = 'reserved', version_id = NULL WHERE business_id = NEW.id AND status = 'live';
  UPDATE versions SET status = 'paused' WHERE business_id = NEW.id AND status = 'live';
END;
CREATE TRIGGER sign_out_when_suspended AFTER UPDATE OF status ON businesses WHEN NEW.status = 'suspended' BEGIN
  DELETE FROM sessions WHERE user_id IN (SELECT id FROM users WHERE business_id = NEW.id);
END;

-- What happened, and who did it. No names of callers and no full phone numbers. It has no links to other
-- tables, so it stays when an account is deleted. The note can be emptied then, and nothing else can change.
CREATE TABLE history (
  id INTEGER PRIMARY KEY,
  at TEXT NOT NULL,
  user_id INTEGER,
  business_id INTEGER,
  what TEXT NOT NULL,
  detail TEXT NOT NULL DEFAULT ''
) STRICT;
CREATE TRIGGER history_stays BEFORE DELETE ON history BEGIN SELECT RAISE(ABORT, 'The history cannot be removed.'); END;
CREATE TRIGGER history_is_fixed BEFORE UPDATE ON history
WHEN NEW.detail <> '' OR NEW.id <> OLD.id OR NEW.at <> OLD.at OR NEW.what <> OLD.what OR NEW.user_id IS NOT OLD.user_id OR NEW.business_id IS NOT OLD.business_id BEGIN
  SELECT RAISE(ABORT, 'The history cannot be changed.');
END;

-- Unclear words in an agent's job. The fingerprint covers the exact content and the business name, so any edit needs a new decision.
CREATE TABLE reviews (
  id INTEGER PRIMARY KEY,
  business_id INTEGER NOT NULL REFERENCES businesses (id),
  fingerprint TEXT NOT NULL,
  agent TEXT NOT NULL,
  problems TEXT NOT NULL CHECK (json_valid(problems)),
  status TEXT NOT NULL DEFAULT 'waiting' CHECK (status IN ('waiting', 'allowed', 'refused')),
  reason TEXT NOT NULL DEFAULT '',
  at TEXT NOT NULL,
  UNIQUE (business_id, fingerprint)
) STRICT;

-- Numbers that calls may be passed to, once someone there has typed back a code. Nothing adds rows until stage 5.
CREATE TABLE verified_numbers (
  business_id INTEGER NOT NULL REFERENCES businesses (id),
  phone TEXT NOT NULL CHECK (phone GLOB '+[1-9]*'),
  verified_at TEXT NOT NULL,
  PRIMARY KEY (business_id, phone)
) STRICT;
CREATE TRIGGER changed_number_is_not_verified AFTER UPDATE OF contact_phone ON businesses WHEN NEW.contact_phone IS NOT OLD.contact_phone BEGIN
  DELETE FROM verified_numbers WHERE business_id = NEW.id AND phone = OLD.contact_phone;
END;

ALTER TABLE calls ADD COLUMN forgotten_at TEXT;

-- Two-step sign-in for admins. The last code used is remembered, so each one works once.
ALTER TABLE users ADD COLUMN totp_secret TEXT;
ALTER TABLE users ADD COLUMN totp_last INTEGER NOT NULL DEFAULT 0;

-- From the public page. The sender's address is only for the daily limit, and is cleared after a day.
CREATE TABLE reports (
  id INTEGER PRIMARY KEY,
  at TEXT NOT NULL,
  about TEXT NOT NULL,
  kind TEXT NOT NULL CHECK (kind IN ('private details', 'pretending', 'threats or money', 'other')),
  text TEXT NOT NULL,
  contact TEXT NOT NULL DEFAULT '',
  sender TEXT,
  closed_at TEXT,
  reason TEXT NOT NULL DEFAULT ''
) STRICT;
CREATE INDEX reports_by_sender ON reports (sender, at);

DELETE FROM sessions WHERE area = 'admin';  -- admins who are signed in now have not used a second step

-- Judges and visitors use demo businesses. Those keep their name, and never hold a real phone number.
CREATE TRIGGER demo_keeps_its_name BEFORE UPDATE OF name ON businesses WHEN OLD.is_demo = 1 AND NEW.name <> OLD.name BEGIN
  SELECT RAISE(ABORT, 'A demo business keeps its name.');
END;
CREATE TRIGGER demo_numbers_only_for_demos BEFORE UPDATE OF business_id ON phone_numbers
WHEN NEW.business_id IS NOT NULL AND NEW.is_demo <> (SELECT is_demo FROM businesses WHERE id = NEW.business_id) BEGIN
  SELECT RAISE(ABORT, 'Only a demo business can have a demo number, and only a demo number.');
END;
CREATE TRIGGER new_demo_numbers_only_for_demos BEFORE INSERT ON phone_numbers
WHEN NEW.business_id IS NOT NULL AND NEW.is_demo <> (SELECT is_demo FROM businesses WHERE id = NEW.business_id) BEGIN
  SELECT RAISE(ABORT, 'Only a demo business can have a demo number, and only a demo number.');
END;
