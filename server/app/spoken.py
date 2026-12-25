"""Turns times, dates, prices and phone numbers into the words a person would say."""
import re
from datetime import date, time

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
_ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
_TENS = "- - twenty thirty forty fifty sixty seventy eighty ninety".split()
_ORDINALS = "- first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth thirteenth fourteenth fifteenth sixteenth seventeenth eighteenth nineteenth twentieth".split()
MONEY = {"INR": ("rupee", "rupees"), "USD": ("dollar", "dollars"), "GBP": ("pound", "pounds"), "EUR": ("euro", "euros")}
_CHANGE = {"INR": "paise", "USD": "cents", "GBP": "pence", "EUR": "cents"}


def say_number(n: int, indian: bool = False) -> str:
    """Indian counting has a lakh, which is 100,000, and a crore, which is 100 of them."""
    if n < 20:
        return _ONES[n]
    if n < 100:
        return _TENS[n // 10] + (f"-{_ONES[n % 10]}" if n % 10 else "")
    if n < 1000:
        return f"{_ONES[n // 100]} hundred" + (f" and {say_number(n % 100)}" if n % 100 else "")
    size, word = next((s, w) for s, w in ([(10**7, "crore"), (10**5, "lakh")] if indian else [(10**9, "billion"), (10**6, "million")]) + [(1000, "thousand")] if n >= s)
    many, rest = divmod(n, size)
    return f"{say_number(many, indian)} {word}" + (f"{' and' if rest < 100 else ''} {say_number(rest, indian)}" if rest else "")


def say_ordinal(n: int) -> str:
    if n <= 20:
        return _ORDINALS[n]
    return "thirtieth" if n == 30 else f"{_TENS[n // 10]}-{_ORDINALS[n % 10]}"


def say_time(at: time, part: bool = False) -> str:
    if at.minute == 0 and at.hour in (0, 12):
        return "noon" if at.hour else "midnight"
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
    return f"{words} {'in the morning' if at.hour < 12 else 'in the afternoon' if at.hour < 17 else 'in the evening' if at.hour < 21 else 'at night'}" if part else words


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
    return f"{say_number(amount, currency == 'INR')} {one if amount == 1 else many}"


def say_phone(number: str) -> str:
    """An Indian mobile number in two groups of five, an American one as 3, 3 and 4, and any other with its country code."""
    digits, country = re.sub(r"\D", "", number), ""
    if number.strip().startswith("+") and digits.startswith("1") and len(digits) == 11:
        groups = [digits[1:4], digits[4:7], digits[7:]]
    else:
        if number.strip().startswith("+") and not digits.startswith("91"):
            country = f"plus {' '.join(digits[:-10])}, "
        groups = [digits[-10:-5], digits[-5:]]
    return country + ", ".join(" ".join(g) for g in groups)


def tidy_name(name: str) -> str:
    """Speech-to-text may write RIA or riya. A voice would spell the first one out."""
    name = " ".join(name.split())
    return name.title() if name.islower() or (name.isupper() and len(name) > 2) else name


_ABBREVIATIONS = set("OTP UPI PAN ATM USA EMI NEFT IMPS ICICI AXIS".split())


def tidy_capitals(text: str) -> str:
    """Speech-to-text sometimes writes a short name as if it were letters. Real abbreviations stay."""
    return re.sub(r"\b[A-Z]{3,20}\b", lambda m: m[0].capitalize() if re.search("[AEIOU]", m[0]) and m[0] not in _ABBREVIATIONS else m[0], text)


_NUMBER = r"\d{1,12}(?:,\d{2,3}){0,5}"
_ISO = re.compile(r"(?<![\w-])(\d{4})-(\d\d)-(\d\d)(?![\w-])")
_SUM = re.compile(rf"(?:(₹|\bRs\b\.?|\bINR\b|\$|£|€)\s{{0,2}}({_NUMBER})(?:\.(\d\d))?(?:/-)?(?:\s(?:rupees?|dollars?|pounds?|euros?)\b)?|(?<![\w,.])({_NUMBER})(?:\.(\d\d))?(?:/-)?\s{{0,2}}(rupee|dollar|pound|euro)s?\b)(?!\d)", re.I)
_CALL = re.compile(r"(?<![\w,.])(?:\+\d{1,3}[ .-]{0,2})?\(?\d{3,5}\)?(?:[ .-]{0,2}\d{3,6}){1,3}(?![\w,]\d|\w)")
_CLOCK = re.compile(r"(?<![\w:.,])(\d{1,2})(?:[:.](\d\d))?\s{0,2}([ap])(?:m\b|\.m\.)|(?<![\w:.,])([01]?\d|2[0-3]):([0-5]\d)(?![\w:])", re.I)
_COMMAS = re.compile(r"(?<![\w,.])\d{1,3}(?:,\d{2,3}){1,5}(?![\w]|,\d|\.\d)")
_PART_SAID = re.compile(r"\b(?:morning|afternoon|evening|tonight|night)\b", re.I)
_SIGNS = {"₹": "INR", "r": "INR", "i": "INR", "$": "USD", "d": "USD", "£": "GBP", "p": "GBP", "€": "EUR", "e": "EUR"}


def aloud(text: str, today: date) -> str:
    """The AI is asked to write words, but sometimes writes figures. A voice reads "Rs. 1,50,000" and "20:00" badly, so they become words here."""
    if not re.search(r"\d", text):
        return text
    whole = lambda n: int(n.replace(",", ""))  # noqa: E731

    def day(m: re.Match) -> str:
        try:
            return say_date(date(*map(int, m.groups())), today, full=True)
        except ValueError:
            return m[0]

    def money(m: re.Match) -> str:
        currency = _SIGNS[(m[1] or m[6])[0].lower()]
        change = int(m[3] or m[5] or 0)
        return say_money(whole(m[2] or m[4]), currency) + (f" and {say_number(change)} {_CHANGE[currency]}" if change else "")

    def phone(m: re.Match) -> str:
        return say_phone(m[0]) if 10 <= len(re.sub(r"\D", "", m[0])) <= 15 else m[0]

    said_part = _PART_SAID.search(text)

    def clock(m: re.Match) -> str:
        hour, minute = int(m[1] or m[4]), int(m[2] or m[5] or 0)
        if m[3]:
            if not 1 <= hour <= 12 or minute > 59:
                return m[0]
            hour = hour % 12 + (12 if m[3].lower() == "p" else 0)
        end = "." if m[0].endswith(".") and not text_after(m).strip() else ""
        return say_time(time(hour, minute), part=not said_part and bool(m[3] or hour > 12)) + end

    text_after = lambda m: m.string[m.end():]  # noqa: E731
    indian = lambda n: bool(re.search(r",\d\d,", n))  # noqa: E731
    for pattern, words in ((_ISO, day), (_SUM, money), (_CALL, phone), (_CLOCK, clock), (_COMMAS, lambda m: say_number(whole(m[0]), indian(m[0])))):
        text = pattern.sub(words, text)
    return text


def join(items: list[str], word: str = "and") -> str:
    return items[0] if len(items) == 1 else f"{', '.join(items[:-1])} {word} {items[-1]}"


class Sentences:
    """Collects streamed text and hands back each sentence once it is complete, so speech can start early."""

    _END = re.compile(r"(?<!\bRs)(?<!\bDr)(?<!\bMr)(?<!\bMs)(?<!\bMrs)(?<!\bSt)(?<!\bNo)(?<!\b[ap]\.m)[.?!।]+[\"')]*(?=\s)|\n+")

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
