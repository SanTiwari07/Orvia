"""Checks every sentence the AI wants to say, before it is spoken. The AI is not trusted to be honest."""
import re

from .spoken import _ONES, _TENS

NOTHING_BOOKED = "Nothing is booked yet."
CANNOT = "I can't do that on this call, but I can take a message."
NOT_SENT = "I haven't passed anything on yet."
NO_PRICE = "I don't have a price for that, and I don't want to guess. I can take a message if that helps."

_WHO = r"\b(?:you're|you are|you've been|that's|that is|it's|it is|i've|i have|we've|we have|booking is|appointment is|order is)\s+(?:\w+\s+){0,2}?"
_BOOKED = re.compile(_WHO + r"(?:booked|reserved|scheduled|rescheduled|confirmed|moved|all set)\b|\bsee you (?:on|at|then|tomorrow)\b", re.I)
_UNDONE = re.compile(_WHO + r"(?:cancelled|canceled|refunded)\b", re.I)
_SENT = re.compile(r"\b(?:i've|i have|we've)\s+(?:\w+\s+){0,1}?(?:passed|sent|logged|recorded|noted|raised|opened)\b", re.I)
_CONDITION = re.compile(r"\b(?:once|when|if|until|before|not|isn't|unless)\b[^,.;]*$", re.I)
_TRANSFER = re.compile(r"\b(?:i'll|i will|let me|i'm going to|i am going to|i'm|i can)\s+(?:\w+\s+){0,2}?(?:(?:transfer|transferring|connect|connecting)\s+(?:you|your call)|(?:put|putting)\s+(?:you|your call)\s+(?:through|on to))\b", re.I)

_TOTAL = re.compile(r"\b(?:total|together|altogether|in all|both|for (?:the )?(?:two|three|four|five|\d)\b)", re.I)

_VALUES = {w: i for i, w in enumerate(_ONES)} | {w: i * 10 for i, w in enumerate(_TENS) if w != "-"}
_NUMBER_WORD = "|".join([*_VALUES, "hundred", "thousand", "lakh"])
_AMOUNT = re.compile(rf"(?:₹|\brs\.?|\binr|\$|£|€)\s*(\d[\d,]*)|\b(\d[\d,]*)\s*(?:rupees?|dollars?|pounds?|euros?|bucks)\b|\b((?:a[\s-]+)?(?:{_NUMBER_WORD})[\s-]+(?:(?:{_NUMBER_WORD}|and|a)[\s-]+)*)(?:rupees?|dollars?|pounds?|euros?|bucks)\b", re.I)


def _value(words: str) -> int:
    total = part = 0
    for w in re.findall(r"[a-z]+", words.lower()):
        if w == "a":
            part = part or 1
        elif w == "hundred":
            part = (part or 1) * 100
        elif w in ("thousand", "lakh"):
            total, part = total + (part or 1) * (1000 if w == "thousand" else 100_000), 0
        else:
            part += _VALUES.get(w, 0)
    return total + part


def amounts(text: str) -> set[int]:
    """Every sum of money in the text, in figures or in words."""
    found = {int((a or b).replace(",", "")) if a or b else _value(c) for a, b, c in _AMOUNT.findall(text)}
    return found - {0}


def _claims(pattern: re.Pattern, sentence: str) -> bool:
    m = pattern.search(sentence)
    return bool(m) and not _CONDITION.search(sentence[: m.start()])


def promises_transfer(sentence: str) -> bool:
    return _claims(_TRANSFER, sentence)


def check(sentence: str, saved: list[str], prices: set[int]) -> str:
    """The sentence itself when it is true, otherwise what to say instead."""
    said = sentence.replace("’", "'")
    if _claims(_UNDONE, said):
        return CANNOT
    if _claims(_BOOKED, said) and not {"book_appointment", "change_appointment"} & set(saved):
        return NOTHING_BOOKED
    if _claims(_SENT, said) and not {"take_message", "open_ticket"} & set(saved):
        return NOT_SENT
    known = set(prices)
    if _TOTAL.search(said):  # "that's eight hundred rupees for two"
        known |= {p * n for p in prices for n in range(2, 11)} | {a + b for a in prices for b in prices}
    if amounts(said) - known:
        return NO_PRICE
    return sentence
