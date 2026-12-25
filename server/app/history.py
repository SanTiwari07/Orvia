"""What happened and who did it. Admins can read it, and nobody can change it. Never put a caller's details in it."""
import sqlite3
from datetime import datetime

from .db import stamp


def add(db: sqlite3.Connection, now: datetime, what: str, *, user: int | None = None, business: int | None = None, detail: str = "") -> None:
    db.execute("INSERT INTO history (at, user_id, business_id, what, detail) VALUES (?, ?, ?, ?, ?)", (stamp(now), user, business, what, detail))


def latest(db: sqlite3.Connection, most: int = 300) -> list[dict]:
    """Someone whose account is gone, and work done on the server itself, have no email to show."""
    rows = db.execute("SELECT h.at, h.what, h.detail, u.email AS who, b.name AS business FROM history h LEFT JOIN users u ON u.id = h.user_id LEFT JOIN businesses b ON b.id = h.business_id ORDER BY h.id DESC LIMIT ?", (most,))
    return [{"at": r["at"], "who": r["who"] or "", "business": r["business"] or "", "what": r["what"], "detail": r["detail"]} for r in rows]
