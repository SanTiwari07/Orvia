-- An approved business keeps answering under its approved name while a new one waits for a decision.

ALTER TABLE businesses ADD COLUMN wanted_name TEXT NOT NULL DEFAULT '';
ALTER TABLE businesses ADD COLUMN name_refused TEXT NOT NULL DEFAULT '';
ALTER TABLE businesses ADD COLUMN old_names TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(old_names));

-- The only way to a new name is through wanted_name, which an admin has to approve.
DROP TRIGGER new_name_needs_approval;
CREATE TRIGGER new_name_needs_approval BEFORE UPDATE OF name ON businesses
WHEN NEW.name <> OLD.name AND OLD.status = 'approved' AND OLD.is_demo = 0 AND NEW.name <> OLD.wanted_name BEGIN
  SELECT RAISE(ABORT, 'An approved business keeps its name until an admin approves the new one.');
END;
CREATE TRIGGER demo_asks_for_no_name BEFORE UPDATE OF wanted_name ON businesses WHEN OLD.is_demo = 1 AND NEW.wanted_name <> '' BEGIN
  SELECT RAISE(ABORT, 'A demo business keeps its name.');
END;
