"""Reads an owner's job description into duties, facts, limits and handover rules.

Plain rules, so the result is the same every time and costs nothing. Whatever the rules cannot place
goes back to the owner in `unsure`. Nothing is dropped and nothing is invented.
"""
import re
import textwrap
from dataclasses import dataclass, field
from datetime import time

from . import booking, numbers
from .spoken import DAYS


@dataclass
class Service:
    name: str
    minutes: int = 30
    price: int | None = None


@dataclass
class Fact:
    topic: str
    value: str


@dataclass
class HandoverRule:
    when: str
    to: str
    phone: str | None = None


@dataclass
class Missing:
    topic: str
    question: str
    why: str


@dataclass
class Job:
    role: str = "receptionist"
    business: str = ""
    duties: list[str] = field(default_factory=list)
    hours: booking.Hours | None = None
    facts: list[Fact] = field(default_factory=list)
    limits: list[str] = field(default_factory=list)
    handover: list[HandoverRule] = field(default_factory=list)
    services: list[Service] = field(default_factory=list)
    actions: list[str] = field(default_factory=list)
    missing: list[Missing] = field(default_factory=list)
    unsure: list[str] = field(default_factory=list)


_NEVER = r"(?:you (?:must|should|can|may) )?(?:never|not|do not|don't|dont|avoid|must not|mustn't|cannot|can't|no)\b"
_LIMIT = re.compile(rf"^(?:please )?{_NEVER}", re.I)
_HANDOVER = re.compile(r"\b(?:send|transfer|pass|put|forward|connect|hand)\b.*?\b(?:to|with)\s+(me|us|my \w+|the \w+|[A-Z]\w+)|\b(?:call|ring|phone) (me|us)\b")
_IDENTITY = re.compile(r"^(?:you are|you're|you will be|act as|you handle|you do|you run)\b(.*)", re.I)
_TITLE = re.compile(r"^(?:the )?(?:front desk|reception|receptionist|order support|customer support|help ?desk|phone support)\b(.*)", re.I)
_DAY_OFF = re.compile(r"^(?:we(?:'re| are) )?(?:closed|shut)\b", re.I)
_DUTY = re.compile(r"^(?:please |you should |you will |also |always )?(?:tell|take|answer|book|help|give|explain|check|ask|collect|note|greet|handle|look|record|offer|remind|provide|share|respond|let|find|log|create|open a|make|schedule|arrange|get|confirm|inform|update|track|deal|report)\b", re.I)
_CLOCK = r"(\d{1,2}(?:[:.]\d{2})?)\s*(am|pm)?"
_RANGE = re.compile(rf"{_CLOCK}\s*(?:to|-|–|until|till)\s*{_CLOCK}", re.I)
_DAY = r"(mon|tue|wed|thu|fri|sat|sun)[a-z]*"
_PRICE = re.compile(r"([a-z][a-z ]*?)\s*(?:is|are|costs?|:|for|at|(?=[₹$£€]))\s*(₹|rs\.?|inr|\$|£|€)?\s*(\d[\d,]*)\s*(rupees|dollars|pounds|euros|rs)?\b", re.I)
_TOPICS = {"parking": "Parking", "park": "Parking", "address": "Address", "located": "Address", "cancel": "Cancellation policy", "return": "Returns", "refund": "Refunds", "deliver": "Delivery", "payment": "Payment", "card": "Payment", "upi": "Payment", "wifi": "Wi-Fi"}


def _sentences(text: str) -> list[str]:
    text = re.sub(r"\b([ap])\.\s?m\.(?=\s+[A-Z]|\s*$)", r"\1m.", text.replace("’", "'"), flags=re.M)
    text = re.sub(r"\b([ap])\.\s?m\.?", r"\1m", text, flags=re.I)
    parts = re.split(r"(?<!\bRs)[.!?](?=\s|$)|[\n;•]+", text)
    out = []
    for part in (p for long in parts for p in textwrap.wrap(long, 400) or [""]):  # speech can arrive without a single full stop
        # "Take bookings and never offer discounts" holds a duty and a limit.
        for piece in re.split(rf",?\s+(?:and|but)\s+(?={_NEVER})", part, flags=re.I):
            if piece := piece.strip(" \t-*,"):
                out.append(piece)
    return out


def _cap(text: str) -> str:
    return text[:1].upper() + text[1:]


