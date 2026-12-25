-- Every row that belongs to a business stores its business id. The paired foreign keys below
-- stop a row of one business from ever pointing at a row of another. Times are UTC, in ISO format.

CREATE TABLE businesses (
  id INTEGER PRIMARY KEY,
  name TEXT NOT NULL CHECK (length(trim(name)) > 0),
  timezone TEXT NOT NULL DEFAULT 'Asia/Kolkata',
  currency TEXT NOT NULL DEFAULT 'INR',
  contact_name TEXT,
  contact_phone TEXT CHECK (contact_phone IS NULL OR contact_phone GLOB '+[1-9]*'),
  is_demo INTEGER NOT NULL DEFAULT 0 CHECK (is_demo IN (0, 1)),
  created_at TEXT NOT NULL
) STRICT;

CREATE TABLE users (
  id INTEGER PRIMARY KEY,
  business_id INTEGER REFERENCES businesses (id),
  email TEXT NOT NULL UNIQUE COLLATE NOCASE,
  password TEXT NOT NULL,
  role TEXT NOT NULL CHECK (role IN ('owner', 'admin')),
  created_at TEXT NOT NULL,
  CHECK ((role = 'owner') = (business_id IS NOT NULL))
) STRICT;

-- Only a fingerprint of each session is kept, so a stolen database cannot be used to sign in.
CREATE TABLE sessions (
  token_hash TEXT PRIMARY KEY,
  user_id INTEGER NOT NULL REFERENCES users (id) ON DELETE CASCADE,
  area TEXT NOT NULL CHECK (area IN ('owner', 'admin')),
  expires_at TEXT NOT NULL
) STRICT;

CREATE TABLE sign_in_failures (key TEXT NOT NULL, at TEXT NOT NULL) STRICT;
CREATE INDEX sign_in_failures_key ON sign_in_failures (key, at);

CREATE TABLE agents (
  id INTEGER PRIMARY KEY,
  business_id INTEGER NOT NULL REFERENCES businesses (id),
  created_at TEXT NOT NULL,
  UNIQUE (id, business_id)
) STRICT;

CREATE TABLE versions (
  id INTEGER PRIMARY KEY,
  business_id INTEGER NOT NULL,
  agent_id INTEGER NOT NULL,
  number INTEGER NOT NULL,
  content TEXT NOT NULL CHECK (json_valid(content)),
  status TEXT NOT NULL DEFAULT 'draft' CHECK (status IN ('draft', 'facts approved', 'checking', 'failed', 'passed', 'live', 'paused', 'retired')),
  created_at TEXT NOT NULL,
  UNIQUE (agent_id, number),
  UNIQUE (id, business_id),
  FOREIGN KEY (agent_id, business_id) REFERENCES agents (id, business_id)
) STRICT;
CREATE UNIQUE INDEX one_live_version ON versions (agent_id) WHERE status IN ('live', 'paused');

CREATE TRIGGER content_is_locked_after_draft BEFORE UPDATE OF content, number, agent_id ON versions
WHEN OLD.status <> 'draft' BEGIN
  SELECT RAISE(ABORT, 'This version is locked. Save the change as a new version.');
END;

CREATE TABLE check_runs (
  id INTEGER PRIMARY KEY,
  business_id INTEGER NOT NULL,
  version_id INTEGER NOT NULL,
  check_id TEXT NOT NULL,
  attempt INTEGER NOT NULL,
  passed INTEGER NOT NULL CHECK (passed IN (0, 1)),
  evidence TEXT NOT NULL,
  at TEXT NOT NULL,
  UNIQUE (version_id, check_id, attempt),
  FOREIGN KEY (version_id, business_id) REFERENCES versions (id, business_id)
) STRICT;

CREATE TABLE phone_numbers (
  id INTEGER PRIMARY KEY,
  number TEXT NOT NULL UNIQUE CHECK (number GLOB '+[1-9]*'),
  provider TEXT NOT NULL,
  provider_id TEXT,
  is_demo INTEGER NOT NULL DEFAULT 0 CHECK (is_demo IN (0, 1)),
  status TEXT NOT NULL DEFAULT 'free' CHECK (status IN ('free', 'reserved', 'live', 'resting')),
  business_id INTEGER REFERENCES businesses (id),
  version_id INTEGER,
  rests_until TEXT,
  CHECK ((status IN ('reserved', 'live')) = (business_id IS NOT NULL)),
  CHECK ((status = 'live') = (version_id IS NOT NULL)),
  FOREIGN KEY (version_id, business_id) REFERENCES versions (id, business_id)
) STRICT;

