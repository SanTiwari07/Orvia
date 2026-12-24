"""Phone numbers: checked, stored in full international format, and shown the usual local way."""
import sqlite3
from datetime import datetime, timedelta

import phonenumbers
from phonenumbers import PhoneNumberFormat as Format

from .db import stamp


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


def show(number: str) -> str:
    return phonenumbers.format_number(phonenumbers.parse(number), Format.INTERNATIONAL)


def last_four(number: str | None) -> str:
    return f"ends in {number[-4:]}" if number else "Unknown"


REST = timedelta(days=7)  # a returned number waits, so old callers do not reach a new business


def reserve(db: sqlite3.Connection, business_id: int) -> sqlite3.Row | None:
    """Takes one free number in a single step, so two owners can never get the same one."""
    return db.execute("UPDATE phone_numbers SET status = 'reserved', business_id = ? WHERE id = (SELECT id FROM phone_numbers WHERE status = 'free' ORDER BY id LIMIT 1) RETURNING *", (business_id,)).fetchone()


def release(db: sqlite3.Connection, business_id: int, number_id: int, now: datetime) -> bool:
    row = db.execute("UPDATE phone_numbers SET status = 'resting', business_id = NULL, version_id = NULL, rests_until = ? WHERE id = ? AND business_id = ? RETURNING id", (stamp(now + REST), number_id, business_id)).fetchone()
    return bool(row)


def wake(db: sqlite3.Connection, now: datetime) -> None:
    db.execute("UPDATE phone_numbers SET status = 'free', rests_until = NULL WHERE status = 'resting' AND rests_until <= ?", (stamp(now),))
