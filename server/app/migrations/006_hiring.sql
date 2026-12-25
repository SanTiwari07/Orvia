-- Hiring: how far the owner got, and what happened to the last run of safety checks.

ALTER TABLE agents ADD COLUMN step INTEGER NOT NULL DEFAULT 6 CHECK (step BETWEEN 1 AND 8);  -- agents made before this have a complete job
ALTER TABLE agents ADD COLUMN removed_at TEXT;
ALTER TABLE versions ADD COLUMN check_trouble TEXT NOT NULL DEFAULT '';  -- why a run stopped early, in words an owner can read
ALTER TABLE follow_ups ADD COLUMN done_at TEXT;

-- A pass is for one thing only, so one for speaking a job description can never open a call.
ALTER TABLE call_passes ADD COLUMN purpose TEXT NOT NULL DEFAULT 'call' CHECK (purpose IN ('call', 'dictation', 'browser'));

-- Made-up numbers from the range that is set aside for examples. Only demo businesses can hold them.
CREATE TRIGGER removed_agents_stay_quiet BEFORE UPDATE OF status ON versions
WHEN NEW.status = 'live' AND (SELECT removed_at FROM agents WHERE id = NEW.agent_id) IS NOT NULL BEGIN
  SELECT RAISE(ABORT, 'This agent was removed.');
END;