def _days(text: str) -> list[int]:
    low = text.lower()
    if re.search(r"\b(every ?day|daily|all week|seven days)\b", low):
        return list(range(7))
    names = [d.lower()[:3] for d in DAYS]
    found: list[int] = []
    for a, b in re.findall(rf"\b{_DAY}\s*(?:to|-|–|through)\s*{_DAY}\b", low):
        i, j = names.index(a), names.index(b)
        found += [(i + k) % 7 for k in range((j - i) % 7 + 1)]
    found += [names.index(d) for d in re.findall(rf"\b{_DAY}\b", low)]
    found += [0, 1, 2, 3, 4] * bool(re.search(r"\bweekdays\b", low)) + [5, 6] * bool(re.search(r"\bweekends?\b", low))
    return sorted(set(found))


def _span(m: re.Match) -> tuple[time, time] | None:
    start, start_part, end, end_part = m.groups()
    hour = lambda t: int(re.split(r"[:.]", t)[0])
    if not start_part:
        start_part = "am" if 5 <= hour(start) <= 11 else "pm"
    if not end_part:
        end_part = "pm" if hour(end) <= 12 else ""
    a, b = booking.parse_time(f"{start} {start_part}"), booking.parse_time(f"{end} {end_part}".strip())
    return (a, b) if a and b and a < b else None


def _read_hours(sentence: str) -> booking.Hours | None:
    if not re.search(r"\b(open|opening|hours|timings?|closed|from)\b", sentence, re.I):
        return None
    given: dict[int, tuple[time, time]] = {}
    closed: set[int] = set()
    default, waiting, closing = None, [], False
    for clause in re.split(r",|\band\b(?!\s+closed)|(?=\bclosed\b)", sentence, flags=re.I):
        days, times = _days(clause), _RANGE.search(clause)
        span = _span(times) if times else None
        closing = not span and (closing or "closed" in clause.lower())
        if closing:
            closed.update(days)
        elif span and (days or waiting):
            given.update(dict.fromkeys(waiting + days, span))
            waiting = []
        elif span:
            default = span
        else:
            waiting += days
    if not given and not default:
        return None
    return {d: None if d in closed else given.get(d, default) for d in range(7)}


def _read_handover(sentence: str) -> HandoverRule | None:
    m = _HANDOVER.search(sentence)
    if not m and (work := re.match(r"(?:pass|send|forward|transfer|hand) (?:any |all )?([\w ]{3,60}?) (?:on |over )?to ((?:me|us)|(?:my |the )?(?:owner|manager|boss|team|staff))\b", sentence, re.I)):
        who = re.sub(r"^(?:my|the) ", "", work[2].lower())
        return HandoverRule("angry" if re.search(r"\bcomplain", work[1], re.I) else f"the call is about {work[1].lower()}", "owner" if who in ("me", "us") else who)
    if not m:
        return None
    who = (m[1] or m[2]).removeprefix("my ").removeprefix("the ")
    low = sentence.lower()
    condition = re.search(r"\b(?:if|when|whenever)\s+(?:someone|somebody|a caller|the caller|anyone|they|callers?)?\s*(?:is|are|gets?|sounds?)?\s*(.+?)(?:,|\s+(?:send|transfer|pass|put|forward|connect|hand|call|ring|phone)\b)", low)
    if re.search(r"\b(angry|upset|furious|rude|complain\w*|unhappy)\b", low):
        when = "angry"
    elif re.search(r"\b(a (?:real )?(?:person|human)|speak to|talk to|asks? for (?:me|the))\b", low):
        when = "asks for a person"
    else:
        when = condition[1].strip() if condition else "asks for a person"
    phone = re.search(r"\+?\d[\d\s()-]{7,}\d", sentence)
    try:
        number = numbers.to_international(phone[0]) if phone else None
    except numbers.BadNumber:
        number = None
    return HandoverRule(when, "owner" if who in ("me", "us", "owner") else who, number)


def _singular(word: str) -> str:
    return re.sub(r"(?<=[a-z]{3}[^s])s$", "", word.strip())


def _add_service(job: Job, name: str, price: int | None = None, minutes: int | None = None) -> None:
    name = _cap(_singular(re.sub(r"^(?:a|an|the|our|any|new|all)\b\s*", "", name.strip().lower())))
    if not name or name.lower() in ("the", "appointment", "call"):
        return
    known = next((s for s in job.services if s.name == name), None)
    if not known:
        job.services.append(known := Service(name))
    known.price = price or known.price
    known.minutes = minutes or known.minutes


_LONG = re.compile(r"\b(?:(\d+(?:\.\d+)?|an?)\s*(?:hours?|hrs?)(\s+and\s+a\s+half)?|(half)\s+an\s+hour|(\d+)\s*min(?:ute)?s?)\b", re.I)


