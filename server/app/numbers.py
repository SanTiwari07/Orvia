"""Phone numbers: checked, stored in full international format, and shown the usual local way."""
import sqlite3
from datetime import datetime, timedelta

import phonenumbers
from phonenumbers import PhoneNumberFormat as Format, PhoneNumberType as Kind

from . import history
from .db import stamp, transaction
from .spoken import join


class BadNumber(ValueError):
    pass


def to_international(typed: str, country: str = "IN") -> str:
    try:
        number = phonenumbers.parse(typed, country)
    except phonenumbers.NumberParseException:
        number = None
    if not number or not phonenumbers.is_valid_number(number):
        raise BadNumber("Enter a full phone number, such as +91 98765 43210.")
    return phonenumbers.format_number(number, Format.E164)


_ORDINARY = (Kind.FIXED_LINE, Kind.MOBILE, Kind.FIXED_LINE_OR_MOBILE, Kind.VOIP)
_COSTS_EXTRA = (Kind.PREMIUM_RATE, Kind.SHARED_COST)
_SATELLITE = (870, 881, 882, 883)


def _countries(regions: list[str]) -> str:
    from phonenumbers import geocoder  # large, and only needed for this message
    names = [geocoder.country_name_for_number(phonenumbers.example_number(r), "en") for r in regions]
    return join([f"the {n}" if n.startswith("United") else n for n in names], "or")


def for_transfer(db: sqlite3.Connection, typed: str, countries: list[str]) -> str:
    """A number that calls may be passed to, in full. We pay for these calls, so only ordinary numbers in the chosen countries are taken."""
    try:
        number = phonenumbers.parse(typed, "IN")
    except phonenumbers.NumberParseException:
        raise BadNumber("Enter a full phone number, such as +91 98765 43210.") from None
    if number.country_code in _SATELLITE:
        raise BadNumber("Calls can't be passed to a satellite phone. Use an ordinary mobile or landline.")
    stored, kind = to_international(typed), phonenumbers.number_type(number)
    if kind in _COSTS_EXTRA:
        raise BadNumber("This number costs extra to call, so calls can't be passed to it. Use an ordinary mobile or landline.")
    if phonenumbers.region_code_for_number(number) not in countries:
        raise BadNumber(f"Calls can only be passed to numbers in {_countries(countries)}.")
    if kind not in _ORDINARY:
        raise BadNumber("Use an ordinary mobile or landline number.")
    if db.execute("SELECT 1 FROM phone_numbers WHERE number = ?", (stored,)).fetchone():
        raise BadNumber("This number is answered by an agent, so the two would call each other. Use a person's number.")
    return stored


def is_verified(db: sqlite3.Connection, business_id: int, phone: str | None) -> bool:
    return bool(phone and db.execute("SELECT 1 FROM verified_numbers WHERE business_id = ? AND phone = ?", (business_id, phone)).fetchone())


def can_transfer(db: sqlite3.Connection, business_id: int, phone: str | None, countries: list[str]) -> bool:
    """Checked at the start of every call, whatever was allowed when the number was saved."""
    try:
        return is_verified(db, business_id, phone) and for_transfer(db, phone, countries) == phone
    except BadNumber:
        return False


def or_none(typed: str | None) -> str | None:
    """A caller's number in full, or None when they hid it."""
    try:
        return to_international(typed or "")
    except BadNumber:
        return None


def region(number: str) -> str:
    return phonenumbers.region_code_for_number(phonenumbers.parse(number)) or ""


def was_forwarded(db: sqlite3.Connection, ours: str, forwarded_from: str, now: datetime) -> None:
    """The only proof that forwarding works: a real call that came through it."""
    if number := or_none(forwarded_from):
        db.execute("UPDATE phone_numbers SET forwarded_from = ?, forwarded_at = ? WHERE number = ?", (number, stamp(now), ours))


def show(number: str) -> str:
    return phonenumbers.format_number(phonenumbers.parse(number), Format.INTERNATIONAL)


def last_four(number: str | None) -> str:
    return f"ends in {number[-4:]}" if number else "Unknown"


REST = timedelta(days=30)  # a returned number waits, so old callers do not reach a new business


def reserve(db: sqlite3.Connection, business_id: int, now: datetime, user: int | None = None) -> sqlite3.Row | None:
    """Takes one free number in a single step, so two owners can never get the same one. Demo businesses only get demo numbers."""
    with transaction(db):
        row = db.execute("UPDATE phone_numbers SET status = 'reserved', business_id = :b WHERE id = (SELECT id FROM phone_numbers WHERE status = 'free' "
                         "AND is_demo = (SELECT is_demo FROM businesses WHERE id = :b) ORDER BY id LIMIT 1) RETURNING *", {"b": business_id}).fetchone()
        if row:
            history.add(db, now, "Number reserved", user=user, business=business_id, detail=f"Ends in {row['number'][-4:]}")
        return row


def make_demo(db: sqlite3.Connection) -> None:
    """Makes sure a demo business can get a number. These come from the range that is set aside for examples, so they reach nobody."""
    with transaction(db):
        if db.execute("SELECT 1 FROM phone_numbers WHERE is_demo = 1 AND status = 'free'").fetchone():
            return
        used = {r["number"] for r in db.execute("SELECT number FROM phone_numbers WHERE is_demo = 1")}
        new = next((n for area in (415, 212, 312) for i in range(100, 200) if (n := f"+1{area}5550{i}") not in used), None)
        if new:
            db.execute("INSERT INTO phone_numbers (number, provider, is_demo) VALUES (?, 'demo', 1)", (new,))


def release(db: sqlite3.Connection, business_id: int, number_id: int, now: datetime, user: int | None = None) -> bool:
    with transaction(db):
        return _release(db, business_id, number_id, now, user)


def _release(db: sqlite3.Connection, business_id: int, number_id: int, now: datetime, user: int | None) -> bool:
    was = db.execute("SELECT version_id FROM phone_numbers WHERE id = ? AND business_id = ?", (number_id, business_id)).fetchone()
    row = db.execute("UPDATE phone_numbers SET status = 'resting', business_id = NULL, version_id = NULL, rests_until = ? WHERE id = ? AND business_id = ? RETURNING number", (stamp(now + REST), number_id, business_id)).fetchone()
    if row:
        if was["version_id"]:  # an agent that no number reaches is not live
            db.execute("UPDATE versions SET status = 'paused' WHERE id = ? AND status = 'live' AND NOT EXISTS (SELECT 1 FROM phone_numbers WHERE version_id = versions.id AND status = 'live')", (was["version_id"],))
        history.add(db, now, "Number returned", user=user, business=business_id, detail=f"Ends in {row['number'][-4:]}")
    return bool(row)


def release_all(db: sqlite3.Connection, business_id: int, now: datetime) -> None:
    for row in db.execute("SELECT id FROM phone_numbers WHERE business_id = ?", (business_id,)).fetchall():
        _release(db, business_id, row["id"], now, None)


def wake(db: sqlite3.Connection, now: datetime) -> None:
    db.execute("UPDATE phone_numbers SET status = 'free', rests_until = NULL WHERE status = 'resting' AND rests_until <= ?", (stamp(now),))
