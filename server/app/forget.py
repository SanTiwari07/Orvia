"""Removing people from our records: old calls by themselves, one caller, or a whole account when the owner asks.

What stays is the date, length, outcome, service and cost of a call. None of it points to a person.
Deleted text is overwritten in the file, because connections use secure_delete and the log is emptied here.
"""
import json
import sqlite3
from datetime import datetime, timedelta

import phonenumbers

from . import history, numbers, private
from .db import stamp, transaction

GONE = "Removed"
KEPT_DETAILS = ("service", "minutes", "starts_at", "from", "move")
DID = {"book_appointment": "Booked an appointment", "change_appointment": "Moved an appointment", "open_ticket": "Opened a ticket", "take_message": "Left a message"}


_FREE_TEXT = (("actions", "details", "{}"), ("follow_ups", "wants", GONE), ("tickets", "issue", GONE))


def _wipe_log(db: sqlite3.Connection) -> None:
    db.execute("PRAGMA wal_checkpoint(TRUNCATE)").fetchall()


def _forget_call(db: sqlite3.Connection, call_id: str, now: datetime) -> None:
    """Everything except the names on appointments, which may still be to come."""
    did = [DID[r["action"]] for r in db.execute("SELECT action FROM actions WHERE call_id = ? AND decision = 'saved' ORDER BY id", (call_id,)) if r["action"] in DID]
    for row in db.execute("SELECT id, details, decision FROM actions WHERE call_id = ?", (call_id,)).fetchall():
        kept = {k: v for k, v in json.loads(row["details"]).items() if k in KEPT_DETAILS} if row["decision"] == "saved" else {}
        db.execute("UPDATE actions SET details = ?, result = NULL WHERE id = ?", (json.dumps(kept), row["id"]))
    db.execute("DELETE FROM transcripts WHERE call_id = ?", (call_id,))
    db.execute("UPDATE follow_ups SET name = NULL, phone = NULL, wants = ?, status = 'done' WHERE call_id = ?", (GONE, call_id))
    db.execute("UPDATE tickets SET name = ?, phone = NULL, issue = ?, order_number = NULL, status = 'done' WHERE call_id = ?", (GONE, GONE, call_id))
    db.execute("UPDATE calls SET caller = NULL, visitor = NULL, provider_id = NULL, result = coalesce(?, result), forgotten_at = ? WHERE id = ?", ("; ".join(did) or None, stamp(now), call_id))


def demo_call(db: sqlite3.Connection, call_id: str, now: datetime) -> None:
    """A visitor tried an agent. Nothing they said is kept, and the time they booked is free for the next one. Their hidden address stays, to count their calls."""
    with transaction(db):
        visitor = db.execute("SELECT visitor FROM calls WHERE id = ?", (call_id,)).fetchone()["visitor"]
        _forget_call(db, call_id, now)
        db.execute("DELETE FROM appointment_slots WHERE appointment_id IN (SELECT id FROM appointments WHERE call_id = ?)", (call_id,))
        db.execute("DELETE FROM appointments WHERE call_id = ?", (call_id,))
        db.execute("UPDATE calls SET visitor = ? WHERE id = ?", (visitor, call_id))
    _wipe_log(db)


def old(db: sqlite3.Connection, now: datetime, days: int) -> int:
    """Runs every hour. Returns how many calls were cleaned."""
    for call in db.execute("SELECT id FROM calls WHERE audience = 'demo' AND forgotten_at IS NULL AND started_at < ?", (stamp(now - timedelta(hours=1)),)).fetchall():
        demo_call(db, call["id"], now)  # the program stopped before it could
    with transaction(db):
        calls = db.execute("SELECT c.id FROM calls c LEFT JOIN transcripts t ON t.call_id = c.id WHERE c.forgotten_at IS NULL AND (c.started_at < ? OR t.delete_after < ?)", (stamp(now - timedelta(days=days)), stamp(now))).fetchall()
        for call in calls:
            _forget_call(db, call["id"], now)
        db.execute("UPDATE appointments SET name = ?, phone = NULL WHERE name <> ? AND starts_at < ? AND call_id IN (SELECT id FROM calls WHERE forgotten_at IS NOT NULL)", (GONE, GONE, stamp(now)))
        db.execute("DELETE FROM sign_in_failures WHERE at < ?", (stamp(now - timedelta(days=1)),))
    _wipe_log(db)
    return len(calls)


# One caller ----------------------------------------------------------------------------------------