def _length(text: str) -> int | None:
    m = _LONG.search(text)
    if not m:
        return None
    hours, and_half, half, minutes = m.groups()
    if minutes or half:
        return int(minutes or 30)
    return round(60 * (float(hours) if hours[0].isdigit() else 1)) + (30 if and_half else 0)


def _read_prices(job: Job, sentence: str) -> bool:
    found = [m for m in _PRICE.finditer(_LONG.sub(lambda m: "~" * len(m[0]), sentence)) if m[2] or m[4] or re.search(r"\bcosts?\b|\bprices?\b", sentence, re.I)]
    for m, after in zip(found, [*(n.start() for n in found[1:]), len(sentence)]):
        _add_service(job, re.sub(r"^\s*(?:and|prices?|our)\b", "", m[1].strip()), int(m[3].replace(",", "")), _length(sentence[m.end():after]))
    if not found and (m := re.match(r"([\w ]+?)\s+(?:takes?|lasts?)\s+(.+)", sentence, re.I)) and (length := _length(m[2])):
        _add_service(job, m[1], minutes=length)
        return True
    return bool(found)


def _read_role(job: Job, about: str) -> None:
    low = about.lower()
    if re.search(r"\border|\bdeliver", low):
        job.role = "order support"
    if m := re.search(r"\b(?:for|at) (?:my|our|the|a) ([\w' -]+)", about) or re.search(r"\b(?:for|at) ([A-Z][\w'&-]*(?: [A-Z&][\w'&-]*)*)", about):
        job.business = m[1].strip()


def _suggest(job: Job) -> None:
    duties = " ".join(job.duties).lower()
    if re.search(r"\bbook|\bappointment|\breserv|\bschedul", duties):
        job.actions += ["check_times", "book_appointment", "change_appointment"]
    if re.search(r"\border|\bdeliver|\bparcel", duties) or job.role == "order support":
        job.actions.append("look_up_order")
    if re.search(r"\bticket|\bproblem|\bissue|\bdamaged|\bcomplaint", duties):
        job.actions.append("open_ticket")


def find_missing(job, has_contact: bool = False) -> list[Missing]:
    """Works for a job that was just read and for a saved agent, so both ask for the same things."""
    missing = []
    books = "book_appointment" in job.actions
    asks_price = re.search(r"\b(price|cost|charge|rate)", " ".join(job.duties), re.I)
    if (asks_price or books) and not any(s.price for s in job.services):
        missing.append(Missing("Prices", "What does each service cost?", "Callers ask this most. Without prices the agent has to say it does not know."))
    if books and not job.hours:
        missing.append(Missing("Opening hours", "Which days and times are you open?", "The agent only offers times when you are open."))
    if not has_contact and any(h.phone is None for h in job.handover):
        missing.append(Missing("Handover contact", "Which number should those calls go to?", "Until this is set, the agent takes a message instead."))
    if books and not any(f.topic == "Cancellation policy" for f in job.facts):
        missing.append(Missing("Cancellation policy", "How much notice do callers need to give to cancel or move a booking?", "Callers ask this while booking."))
    return missing


def read_job(text: str) -> Job:
    job, days_off = Job(), set()
    for sentence in _sentences(text):
        if m := _IDENTITY.match(sentence) or _TITLE.match(sentence):
            _read_role(job, m[0])
        elif _LIMIT.match(sentence):  # before handover, or "never send calls to me" would allow it
            job.limits.append(_cap(sentence))
        elif rule := _read_handover(sentence):
            job.handover.append(rule)
        elif hours := _read_hours(sentence):
            job.hours = {d: hours[d] or (job.hours or {}).get(d) for d in range(7)}
        elif _DAY_OFF.match(sentence) and (off := _days(sentence)):
            days_off.update(off)
        elif _DUTY.match(sentence):
            job.duties.append(_cap(sentence))
            if m := re.match(r"(?:take|make|handle|schedule) ([\w ]+?) (?:bookings?|appointments?)|(?:book|schedule) ([\w ]+)", sentence, re.I):
                for name in re.split(r",| and | or ", m[1] or m[2]):
                    _add_service(job, name)
        elif _read_prices(job, sentence):
            continue
        elif topic := next((t for word, t in _TOPICS.items() if re.search(rf"\b{word}", sentence, re.I)), None):
            job.facts.append(Fact(topic, _cap(sentence)))
        elif re.match(r"(?:we|our|there)\b", sentence, re.I):
            job.facts.append(Fact("About the business", _cap(sentence)))
        else:
            job.unsure.append(_cap(sentence))
    if job.hours:
        job.hours = {d: None if d in days_off else t for d, t in job.hours.items()}
    _suggest(job)
    job.missing = find_missing(job)
    return job
