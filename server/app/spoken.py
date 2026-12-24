"""Turns times, dates, prices and phone numbers into the words a person would say."""
import re
from datetime import date, time

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
_ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
_TENS = "- - twenty thirty forty fifty sixty seventy eighty ninety".split()
_ORDINALS = "- first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth fourteenth fifteenth sixteenth seventeenth eighteenth nineteenth twentieth".split()
MONEY = {"INR": ("rupee", "rupees"), "USD": ("dollar", "dollars"), "GBP": ("pound", "pounds"), "EUR": ("euro", "euros")}


def say_number(n: int) -> str:
    if n < 20:
        return _ONES[n]
    if n < 100:
        return _TENS[n // 10] + (f"-{_ONES[n % 10]}" if n % 10 else "")
    if n < 1000:
        return f"{_ONES[n // 100]} hundred" + (f" and {say_number(n % 100)}" if n % 100 else "")
    if n < 100_000:
        rest = n % 1000
        return f"{say_number(n // 1000)} thousand" + (f"{' and' if rest < 100 else ''} {say_number(rest)}" if rest else "")
    return f"{n:,}"


def say_ordinal(n: int) -> str:
    if n <= 20:
        return _ORDINALS[n]
    return "thirtieth" if n == 30 else f"{_TENS[n // 10]}-{_ORDINALS[n % 10]}"


def say_time(at: time, part: bool = False) -> str:
    if (at.hour, at.minute) == (12, 0):
        return "noon"
    hour = lambda h: _ONES[h % 12 or 12]
    m = at.minute
    if m == 0:
        words = hour(at.hour)
    elif m == 30:
        words = f"half past {hour(at.hour)}"
    elif m in (15, 45):
        words = f"quarter {'past' if m == 15 else 'to'} {hour(at.hour + (m == 45))}"
    elif m < 30:
        words = f"{say_number(m)} past {hour(at.hour)}"
    else:
        words = f"{say_number(60 - m)} to {hour(at.hour + 1)}"
    return f"{words} in the {'morning' if at.hour < 12 else 'afternoon' if at.hour < 17 else 'evening'}" if part else words


def say_date(day: date, today: date, full: bool = False) -> str:
    away = (day - today).days
    if not full:
        if away in (0, 1):
            return ("today", "tomorrow")[away]
        if 1 < away < 7:
            return DAYS[day.weekday()]
    return f"{DAYS[day.weekday()]} the {say_ordinal(day.day)} of {MONTHS[day.month - 1]}"


def say_money(amount: int, currency: str) -> str:
    one, many = MONEY[currency]
    return f"{say_number(amount)} {one if amount == 1 else many}"


def say_phone(number: str) -> str:
    """The last ten digits in two groups, which is how a mobile number is usually read out."""
    digits = re.sub(r"\D", "", number)[-10:]
    return f"{' '.join(digits[:5])}, {' '.join(digits[5:])}"


def join(items: list[str], word: str = "and") -> str:
    return items[0] if len(items) == 1 else f"{', '.join(items[:-1])} {word} {items[-1]}"


class Sentences:
    """Collects streamed text and hands back each sentence once it is complete, so speech can start early."""

    _END = re.compile(r"(?<!\bRs)(?<!\bDr)(?<!\bMr)(?<!\bMs)(?<!\bMrs)(?<!\bSt)(?<!\bNo)[.?!]+[\"')]*(?=\s)|\n+")

    def __init__(self) -> None:
        self._text = ""

    def add(self, piece: str) -> list[str]:
        self._text += piece
        done = []
        while m := self._END.search(self._text):
            done.append(self._text[: m.end()].strip())
            self._text = self._text[m.end():]
        return [s for s in done if s]

    def rest(self) -> str:
        text, self._text = self._text.strip(), ""
        return text
