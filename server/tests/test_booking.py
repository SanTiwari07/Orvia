"""Days, times and open slots."""
from datetime import date, datetime, time
from zoneinfo import ZoneInfo

import pytest

from app import booking

IST = ZoneInfo("Asia/Kolkata")
NOW = datetime(2026, 12, 28, 9, 0, tzinfo=IST)  # Monday morning
HOURS = {0: None} | {d: (time(10), time(20)) for d in range(1, 7)}


@pytest.mark.parametrize("said, day", [
    ("friday", date(2027, 1, 1)), ("Friday", date(2027, 1, 1)), ("today", date(2026, 12, 28)), ("tomorrow", date(2026, 12, 29)), ("monday", date(2027, 1, 4)),
    ("2027-01-01", date(2027, 1, 1)), ("day after tomorrow", date(2026, 12, 30)), ("31 February", None), ("2027-02-31", None), ("someday", None),
])
def test_days(said, day):
    assert booking.parse_day(said, NOW.date()) == day


@pytest.mark.parametrize("said, at", [("11:00", time(11)), ("15:30", time(15, 30)), ("3 pm", time(15)), ("12 am", time(0)), ("12 pm", time(12)), ("9.15 am", time(9, 15)), ("25:00", None), ("soon", None)])
def test_times(said, at):
    assert booking.parse_time(said) == at


def test_open_times_fit_the_hours_the_length_and_what_is_taken():
    friday = date(2027, 1, 1)
    free = booking.open_times(HOURS, 60, friday, {datetime(2027, 1, 1, 11, 0, tzinfo=IST)}, NOW)
    assert free[0] == time(10) and free[-1] == time(19)  # an hour before closing
    assert time(10, 30) not in free and time(11) not in free and time(11, 30) in free
    assert booking.open_times(HOURS, 30, date(2027, 1, 4), set(), NOW) == []  # closed


def test_times_already_past_are_not_offered():
    late = datetime(2026, 12, 29, 18, 10, tzinfo=IST)
    assert booking.open_times(HOURS, 30, late.date(), set(), late) == [time(18, 30), time(19), time(19, 30)]


def test_offers_are_spread_through_the_day():
    assert booking.spread([time(h) for h in range(10, 20)], 3) == [time(10), time(14), time(19)]
    assert booking.spread([time(10)], 3) == [time(10)]


def test_nearest_open_day_after_a_closed_one():
    day, times = booking.nearest(HOURS, 30, date(2027, 1, 4), lambda d: set(), NOW)
    assert day == date(2027, 1, 5) and times[0] == time(10)
