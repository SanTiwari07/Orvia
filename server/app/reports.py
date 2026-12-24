"""The public "Report an agent" page. Anyone can write to us, so it has limits, and a person decides what to do."""
import ipaddress
import re
import sqlite3
from datetime import datetime, timedelta

from . import history, numbers, private, trust
from .db import stamp, transaction

KINDS = ("private details", "pretending", "threats or money", "other")
A_DAY, FROM_ONE_PLACE, MOST_A_DAY = timedelta(days=1), 3, 200


class TooMany(Exception):
    """The text can be shown as it is."""


def _place(address: str) -> str:
    """One IPv6 connection has millions of addresses, so its first half counts as one place."""
    try:
        ip = ipaddress.ip_address(address)
    except ValueError:
        return "unknown"
    ip = getattr(ip, "ipv4_mapped", None) or ip
    return str(ipaddress.ip_network(f"{ip}/64", strict=False)) if ip.version == 6 else str(ip)


def send(db: sqlite3.Connection, about: str, kind: str, text: str, contact: str, address: str, now: datetime) -> None:
    place, since = _place(address), stamp(now - A_DAY)
    with transaction(db):
        if db.execute("SELECT count(*) FROM reports WHERE sender = ? AND at > ?", (place, since)).fetchone()[0] >= FROM_ONE_PLACE:
            raise TooMany("You've sent three reports today. You can send more tomorrow.")
        if db.execute("SELECT count(*) FROM reports WHERE at > ?", (since,)).fetchone()[0] >= MOST_A_DAY:
            raise TooMany("We've had too many reports today to take another. Please try again tomorrow.")
        about, text, contact = (private.hide(x)[0] for x in (about, text, contact))
        db.execute("INSERT INTO reports (at, about, kind, text, contact, sender) VALUES (?, ?, ?, ?, ?, ?)", (stamp(now), about, kind, text, contact, place))


def _simple(name: str) -> str:
    return re.sub(r"[\W_]", "", name.lower())


def _businesses(db: sqlite3.Connection, about: str) -> list[dict]:
    """Which business this could be, to save the admin a search. Only admins see it."""
    try:
        found = db.execute("SELECT b.* FROM phone_numbers p JOIN businesses b ON b.id = p.business_id WHERE p.number = ?", (numbers.to_international(about),)).fetchall()
    except numbers.BadNumber:
        said = _simple(about)
        found = [b for b in db.execute("SELECT * FROM businesses") if len(said) > 3 and (said in _simple(b["name"]) or len(_simple(b["name"])) > 3 and _simple(b["name"]) in said)]
    return [{"id": b["id"], "name": b["name"], "status": b["status"]} for b in found[:5]]


def latest(db: sqlite3.Connection) -> list[dict]:
    """Open ones first."""
    rows = db.execute("SELECT * FROM reports ORDER BY closed_at IS NOT NULL, id DESC LIMIT 200").fetchall()
    return [{"id": r["id"], "at": r["at"], "about": r["about"], "kind": r["kind"], "text": r["text"], "contact": r["contact"], "open": not r["closed_at"], "reason": r["reason"], "businesses": _businesses(db, r["about"])} for r in rows]


def close(db: sqlite3.Connection, report: int, admin: int, reason: str, now: datetime) -> None:
    reason = trust.good_reason(reason)
    with transaction(db):
        if not db.execute("UPDATE reports SET closed_at = ?, reason = ? WHERE id = ? RETURNING id", (stamp(now), reason, report)).fetchone():
            raise LookupError("No such report")
        history.add(db, now, "Report closed", user=admin, detail=reason)


def tidy(db: sqlite3.Connection, now: datetime, days: int) -> None:
    """Forgets where reports came from after a day, and what closed ones said after a while."""
    db.execute("UPDATE reports SET sender = NULL WHERE sender IS NOT NULL AND at < ?", (stamp(now - A_DAY),))
    db.execute("DELETE FROM reports WHERE closed_at < ?", (stamp(now - timedelta(days=days)),))
