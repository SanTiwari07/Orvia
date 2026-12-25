"""Keeps us inside what Google and Deepgram give for free.

Everything is counted before it is used. We slow down before a limit, stop politely at it, and never ask
again by ourselves. The prices only measure how much free credit is left. Nothing is charged.
"""
import asyncio
import sqlite3
from collections.abc import Awaitable, Callable
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from . import limits
from .db import stamp, transaction
from .model import ModelDown
from .settings import Settings

PACIFIC = ZoneInfo("America/Los_Angeles")  # Google's day starts here
MINUTE = timedelta(seconds=60)
SLOW_FROM = 0.8  # of any limit
LONGEST_WAIT = 5.0  # seconds, because a caller is listening
CREDIT_FROM = 0.9

# Millionths of a dollar, from Deepgram's price list on 25 December 2026: $0.0078 a minute heard in several languages ($0.0065 in English only, counted the same here), $0.0013 more for the business's own words, $0.045 for 1,000 characters spoken.
LISTEN_SECOND, VOICE_CHARACTER = (7800 + 1300) / 60, 45


class NothingLeft(ModelDown):
    """A free limit is reached. The text can be shown to the person as it is."""

    for_good = True


def _todays_start(now: datetime) -> datetime:
    return now.astimezone(PACIFIC).replace(hour=0, minute=0, second=0, microsecond=0)


def _back_at(now: datetime) -> str:
    at = (_todays_start(now) + timedelta(days=1)).astimezone(limits.INDIA)
    return f"Today's free AI limit is used up. Calls start again at {at.hour % 12 or 12}:{at.minute:02} {'am' if at.hour < 12 else 'pm'}, India time."


def _paused(db: sqlite3.Connection, service: str, now: datetime) -> str:
    row = db.execute("SELECT why FROM paused WHERE service = ? AND until > ?", (service, stamp(now))).fetchone()
    return row["why"] if row else ""


def _pause(db: sqlite3.Connection, service: str, now: datetime, until: datetime, why: str) -> None:
    db.execute("INSERT INTO paused (service, since, until, why) VALUES (?, ?, ?, ?) ON CONFLICT (service) DO UPDATE SET since = excluded.since, until = excluded.until, why = excluded.why", (service, stamp(now), stamp(until), why))


def requests_today(db: sqlite3.Connection, now: datetime) -> int:
    return db.execute("SELECT count(*) FROM ai_requests WHERE at >= ?", (stamp(_todays_start(now)),)).fetchone()[0]


