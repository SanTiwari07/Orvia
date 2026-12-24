"""The second step for admins: a six-digit code from an authenticator app, as described in RFC 6238.

The key is stored as it is, because the server needs it to work out each code. So the database file has to
stay private, which is why hosting needs an encrypted disk and encrypted backups.
"""
import base64
import hmac
import re
import secrets
import sqlite3
from datetime import datetime, timedelta
from urllib.parse import quote

from . import history
from .db import stamp, transaction

SECONDS, WINDOW, WRONG_CODES = 30, timedelta(minutes=15), 10


class TooManyTries(Exception):
    pass


class WrongCode(Exception):
    """The text can be shown as it is."""


class NotLinked(Exception):
    pass


def new_secret() -> str:
    return base64.b32encode(secrets.token_bytes(20)).decode()


def step(now: datetime) -> int:
    return int(now.timestamp()) // SECONDS


def code_at(secret: str, at_step: int) -> str:
    digest = hmac.digest(base64.b32decode(secret), at_step.to_bytes(8, "big"), "sha1")
    start = digest[-1] & 15
    return f"{(int.from_bytes(digest[start:start + 4], 'big') & 0x7FFFFFFF) % 1_000_000:06}"


def address(brand: str, email: str, secret: str) -> str:
    """What the QR code contains."""
    return f"otpauth://totp/{quote(brand)}:{quote(email)}?secret={secret}&issuer={quote(brand)}"


def _matching_step(secret: str, code: str, now: datetime) -> int | None:
    """One step early or late is fine, for a phone whose clock is a little off."""
    typed = re.sub(r"\s", "", code)
    if not re.fullmatch(r"[0-9]{6}", typed):
        return None
    return next((s for s in (step(now), step(now) - 1, step(now) + 1) if hmac.compare_digest(code_at(secret, s), typed)), None)


def check(db: sqlite3.Connection, user: sqlite3.Row, code: str, now: datetime) -> None:
    """Returns when the code is right and new. Wrong codes are counted for the person, wherever they come from."""
    if not user["totp_secret"]:
        raise NotLinked
    key = f"code:{user['id']}"
    with transaction(db):  # counted as wrong before it is checked, as with passwords
        wrong = db.execute("SELECT count(*) FROM sign_in_failures WHERE key = ? AND at >= ?", (key, stamp(now - WINDOW))).fetchone()[0]
        if wrong >= WRONG_CODES:
            raise TooManyTries
        if not code.strip():
            raise WrongCode("Enter the six-digit code from your authenticator app.")
        db.execute("INSERT INTO sign_in_failures (key, at) VALUES (?, ?)", (key, stamp(now)))
    at = _matching_step(user["totp_secret"], code, now)
    if at and db.execute("UPDATE users SET totp_last = ? WHERE id = ? AND totp_last < ? RETURNING id", (at, user["id"], at)).fetchone():
        db.execute("DELETE FROM sign_in_failures WHERE key = ?", (key,))
        return
    if wrong + 1 == WRONG_CODES:
        history.add(db, now, "Too many wrong codes", user=user["id"])
    raise WrongCode("That code isn't right, or it was used already. Wait for the next one.")


def link(db: sqlite3.Connection, user_id: int, secret: str, code: str, now: datetime) -> bool:
    """Only the commands on the server call this. It also signs that person out everywhere."""
    at = _matching_step(secret, code, now)
    if not at:
        return False
    with transaction(db):
        db.execute("UPDATE users SET totp_secret = ?, totp_last = ? WHERE id = ? AND role = 'admin'", (secret, at, user_id))
        db.execute("DELETE FROM sessions WHERE user_id = ?", (user_id,))
        history.add(db, now, "Authenticator linked", user=user_id)
    return True
