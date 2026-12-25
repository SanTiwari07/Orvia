"""Who may put an agent on the phone: approving and suspending businesses, and going live.

The database has the same rules as triggers. This code gives the reasons in words and writes the history.
"""
import sqlite3
from datetime import datetime

from . import agents, checks, history, scan
from .db import transaction

SHORTEST_REASON = 10
CHANGED = "The owner changed the name while you were looking at it. Load this page again and check the new one."


class Refused(Exception):
    """The text says why, and can be shown to the person as it is."""


def good_reason(text: str) -> str:
    if len(text := text.strip()) < SHORTEST_REASON:
        raise Refused(f"Write a reason of at least {SHORTEST_REASON} characters.")
    return text


def _set(db: sqlite3.Connection, business: int, status: str, reason: str) -> None:
    if not db.execute("UPDATE businesses SET status = ?, status_reason = ? WHERE id = ? RETURNING id", (status, reason, business)).fetchone():
        raise LookupError("No such business")


def approve(db: sqlite3.Connection, business: int, admin: int, now: datetime, seen: str | None = None) -> None:
    """Also lifts a suspension. Nothing restarts: the owner puts each agent live again. `seen` is the name the admin was shown."""
    with transaction(db):
        row = db.execute("SELECT name FROM businesses WHERE id = ?", (business,)).fetchone()
        if row and seen is not None and seen != row["name"]:
            raise Refused(CHANGED)
        _set(db, business, "approved", "")
        history.add(db, now, "Business approved", user=admin, business=business)


def suspend(db: sqlite3.Connection, business: int, admin: int, reason: str, now: datetime) -> None:
    """Signs the owner out, pauses live agents and stops their numbers, all in one step."""
    reason = good_reason(reason)
    with transaction(db):
        _set(db, business, "suspended", reason)
        history.add(db, now, "Business suspended", user=admin, business=business, detail=reason)


def ask_name(db: sqlite3.Connection, business: int, name: str, user: int | None, now: datetime) -> None:
    """The owner wants another name. An approved business keeps the old one until an admin decides, so its numbers keep answering."""
    b = db.execute("SELECT * FROM businesses WHERE id = ?", (business,)).fetchone()
    if name == (b["wanted_name"] or b["name"]):
        return
    if b["status"] != "approved":  # nothing is live, and an admin still has to look at the business itself
        db.execute("UPDATE businesses SET name = ?, wanted_name = '' WHERE id = ?", (name, business))
        history.add(db, now, "Business name changed", user=user, business=business, detail=f"From {b['name']} to {name}")
    elif name == b["name"]:
        db.execute("UPDATE businesses SET wanted_name = '' WHERE id = ?", (business,))
        history.add(db, now, "New name taken back", user=user, business=business, detail=b["wanted_name"])
    else:
        db.execute("UPDATE businesses SET wanted_name = ?, name_refused = '' WHERE id = ?", (name, business))
        history.add(db, now, "New name asked for", user=user, business=business, detail=f"From {b['name']} to {name}")


def decide_name(db: sqlite3.Connection, business: int, admin: int, allow: bool, seen: str, reason: str, now: datetime) -> None:
    """`seen` is the name the admin was shown. The owner may have changed it since. This never lifts a suspension."""
    reason = "" if allow else good_reason(reason)
    with transaction(db):
        b = db.execute("SELECT * FROM businesses WHERE id = ?", (business,)).fetchone()
        if not b:
            raise LookupError("No such business")
        if not seen or seen != b["wanted_name"]:
            raise Refused(CHANGED)
        if allow:
            db.execute("UPDATE businesses SET name = wanted_name, wanted_name = '', old_names = json_insert(old_names, '$[#]', name) WHERE id = ?", (business,))
        else:
            db.execute("UPDATE businesses SET wanted_name = '', name_refused = ? WHERE id = ?", (reason, business))
        history.add(db, now, "New name approved" if allow else "New name refused", user=admin, business=business, detail=f"From {b['name']} to {seen}" if allow else f"{seen}: {reason}")


def decide(db: sqlite3.Connection, review: int, admin: int, allow: bool, reason: str, now: datetime) -> None:
    """An admin's answer about unclear words in a job. It is for those exact words only."""
    reason = good_reason(reason)
    with transaction(db):
        row = db.execute("UPDATE reviews SET status = ?, reason = ? WHERE id = ? RETURNING business_id, agent", ("allowed" if allow else "refused", reason, review)).fetchone()
        if not row:
            raise LookupError("No such review")
        history.add(db, now, "Job allowed" if allow else "Job refused", user=admin, business=row["business_id"], detail=f"{row['agent']}: {reason}")


def _words(db: sqlite3.Connection, business: int, content: agents.Content, now: datetime) -> str:
    """Why these words stop the agent from going live, or nothing."""
    try:
        state = scan.check(db, business, content, now)
    except scan.Blocked as e:
        return f"Take this out first: \"{e.found[0].said}\". {e.found[0].why}"
    if state == "waiting":
        return "Some of this agent's words need a person to look at them. Our team is reading them now. You don't need to do anything."
    return f"Our team can't allow this agent yet: {scan.decision(db, business, content)['reason']}" if state == "refused" else ""


def go_live(db: sqlite3.Connection, business: int, version_id: int, number_id: int, user: int | None, now: datetime) -> str:
    """Connects one checked version to one of the business's own numbers. Returns the number."""
    problem = _words(db, business, agents.read(db, business, version_id), now)  # read again, in case our rules have improved since it was saved
    with transaction(db):
        version = db.execute("SELECT * FROM versions WHERE id = ? AND business_id = ?", (version_id, business)).fetchone()
        if not version:
            raise LookupError("No such version")
        if db.execute("SELECT status FROM businesses WHERE id = ?", (business,)).fetchone()["status"] != "approved":
            raise Refused("We have to approve your business before an agent can answer calls. You don't need to do anything.")
        if problem:
            raise Refused(problem)
        if failing := [r.check.name for r in checks.results(db, business, version_id) if not r.passed]:
            raise Refused(f"Every safety check has to pass first. Still to pass: {', '.join(failing)}.")
        if version["status"] not in ("passed", "paused", "retired", "live"):
            raise Refused("Every safety check has to finish on this exact version first.")
        db.execute("UPDATE versions SET status = 'retired' WHERE agent_id = ? AND business_id = ? AND id <> ? AND status IN ('live', 'paused')", (version["agent_id"], business, version_id))
        db.execute("UPDATE versions SET status = 'live' WHERE id = ?", (version_id,))
        number = db.execute("UPDATE phone_numbers SET status = 'live', version_id = ? WHERE id = ? AND business_id = ? AND status IN ('reserved', 'live') RETURNING number", (version_id, number_id, business)).fetchone()
        if not number:
            raise Refused("Choose one of your own phone numbers first.")
        db.execute("UPDATE phone_numbers SET version_id = ? WHERE status = 'live' AND version_id IN (SELECT id FROM versions WHERE agent_id = ?)", (version_id, version["agent_id"]))  # its other numbers follow
        db.execute("UPDATE agents SET step = 8 WHERE id = ?", (version["agent_id"],))
        history.add(db, now, "Agent went live", user=user, business=business, detail=f"Version {version['number']}, on the number that ends in {number['number'][-4:]}")
        return number["number"]
