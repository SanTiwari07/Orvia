"""Days, times and open slots."""
from datetime import date, datetime, time, timedelta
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


def test_free_times_are_told_as_stretches():
    t = lambda *hours: [time(int(h), round(h % 1 * 60)) for h in hours]  # noqa: E731
    assert booking.stretches(t(10, 10.5, 11, 13, 14, 14.5)) == [(time(10), time(11)), (time(13), time(13)), (time(14), time(14, 30))]
    assert booking.stretches([]) == []


@pytest.mark.parametrize("said, day", [
    ("friday the first of january", date(2027, 1, 1)), ("Friday, 1 January", date(2027, 1, 1)), ("January 1st", date(2027, 1, 1)), ("jan 1", date(2027, 1, 1)), ("1st January 2027", date(2027, 1, 1)),
    ("the twenty-sixth of January", date(2027, 1, 26)), ("the thirty first", date(2026, 12, 31)), ("the 3rd", date(2027, 1, 3)), ("this coming Friday", date(2027, 1, 1)), ("Tuesday the 29th", date(2026, 12, 29)),
    ("friday the second of january", None), ("the 32nd", None), ("31 February", None), ("January", None), ("friday or saturday", None), ("1 january 2 february", None), ("not friday", None), ("", None),
])
def test_dates_in_words_are_understood_the_way_we_say_them(said, day):  # a real call got stuck asking "which Friday?"
    assert booking.parse_day(said, NOW.date()) == day


def test_every_date_and_time_we_say_can_be_read_back():
    from app.spoken import say_date, say_time
    for n in range(400):
        day = NOW.date() + timedelta(days=n)
        if n < 365:
            assert booking.parse_day(say_date(day, NOW.date()), NOW.date()) == day
    for quarter in range(96):
        at = time(quarter // 4, quarter % 4 * 15)
        assert booking.parse_time(say_time(at, part=True)) == at


@pytest.mark.parametrize("said, at", [("18:00:00", time(18)), ("six in the evening", time(18)), ("half past ten in the morning", time(10, 30)), ("6 in the evening", time(18)), ("eleven am", time(11)), ("noon", time(12)), ("midday", time(12)),
                                      ("ten thirty in the morning", time(10, 30)), ("eight o'clock at night", time(20)), ("six", None), ("half past six", None), ("later", None), ("ten ten ten am", None)])
def test_times_in_words(said, at):
    assert booking.parse_time(said) == at