def _involved(db: sqlite3.Connection, business: int, phone: str) -> tuple[list[str], list[str]]:
    """Calls from this number or about it, and calls where it was only said out loud."""
    digits = str(phonenumbers.parse(phone).national_number)
    calls = [r["id"] for r in db.execute(
        "SELECT id FROM calls c WHERE business_id = :b AND (caller = :p OR EXISTS (SELECT 1 FROM appointments x WHERE x.call_id = c.id AND x.phone = :p) OR EXISTS (SELECT 1 FROM follow_ups x WHERE x.call_id = c.id AND x.phone = :p) "
        "OR EXISTS (SELECT 1 FROM tickets x WHERE x.call_id = c.id AND x.phone = :p) OR EXISTS (SELECT 1 FROM actions x WHERE x.call_id = c.id AND instr(x.details, :p) > 0))", {"b": business, "p": phone})]
    said = []
    for row in db.execute("SELECT call_id, lines FROM transcripts WHERE business_id = ?", (business,)):
        lines = [private.said_digits(text) for _, text in json.loads(row["lines"])]
        theirs = "".join(private.said_digits(text) for who, text in json.loads(row["lines"]) if who == "caller")  # a number can be said over two turns
        if row["call_id"] not in calls and any(digits in x for x in (*lines, theirs)):
            said.append(row["call_id"])
    for table, column, _ in _FREE_TEXT:
        said += [r["call_id"] for r in db.execute(f"SELECT call_id, {column} AS text FROM {table} WHERE business_id = ?", (business,)) if digits in private.said_digits(r["text"]) and r["call_id"] not in (*calls, *said)]
    return calls, said


def _forget_mentions(db: sqlite3.Connection, call_id: str, phone: str) -> None:
    """The number was in someone else's call. Their own name and booking stay."""
    db.execute("DELETE FROM transcripts WHERE call_id = ?", (call_id,))
    for table, column, instead in _FREE_TEXT:
        for r in db.execute(f"SELECT id, {column} AS text FROM {table} WHERE call_id = ?", (call_id,)).fetchall():
            if str(phonenumbers.parse(phone).national_number) in private.said_digits(r["text"]):
                db.execute(f"UPDATE {table} SET {column} = ? WHERE id = ?", (instead, r["id"]))


def _marks(ids: list) -> str:
    return ",".join("?" * len(ids))


def find_caller(db: sqlite3.Connection, business: int, phone: str, now: datetime) -> dict:
    """What would be deleted, so the owner can see it first."""
    calls, said = _involved(db, business, phone)
    coming = db.execute(f"SELECT count(*) FROM appointments WHERE status = 'booked' AND starts_at >= ? AND call_id IN ({_marks(calls)})", (stamp(now), *calls)).fetchone()[0]
    return {"calls": len(calls), "coming_appointments": coming, "orders": db.execute("SELECT count(*) FROM orders WHERE business_id = ? AND phone = ?", (business, phone)).fetchone()[0], "mentions": len(said)}


def delete_caller(db: sqlite3.Connection, business: int, phone: str, user: int, now: datetime) -> dict:
    with transaction(db):
        found = find_caller(db, business, phone, now)
        calls, said = _involved(db, business, phone)
        for call in calls:
            _forget_call(db, call, now)
        db.execute(f"DELETE FROM appointment_slots WHERE business_id = ? AND starts_at >= ? AND appointment_id IN (SELECT id FROM appointments WHERE call_id IN ({_marks(calls)}))", (business, stamp(now), *calls))
        db.execute(f"UPDATE appointments SET name = ?, phone = NULL, status = CASE WHEN starts_at >= ? THEN 'cancelled' ELSE status END WHERE call_id IN ({_marks(calls)})", (GONE, stamp(now), *calls))
        db.execute("DELETE FROM orders WHERE business_id = ? AND phone = ?", (business, phone))
        for call in said:
            _forget_mentions(db, call, phone)
        if any(found.values()):
            history.add(db, now, "Caller deleted", user=user, business=business, detail=f"{found['calls']} calls, {found['coming_appointments']} coming appointments, {found['orders']} orders, {found['mentions']} other conversations")
    _wipe_log(db)
    return found


# The whole account ---------------------------------------------------------------------------------

def delete_account(db: sqlite3.Connection, business: int, user: int, now: datetime) -> None:
    """Everything the business has. Its numbers rest, and the history keeps only that it was here and was deleted."""
    with transaction(db):
        t = db.execute("SELECT count(*) AS calls, coalesce(sum(seconds), 0) AS seconds, coalesce(sum(phone_micros + speech_micros + ai_micros), 0) AS cost FROM usage WHERE business_id = ?", (business,)).fetchone()
        for person in db.execute("SELECT email FROM users WHERE business_id = ?", (business,)).fetchall():
            db.execute("DELETE FROM sign_in_failures WHERE instr(key, ?) > 0", (person["email"].lower(),))
        numbers.release_all(db, business, now)
        db.execute("DELETE FROM access_log WHERE call_id IN (SELECT id FROM calls WHERE business_id = ?)", (business,))
        for table in ("transcripts", "usage", "follow_ups", "tickets", "actions", "appointment_slots", "appointments", "calls", "check_runs", "versions", "agents", "orders", "reviews", "verified_numbers", "number_codes", "users"):
            db.execute(f"DELETE FROM {table} WHERE business_id = ?", (business,))
        db.execute("DELETE FROM businesses WHERE id = ?", (business,))
        db.execute("UPDATE history SET detail = '' WHERE business_id = ? AND detail <> ''", (business,))
        history.add(db, now, "Account deleted", user=user, business=business, detail=f"{t['calls']} calls, {round(t['seconds'] / 60)} minutes, cost ${t['cost'] / 1_000_000:.2f}")
    _wipe_log(db)
