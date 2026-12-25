"""Our own daily limits. They stop new calls, never a call in progress, and reset at midnight in India."""
import sqlite3
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from .db import stamp
from .model import Tokens
from .settings import Settings

INDIA = ZoneInfo("Asia/Kolkata")

# Dollars for a million tokens: read, read from the short-term copy, kept as a copy, written.
# From Google's price list for the paid tier on PRICES_FROM. Google keeps its short-term copies by itself, so making one costs the same as reading.
PRICES_FROM = "2026-12-25"
PRICES = {
    "gemini-3.5-flash-lite": (0.30, 0.03, 0.30, 2.50),
    "gemini-3.1-flash-lite": (0.25, 0.025, 0.25, 1.50),
}


class LimitReached(Exception):
    """The text can be shown or said to the person as it is."""


def cost_micros(model: str, t: Tokens) -> int:
    """Millionths of a dollar. Dollars for a million tokens is the same as millionths for one."""
    if model == "scripted":
        return 0
    return round(sum(price * n for price, n in zip(PRICES[model], (t.fresh, t.cache_read, t.cache_write, t.out), strict=True)))


def today(now: datetime) -> str:
    return now.astimezone(INDIA).date().isoformat()


def add(db: sqlite3.Connection, kind: str, amount: int, now: datetime) -> None:
    db.execute("INSERT INTO daily_use (day, kind, amount) VALUES (?, ?, ?) ON CONFLICT (day, kind) DO UPDATE SET amount = amount + excluded.amount", (today(now), kind, amount))


def used(db: sqlite3.Connection, kind: str, now: datetime) -> int:
    row = db.execute("SELECT amount FROM daily_use WHERE day = ? AND kind = ?", (today(now), kind)).fetchone()
    return row["amount"] if row else 0


def ai_is_used_up(db: sqlite3.Connection, settings: Settings, now: datetime) -> bool:
    return used(db, "ai_micros", now) >= settings.daily_ai_dollars * 1_000_000


def _in_progress(db: sqlite3.Connection, audience: str, minutes: int, now: datetime) -> int:
    """Seconds that calls still going on could use. A call lost in a crash stops counting once its time is over."""
    return 60 * minutes * db.execute("SELECT count(*) FROM calls WHERE audience = ? AND ended_at IS NULL AND started_at > ?", (audience, stamp(now - timedelta(minutes=minutes)))).fetchone()[0]


def check_new_call(db: sqlite3.Connection, settings: Settings, audience: str, visitor: str | None, now: datetime) -> None:
    if not settings.ai_is_free and ai_is_used_up(db, settings, now):
        raise LimitReached("Calls are paused for today. They start again at midnight, India time.")
    if audience == "business":
        return
    most, longest = (settings.daily_demo_minutes, settings.demo_call_minutes) if audience == "demo" else (settings.daily_judge_minutes, settings.max_call_minutes)
    if used(db, f"{audience}_seconds", now) + _in_progress(db, audience, longest, now) >= 60 * most:
        raise LimitReached("The demo is resting for today. It starts again at midnight, India time.")
    if audience == "demo":
        midnight = now.astimezone(INDIA).replace(hour=0, minute=0, second=0, microsecond=0)
        calls = db.execute("SELECT count(*) FROM calls WHERE audience = 'demo' AND visitor = ? AND started_at >= ? AND started_at < ?",
                           (visitor, stamp(midnight), stamp(midnight + timedelta(days=1)))).fetchone()[0]
        if calls >= settings.demo_calls_per_visitor:
            raise LimitReached(f"That's {settings.demo_calls_per_visitor} demo calls today, which is the most for one visitor. Please come back tomorrow.")
