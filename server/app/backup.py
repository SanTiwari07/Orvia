"""Encrypted copies of the database. Nothing readable is ever written beside them.

A copy also holds people who are deleted later, so each one is removed after 14 days.
"""
import contextlib
import os
import re
import sqlite3
from datetime import UTC, datetime, timedelta
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken

from . import db as database, forget, history, reports
from .hosting import good_key
from .settings import Settings

KEEP, EVERY = timedelta(days=14), timedelta(days=1)
NAME = re.compile(r"backup-(\d{4}-\d\d-\d\d-\d{6})(-\d+)?\.enc")


class Unusable(Exception):
    """The text can be shown as it is."""


def _box(settings: Settings) -> Fernet:
    key = settings.backup_key.get_secret_value()
    if not good_key(key):
        raise Unusable("Backups need a BACKUP_KEY in the .env file. Make one with: python3 run.py backup-key")
    return Fernet(key)


def _made_at(file: Path) -> datetime | None:
    found = NAME.fullmatch(file.name)
    return datetime.strptime(found[1], "%Y-%m-%d-%H%M%S").replace(tzinfo=UTC) if found else None


def copies(settings: Settings) -> list[Path]:
    """Newest first."""
    return sorted((f for f in settings.backups.glob("*.enc") if _made_at(f)), key=lambda f: (_made_at(f), f.stat().st_mtime), reverse=True)


def _new_file(settings: Settings, now: datetime) -> tuple[Path, int]:
    settings.backups.mkdir(mode=0o700, parents=True, exist_ok=True)
    name = f"backup-{now.astimezone(UTC):%Y-%m-%d-%H%M%S}"
    for ending in ("", *(f"-{n}" for n in range(2, 100))):
        with contextlib.suppress(FileExistsError):
            file = settings.backups / f"{name}{ending}.enc"
            return file, os.open(file, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    raise Unusable("There are too many backups from this second.")


def make(settings: Settings, now: datetime) -> Path:
    box = _box(settings)
    with contextlib.closing(database.connect(settings.database_path)) as db, contextlib.closing(sqlite3.connect(":memory:")) as copy:
        db.backup(copy)
        locked = box.encrypt(copy.serialize())
    file, handle = _new_file(settings, now)
    try:
        with os.fdopen(handle, "wb") as f:
            f.write(locked)
    except BaseException:  # a full disk, for example. Half a backup is worse than none
        file.unlink()
        raise
    return file


def daily(settings: Settings, now: datetime) -> None:
    """Runs every hour. Old copies go even when no new ones are made."""
    kept = [f for f in copies(settings) if _made_at(f) > now - KEEP or f.unlink()]
    if settings.backup_key.get_secret_value() and (not kept or _made_at(kept[0]) <= now - EVERY):
        make(settings, now)


def restore(settings: Settings, file: Path, now: datetime) -> list[dict]:
    """Puts a copy back, and returns what happened after it was made, because all of that is undone.

    What it replaces is kept as one more encrypted copy.
    """
    try:
        data = _box(settings).decrypt(file.read_bytes())
    except InvalidToken:
        raise Unusable("That file is damaged, or was made with another key. Nothing was changed.") from None
    with contextlib.closing(sqlite3.connect(":memory:")) as copy, contextlib.closing(database.connect(settings.database_path)) as db:
        copy.deserialize(data[:18] + b"\1\1" + data[20:])  # a copy in memory cannot use a write-ahead log, so its header must not ask for one
        if copy.execute("PRAGMA user_version").fetchone()[0] > database.newest():
            raise Unusable("That backup was made by a newer version of this program. Nothing was changed.")
        last = copy.execute("SELECT coalesce(max(id), 0) FROM history").fetchone()[0]
        database.migrate(db)
        since = [dict(r) for r in db.execute("SELECT h.at, h.what, h.detail, coalesce(b.name, '') AS business FROM history h LEFT JOIN businesses b ON b.id = h.business_id WHERE h.id > ? AND h.what NOT LIKE 'Signed%' ORDER BY h.id", (last,))]
        make(settings, now)
        copy.backup(db)
        database.migrate(db)
        db.execute("DELETE FROM sessions")
        history.add(db, now, "Restored from a backup", detail=file.name)
        reports.tidy(db, now, settings.transcript_days)
        forget.old(db, now, settings.transcript_days)
    return since
