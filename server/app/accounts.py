"""Businesses, sign-in and sessions. Owners and admins have separate doors and separate sessions."""
import hashlib
import hmac
import secrets
import sqlite3
import threading
from datetime import datetime, timedelta

from .db import stamp, transaction

LENGTH = {"owner": timedelta(days=14), "admin": timedelta(hours=12)}
WINDOW = timedelta(minutes=15)
TRIES_PER_ACCOUNT, TRIES_PER_ADDRESS = 5, 30
SHORTEST_PASSWORD = 12
WORK = 2**15  # how slow each password check is, on purpose


class TooManyTries(Exception):
    pass


_FEW_AT_ONCE = threading.BoundedSemaphore(4)  # each check uses 32 MB on purpose, so many at once would fill the memory


def _scrypt(password: str, salt: bytes) -> bytes:
    with _FEW_AT_ONCE:
        return hashlib.scrypt(password.encode(), salt=salt, n=WORK, r=8, p=1, maxmem=2**26)


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    return f"{salt.hex()}${_scrypt(password, salt).hex()}"


def _matches(password: str, stored: str) -> bool:
    salt, wanted = stored.split("$")
    return hmac.compare_digest(_scrypt(password, bytes.fromhex(salt)).hex(), wanted)


_NOBODY = hash_password(secrets.token_hex())  # checked when the email is unknown, so both cases take equally long


def _fingerprint(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def add_business(db: sqlite3.Connection, name: str, now: datetime, is_demo: bool = False) -> int:
    return db.execute("INSERT INTO businesses (name, is_demo, created_at) VALUES (?, ?, ?)", (name, int(is_demo), stamp(now))).lastrowid


def set_contact(db: sqlite3.Connection, business_id: int, name: str | None, phone: str | None) -> None:
    db.execute("UPDATE businesses SET contact_name = ?, contact_phone = ? WHERE id = ?", (name, phone, business_id))


def add_user(db: sqlite3.Connection, email: str, password: str, role: str, business_id: int | None, now: datetime) -> int:
    if len(password) < SHORTEST_PASSWORD:
        raise ValueError(f"Use at least {SHORTEST_PASSWORD} characters.")
    if "@" not in email.strip("@ "):
        raise ValueError("Enter an email address.")
    return db.execute("INSERT INTO users (business_id, email, password, role, created_at) VALUES (?, ?, ?, ?, ?)",
                      (business_id, email.strip(), hash_password(password), role, stamp(now))).lastrowid


def set_password(db: sqlite3.Connection, email: str, password: str) -> bool:
    """Also signs that person out everywhere."""
    if len(password) < SHORTEST_PASSWORD:
        raise ValueError(f"Use at least {SHORTEST_PASSWORD} characters.")
    with transaction(db):
        user = db.execute("UPDATE users SET password = ? WHERE email = ? RETURNING id", (hash_password(password), email.strip())).fetchone()
        if user:
            db.execute("DELETE FROM sessions WHERE user_id = ?", (user["id"],))
    return bool(user)


def sign_in(db: sqlite3.Connection, area: str, email: str, password: str, address: str, now: datetime) -> str | None:
    """A new session token, or None when the details are wrong for this door."""
    account, place = f"{area}:{email.strip().lower()}:{address}", f"address:{address}"
    db.execute("DELETE FROM sign_in_failures WHERE at < ?", (stamp(now - WINDOW),))
    tries = dict(db.execute("SELECT key, count(*) FROM sign_in_failures WHERE key IN (?, ?) GROUP BY key", (account, place)).fetchall())
    if tries.get(account, 0) >= TRIES_PER_ACCOUNT or tries.get(place, 0) >= TRIES_PER_ADDRESS:
        raise TooManyTries
    user = db.execute("SELECT id, password FROM users WHERE email = ? AND role = ?", (email.strip(), area)).fetchone()
    if not _matches(password, user["password"] if user else _NOBODY) or not user:
        db.executemany("INSERT INTO sign_in_failures (key, at) VALUES (?, ?)", [(account, stamp(now)), (place, stamp(now))])
        return None
    token = secrets.token_urlsafe(32)
    with transaction(db):
        db.execute("DELETE FROM sign_in_failures WHERE key = ?", (account,))
        db.execute("DELETE FROM sessions WHERE expires_at < ?", (stamp(now),))
        db.execute("INSERT INTO sessions (token_hash, user_id, area, expires_at) VALUES (?, ?, ?, ?)", (_fingerprint(token), user["id"], area, stamp(now + LENGTH[area])))
    return token


def who(db: sqlite3.Connection, area: str, token: str | None, now: datetime) -> sqlite3.Row | None:
    if not token:
        return None
    return db.execute("SELECT u.id, u.email, u.role, u.business_id FROM sessions s JOIN users u ON u.id = s.user_id AND u.role = s.area "
                      "WHERE s.token_hash = ? AND s.area = ? AND s.expires_at > ?", (_fingerprint(token), area, stamp(now))).fetchone()


def sign_out(db: sqlite3.Connection, token: str) -> None:
    db.execute("DELETE FROM sessions WHERE token_hash = ?", (_fingerprint(token),))
