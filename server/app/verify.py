"""Checking the number that calls are passed to. Twilio rings it and reads out a code, and the owner types that code here.

So whoever answers the phone hears which business is asking, and can simply hang up. Each call uses Twilio credit,
so the owner agrees first, and there are only a few a day.
"""
import hmac
import secrets
import sqlite3
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta

from . import history, limits, numbers, twilio
from .db import stamp, transaction
from .settings import Settings
from .web import Problem

LASTS, TRIES = timedelta(minutes=10), 5
A_DAY, ALL_A_DAY = 3, 20  # calls for one business, and for everyone together
WRONG = "That code isn't right, or it's too old. Check it, or ask for a new call."


def _fingerprint(settings: Settings, business: int, phone: str, code: str) -> str:
    """A code is short enough to guess from an ordinary fingerprint, so this one also needs a key that isn't in the database."""
    return hmac.new(settings.twilio_auth_token.get_secret_value().encode(), f"{business} {phone} {code}".encode(), "sha256").hexdigest()


def words(settings: Settings, business: str, code: str) -> str:
    whole = ET.Element("Response")
    ET.SubElement(whole, "Pause", {"length": "1"})
    for text in (f"Hello. {business} uses {settings.brand}, and wants to pass its callers to this number. If you agree, tell them this code.",
                 ". ".join(code) + ".", "Once more.", ". ".join(code) + ".", "If you don't know this business, just hang up. Goodbye."):
        ET.SubElement(whole, "Say").text = text
    return ET.tostring(whole, encoding="unicode")


def why_not(db: sqlite3.Connection, settings: Settings, b: sqlite3.Row) -> tuple[int, str] | None:
    """Why this business can't have its number checked now, if it can't."""
    if b["is_demo"]:
        return 403, "This is a demo business, so its number can't be checked."
    if b["status"] != "approved":
        return 403, "Our team has to approve your business before we call anyone in its name."
    if not settings.twilio_ready or not _ours(db):
        return 409, "Phone calls aren't connected yet, so numbers can't be checked. Until then, agents take a message."
    return None


def _ours(db: sqlite3.Connection) -> str:
    row = db.execute("SELECT number FROM phone_numbers WHERE provider = 'twilio' AND is_demo = 0 ORDER BY id LIMIT 1").fetchone()
    return row["number"] if row else ""


async def call(db: sqlite3.Connection, settings: Settings, b: sqlite3.Row, user: int, now: datetime) -> None:
    if no := why_not(db, settings, b):
        raise Problem(*no)
    try:
        phone = numbers.for_transfer(db, b["contact_phone"] or "", settings.transfer_regions)
    except numbers.BadNumber as e:
        raise Problem(422, str(e), contact_phone=str(e)) from None
    code = f"{secrets.randbelow(1_000_000):06d}"
    with transaction(db):  # counted before the call, so two clicks at once cannot get past the limit
        mine = f"code_calls_{b['id']}"
        if limits.used(db, mine, now) >= A_DAY or limits.used(db, "code_calls", now) >= ALL_A_DAY:
            raise Problem(429, "That's the most calls with a code for today. Try again tomorrow.")
        limits.add(db, mine, 1, now)
        limits.add(db, "code_calls", 1, now)
        db.execute("INSERT OR REPLACE INTO number_codes (business_id, phone, fingerprint, tries, expires_at) VALUES (?, ?, ?, 0, ?)", (b["id"], phone, _fingerprint(settings, b["id"], phone, code), stamp(now + LASTS)))
        history.add(db, now, "Called a number to check it", user=user, business=b["id"], detail=numbers.last_four(phone))
    try:
        async with twilio.Twilio(settings) as company:
            await company.say_to(_ours(db), phone, words(settings, b["name"], code))
    except twilio.TwilioProblem as e:
        db.execute("DELETE FROM number_codes WHERE business_id = ?", (b["id"],))
        raise Problem(502, str(e)) from None


def check(db: sqlite3.Connection, settings: Settings, b: sqlite3.Row, code: str, user: int, now: datetime) -> None:
    row = db.execute("UPDATE number_codes SET tries = tries + 1 WHERE business_id = ? AND tries < ? AND expires_at > ? AND phone = ? RETURNING phone, fingerprint", (b["id"], TRIES, stamp(now), b["contact_phone"])).fetchone()
    typed = "".join(c for c in code if c in "0123456789")
    if not row or not hmac.compare_digest(row["fingerprint"], _fingerprint(settings, b["id"], row["phone"], typed)):
        raise Problem(422, WRONG, code=WRONG)
    with transaction(db):
        db.execute("DELETE FROM number_codes WHERE business_id = ?", (b["id"],))
        # Only if the number is still the same, in case it was changed at this very moment.
        db.execute("INSERT OR IGNORE INTO verified_numbers (business_id, phone, verified_at) SELECT id, contact_phone, ? FROM businesses WHERE id = ? AND contact_phone = ?", (stamp(now), b["id"], row["phone"]))
        history.add(db, now, "Transfer number checked", user=user, business=b["id"], detail=numbers.last_four(row["phone"]))