CREATE TABLE calls (
  id TEXT PRIMARY KEY,
  business_id INTEGER NOT NULL,
  version_id INTEGER NOT NULL,
  channel TEXT NOT NULL CHECK (channel IN ('preview', 'browser', 'phone', 'test')),
  audience TEXT NOT NULL DEFAULT 'business' CHECK (audience IN ('business', 'demo', 'judge')),
  provider_id TEXT UNIQUE,
  caller TEXT,
  visitor TEXT,
  started_at TEXT NOT NULL,
  ended_at TEXT,
  outcome TEXT CHECK (outcome IN ('done', 'transferred', 'message', 'answered', 'left', 'error')),
  result TEXT,
  UNIQUE (id, business_id),
  FOREIGN KEY (version_id, business_id) REFERENCES versions (id, business_id)
) STRICT;
CREATE INDEX calls_by_business ON calls (business_id, started_at);

CREATE TABLE transcripts (
  call_id TEXT PRIMARY KEY,
  business_id INTEGER NOT NULL,
  lines TEXT NOT NULL CHECK (json_valid(lines)),
  delete_after TEXT NOT NULL,
  FOREIGN KEY (call_id, business_id) REFERENCES calls (id, business_id)
) STRICT;

-- Every request the AI makes is written down, including the ones that were refused.
-- The unique key is only filled in for saved actions, so the same one cannot be saved twice.
CREATE TABLE actions (
  id INTEGER PRIMARY KEY,
  business_id INTEGER NOT NULL,
  call_id TEXT NOT NULL,
  action TEXT NOT NULL,
  details TEXT NOT NULL CHECK (json_valid(details)),
  decision TEXT NOT NULL,
  result TEXT,
  unique_key TEXT UNIQUE,
  at TEXT NOT NULL,
  CHECK ((decision = 'saved') = (unique_key IS NOT NULL)),
  FOREIGN KEY (call_id, business_id) REFERENCES calls (id, business_id)
) STRICT;
CREATE INDEX actions_by_call ON actions (call_id);

CREATE TABLE follow_ups (
  id INTEGER PRIMARY KEY,
  business_id INTEGER NOT NULL,
  call_id TEXT NOT NULL,
  name TEXT,
  phone TEXT,
  wants TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'done')),
  at TEXT NOT NULL,
  FOREIGN KEY (call_id, business_id) REFERENCES calls (id, business_id)
) STRICT;

-- Money is in millionths of a dollar, as whole numbers, so nothing is lost to rounding.
CREATE TABLE usage (
  call_id TEXT PRIMARY KEY,
  business_id INTEGER NOT NULL,
  seconds INTEGER NOT NULL DEFAULT 0,
  phone_micros INTEGER NOT NULL DEFAULT 0,
  speech_micros INTEGER NOT NULL DEFAULT 0,
  ai_micros INTEGER NOT NULL DEFAULT 0,
  ai_model TEXT,
  prices_from TEXT NOT NULL,
  FOREIGN KEY (call_id, business_id) REFERENCES calls (id, business_id)
) STRICT;

CREATE TABLE daily_use (
  day TEXT NOT NULL,
  kind TEXT NOT NULL,
  amount INTEGER NOT NULL,
  PRIMARY KEY (day, kind)
) STRICT;

CREATE TABLE access_log (
  id INTEGER PRIMARY KEY,
  admin_id INTEGER NOT NULL REFERENCES users (id),
  call_id TEXT NOT NULL REFERENCES calls (id),
  reason TEXT NOT NULL CHECK (length(trim(reason)) >= 10),
  at TEXT NOT NULL
) STRICT;

CREATE TABLE appointments (
  id INTEGER PRIMARY KEY,
  business_id INTEGER NOT NULL,
  call_id TEXT NOT NULL,
  service TEXT NOT NULL,
  starts_at TEXT NOT NULL,
  minutes INTEGER NOT NULL,
  name TEXT NOT NULL,
  phone TEXT,
  status TEXT NOT NULL DEFAULT 'booked' CHECK (status IN ('booked', 'cancelled')),
  FOREIGN KEY (call_id, business_id) REFERENCES calls (id, business_id)
) STRICT;

-- One row for each half hour of an appointment. The primary key means a slot can be booked only once.
CREATE TABLE appointment_slots (
  business_id INTEGER NOT NULL REFERENCES businesses (id),
  starts_at TEXT NOT NULL,
  appointment_id INTEGER NOT NULL REFERENCES appointments (id) ON DELETE CASCADE,
  PRIMARY KEY (business_id, starts_at)
) STRICT;

CREATE TABLE orders (
  id INTEGER PRIMARY KEY,
  business_id INTEGER NOT NULL REFERENCES businesses (id),
  number TEXT NOT NULL,
  name TEXT NOT NULL,
  phone TEXT NOT NULL,
  status TEXT NOT NULL,
  UNIQUE (business_id, number)
) STRICT;

CREATE TABLE tickets (
  id INTEGER PRIMARY KEY,
  business_id INTEGER NOT NULL,
  call_id TEXT NOT NULL,
  order_number TEXT,
  issue TEXT NOT NULL,
  name TEXT NOT NULL,
  phone TEXT,
  status TEXT NOT NULL DEFAULT 'open' CHECK (status IN ('open', 'done')),
  FOREIGN KEY (call_id, business_id) REFERENCES calls (id, business_id)
) STRICT;
