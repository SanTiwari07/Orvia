"""Days, times and open slots. Every appointment uses whole half-hour slots."""
import re
from collections.abc import Callable
from datetime import date, datetime, time, timedelta

from .spoken import DAYS

SLOT = timedelta(minutes=30)
FURTHEST = 90  # days ahead that can be booked
Hours = dict[int, tuple[time, time] | None]


def parse_day(text: str, today: date) -> date | None:
    said = text.strip().lower().removeprefix("next ").removeprefix("this ").removeprefix("on ")
    near = {"today": 0, "tonight": 0, "tomorrow": 1, "day after tomorrow": 2, "the day after tomorrow": 2}
    if said in near:
        return today + timedelta(days=near[said])
    for i, name in enumerate(DAYS):
        if said.rstrip("s") in (name.lower(), name.lower()[:3]):
            return today + timedelta(days=(i - today.weekday() - 1) % 7 + 1)
    try:
        return date.fromisoformat(said)
    except ValueError:
        return None


def parse_time(text: str) -> time | None:
    m = re.fullmatch(r"\s*(\d{1,2})(?:[:.](\d{2}))?\s*(am|pm)?\s*", text.lower().replace("a.m.", "am").replace("p.m.", "pm"))
    if not m or not (m[2] or m[3]):
        return None
    hour, minute = int(m[1]), int(m[2] or 0)
    if m[3]:
        if not 1 <= hour <= 12:
            return None
        hour = hour % 12 + (12 if m[3] == "pm" else 0)
    return time(hour, minute) if hour < 24 and minute < 60 else None


def slots_for(start: datetime, minutes: int) -> list[datetime]:
    return [start + SLOT * i for i in range(-(-minutes // 30))]


def open_times(hours: Hours, minutes: int, day: date, taken: set[datetime], now: datetime) -> list[time]:
    span = hours.get(day.weekday())
    if not span or not 0 <= (day - now.date()).days <= FURTHEST:
        return []
    opens, closes = (datetime.combine(day, t, now.tzinfo) for t in span)
    found, at = [], opens
    while at + timedelta(minutes=minutes) <= closes:
        if at > now and not taken & set(slots_for(at, minutes)):
            found.append(at.time())
        at += SLOT
    return found


def nearest(hours: Hours, minutes: int, after: date, taken_on: Callable[[date], set[datetime]], now: datetime) -> tuple[date, list[time]] | None:
    """The first day from `after` with an open time."""
    for i in range(15):
        day = after + timedelta(days=i)
        if times := open_times(hours, minutes, day, taken_on(day), now):
            return day, times
    return None


def spread(times: list[time], count: int) -> list[time]:
    """A few choices across the day, because nobody wants to hear twenty."""
    if len(times) <= count:
        return times
    return [times[round(i * (len(times) - 1) / (count - 1))] for i in range(count)]