class Requests:
    """The free AI's requests for one call. They are counted together with every other call's."""

    def __init__(self, db: sqlite3.Connection, settings: Settings, clock: Callable[[], datetime], sleep: Callable[[float], Awaitable] = asyncio.sleep) -> None:
        self.db, self.settings, self.clock, self.sleep = db, settings, clock, sleep

    async def take(self) -> None:
        """Counts one request. Close to the limit for a minute it waits a moment first. Raises NothingLeft when there is none."""
        most, slowed = self.settings.gemini_requests_a_minute, False
        while True:
            now = self.clock()
            if why := _paused(self.db, "ai", now):
                raise NothingLeft(why)
            if requests_today(self.db, now) >= self.settings.gemini_requests_a_day:
                raise NothingLeft(_back_at(now))
            recent = [r["at"] for r in self.db.execute("SELECT at FROM ai_requests WHERE at > ? ORDER BY at DESC", (stamp(now - MINUTE),))]
            if len(recent) < most and (slowed or len(recent) < most * SLOW_FROM):
                break
            wait = 1.0 if len(recent) < most else (datetime.fromisoformat(recent[most - 1]) + MINUTE - now).total_seconds() + 1
            if wait > LONGEST_WAIT:
                raise NothingLeft("The free AI is busy. Try again in a minute.")
            slowed = True
            await self.sleep(wait)
        with transaction(self.db):
            self.db.execute("DELETE FROM ai_requests WHERE at < ?", (stamp(now - timedelta(days=2)),))
            self.db.execute("INSERT INTO ai_requests (at) VALUES (?)", (stamp(now),))

    async def quiet_moment(self) -> None:
        """Waits until the next request would not be slowed down. Only for work with nobody listening, such as comparing models."""
        while True:
            now, most = self.clock(), max(1, int(self.settings.gemini_requests_a_minute * SLOW_FROM))
            recent = [r["at"] for r in self.db.execute("SELECT at FROM ai_requests WHERE at > ? ORDER BY at DESC LIMIT ?", (stamp(now - MINUTE), most))]
            if len(recent) < most:
                return
            await self.sleep((datetime.fromisoformat(recent[-1]) + MINUTE - now).total_seconds() + 0.1)

    def has_room(self) -> bool:
        """Whether a request that may be wasted is fine. It is the first thing to go, long before anyone has to wait."""
        now = self.clock()
        recent = self.db.execute("SELECT count(*) FROM ai_requests WHERE at > ?", (stamp(now - MINUTE),)).fetchone()[0]
        return recent < self.settings.gemini_requests_a_minute / 2 and requests_today(self.db, now) < self.settings.gemini_requests_a_day / 2 and not _paused(self.db, "ai", now)

    def refused(self) -> NothingLeft:
        """Google says a limit is reached. We wait a minute. If it says so again, today's requests are gone."""
        now = self.clock()
        before = self.db.execute("SELECT 1 FROM paused WHERE service = 'ai' AND since > ?", (stamp(now - timedelta(minutes=10)),)).fetchone()
        until, why = (_todays_start(now) + timedelta(days=1), _back_at(now)) if before else (now + MINUTE, "The free AI is busy. Try again in a minute.")
        _pause(self.db, "ai", now, until, why)
        return NothingLeft(why)


def check_ai(db: sqlite3.Connection, settings: Settings, now: datetime) -> None:
    """New calls stop early, so the ones in progress can finish."""
    if why := _paused(db, "ai", now):
        raise limits.LimitReached(why)
    if requests_today(db, now) >= settings.gemini_requests_a_day * SLOW_FROM:
        raise limits.LimitReached(_back_at(now))


# Speech ------------------------------------------------------------------------------------------------


def credit_used(db: sqlite3.Connection) -> float:
    """Dollars of free Deepgram credit used so far, by our own count."""
    return (db.execute("SELECT sum(amount) FROM daily_use WHERE kind = 'speech_micros'").fetchone()[0] or 0) / 1_000_000


def count_speech(db: sqlite3.Connection, now: datetime, *, seconds: float = 0, characters: int = 0) -> int:
    """Returns the credit it used, in millionths of a dollar."""
    micros = round(seconds * LISTEN_SECOND + characters * VOICE_CHARACTER)
    for kind, amount in (("listen_seconds", round(seconds)), ("voice_characters", characters), ("speech_micros", micros)):
        if amount:
            limits.add(db, kind, amount, now)
    return micros


NO_CREDIT = "The free speech credit is used up, so preview calls are paused. The team has to decide what happens next."


def speech_refused(db: sqlite3.Connection, status: int, now: datetime) -> str:
    """Deepgram would not start. Busy is worth a minute's wait. No credit is not worth asking about again today."""
    until, why = (now + timedelta(days=1), NO_CREDIT) if status == 402 else (now + MINUTE, "The speech service is busy. Try again in a minute.")
    _pause(db, "speech", now, until, why)
    return why


def check_speech(db: sqlite3.Connection, settings: Settings, now: datetime) -> None:
    if why := _paused(db, "speech", now):
        raise limits.LimitReached(why)
    if credit_used(db) >= settings.deepgram_credit_dollars * CREDIT_FROM:
        raise limits.LimitReached(NO_CREDIT)
    if limits.used(db, "listen_seconds", now) >= settings.daily_listening_minutes * 60 or limits.used(db, "voice_characters", now) >= settings.daily_voice_characters:
        raise limits.LimitReached("Preview calls are resting for today. They start again at midnight, India time.")
