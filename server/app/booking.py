"""Days, times and open slots. Every appointment uses whole half-hour slots."""
import re
from collections.abc import Callable
from datetime import date, datetime, time, timedelta

from .spoken import DAYS, MONTHS, say_number, say_ordinal

SLOT = timedelta(minutes=30)
FURTHEST = 90  # days ahead that can be booked
Hours = dict[int, tuple[time, time] | None]


_DATES = {say_ordinal(n).replace("-", " "): n for n in range(1, 32)} | {say_number(n).replace("-", " "): n for n in range(1, 32)}
_DATE_WORDS = re.compile(rf"\b(?:{'|'.join(sorted(_DATES, key=len, reverse=True))})\b")
_FILLERS = set("st nd rd th the of on this next coming".split())


def parse_day(text: str, today: date) -> date | None:
    """A day as people say it: "tomorrow", "friday", "friday the first of january", "2027-01-01". None when it is not clear."""
    said = " ".join(text.lower().split())
    try:
        return date.fromisoformat(said)
    except ValueError:
        pass
    near = {"today": 0, "tonight": 0, "tomorrow": 1, "day after tomorrow": 2, "the day after tomorrow": 2}
    if said in near:
        return today + timedelta(days=near[said])
    found: dict[str, int] = {}
    for word in re.findall(r"\d+|[^\W\d]+", _DATE_WORDS.sub(lambda m: str(_DATES[m[0]]), said.replace("-", " "))):
        kind, value = ("year" if len(word) == 4 else "day", int(word)) if word.isascii() and word.isdigit() and len(word) <= 4 else next(
            ((kind, i) for kind, names in (("weekday", DAYS), ("month", MONTHS)) for i, name in enumerate(names) if word.rstrip("s") == name.lower() or word in (name.lower(), name.lower()[:3])), ("", 0))
        if word in _FILLERS:
            continue
        if not kind or kind in found:
            return None
        found[kind] = value
    weekday = found.get("weekday")
    if "day" not in found:
        return today + timedelta(days=(weekday - today.weekday() - 1) % 7 + 1) if set(found) == {"weekday"} else None
    for ahead in range(24):  # the next date that fits what they said
        month = (today.month - 1 + ahead) % 12
        year = today.year + (today.month - 1 + ahead) // 12
        if found.get("month", month) != month or found.get("year", year) != year:
            continue
        try:
            day = date(year, month + 1, found["day"])
        except ValueError:
            continue
        if day >= today:
            return day if weekday in (None, day.weekday()) else None
    return None


_HOURS = {say_number(n): n for n in range(1, 13)}
_MINUTES = {"fifteen": 15, "thirty": 30, "forty five": 45}
_IN_WORDS = re.compile(rf"(?:(half|quarter) (past|to) )?({'|'.join(sorted(_HOURS, key=len, reverse=True))}|\d{{1,2}})(?: ({'|'.join(_MINUTES)}))?(?: o'?clock)? ?(am|pm|(?:in the|at) (morning|afternoon|evening|night))")


def parse_time(text: str) -> time | None:
    said = " ".join(text.lower().replace("a.m.", "am").replace("p.m.", "pm").replace("-", " ").split())
    if said in ("noon", "midday", "midnight"):
        return time(0 if said == "midnight" else 12)
    if m := _IN_WORDS.fullmatch(said):
        hour = _HOURS.get(m[3]) or int(m[3])
        if not 1 <= hour <= 12 or m[1] and m[4]:
            return None
        before = m[2] == "to"
        if before and m[1] == "half":
            return None
        on_the_dial = (hour % 12 * 60 + (_MINUTES[m[4]] if m[4] else {"half": 30, "quarter": -15 if before else 15}.get(m[1], 0))) % 720
        late = m[5] == "pm" or m[6] in ("afternoon", "evening") or m[6] == "night" and on_the_dial >= 4 * 60  # one at night is after midnight
        return time((on_the_dial + 720 * late) // 60, on_the_dial % 60)
    m = re.fullmatch(r"(\d{1,2})(?:[:.](\d{2}))?(?::00)? ?(am|pm)?", said)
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


def stretches(times: list[time]) -> list[tuple[time, time]]:
    """Free times as first and last of each unbroken run of half hours."""
    found: list[tuple[time, time]] = []
    minutes = lambda t: t.hour * 60 + t.minute  # noqa: E731
    for t in times:
        if found and minutes(t) - minutes(found[-1][1]) == SLOT.seconds // 60:
            found[-1] = (found[-1][0], t)
        else:
            found.append((t, t))
    return found


def spread(times: list[time], count: int) -> list[time]:
    """A few choices across the day, because nobody wants to hear twenty."""
    if len(times) <= count:
        return times
    return [times[round(i * (len(times) - 1) / (count - 1))] for i in range(count)]
