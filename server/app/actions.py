"""Everything an agent could ever do. An owner picks from this list, and the AI cannot add to it.

Each action says what it needs, whether it can be done right now, how to read it back, and how to save it.
"""
import json
import re
import sqlite3
from collections.abc import Callable
from dataclasses import dataclass
from difflib import SequenceMatcher
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from pydantic import BaseModel, Field

from . import booking, languages, numbers, private, scan
from .agents import Content, read
from .db import stamp
from .jobs import Service
from .spoken import DAYS, join, say_date, say_phone, say_time, tidy_name


class NeedsDetail(Exception):
    """Something is missing or wrong. The text tells the AI what to ask. With `say`, the caller is asked at once, without waiting for the AI."""

    def __init__(self, ask: str, say: str = "") -> None:
        super().__init__(ask)
        self.say = say


# What code asks when one of these is missing. One question at a time, in the order the action needs them.
ASKS = {"day": "Which day would you like?", "time": "What time would suit you?", "name": "What name shall I put it under?", "phone": "What's the best number to reach you on?",
        "about": "And what's it about?", "issue": "And what went wrong?", "order_number": "What's the order number?", "phone_last_four": "And the last four digits of the phone number on the order?"}


class CannotDo(Exception):
    """It cannot be done right now. The text is said to the caller as it is."""


class AlreadyDone(Exception):
    pass


@dataclass
class Context:
    """One call, and everything its actions are allowed to touch."""

    db: sqlite3.Connection
    call_id: str
    business_id: int
    business: str
    currency: str
    content: Content
    caller: str | None
    contact: tuple[str, str] | None
    now: Callable[[], datetime]
    lang: str = "en"  # what the caller speaks now
    spelled: str = ""  # a name the caller spelled out, which is worth more than anything heard later

    def t(self, english: str, **values: object) -> str:
        return languages.t(self.lang, english, **values)

    def time(self, at: time, part: bool = False) -> str:
        return say_time(at, part) if self.lang == "en" else languages.say_time(at, self.lang)

    def date(self, day: date, full: bool = False) -> str:
        return say_date(day, self.today(), full) if self.lang == "en" else languages.say_date(day, self.today(), self.lang, full)

    def either(self, items: list[str]) -> str:
        return join(items, "or" if self.lang == "en" else languages.OR[self.lang])

    @classmethod
    def for_call(cls, db: sqlite3.Connection, call: sqlite3.Row, clock: Callable[[], datetime], countries: list[str]) -> "Context":
        b = db.execute("SELECT * FROM businesses WHERE id = ?", (call["business_id"],)).fetchone()
        zone = ZoneInfo(b["timezone"])
        content = scan.with_name(read(db, b["id"], call["version_id"]), b)
        people = [(b["contact_name"] or "someone", b["contact_phone"]), *(("someone", h.phone) for h in content.handover)]
        contact = next(((name, phone) for name, phone in people if numbers.can_transfer(db, b["id"], phone, countries)), None)
        return cls(db, call["id"], b["id"], b["name"], b["currency"], content, call["caller"], contact, lambda: clock().astimezone(zone), content.languages[0])

    def stopped(self) -> bool:
        """True once the business is suspended, or its data or this caller's data is deleted, even in the middle of a call."""
        row = self.db.execute("SELECT b.status, c.forgotten_at FROM calls c JOIN businesses b ON b.id = c.business_id WHERE c.id = ?", (self.call_id,)).fetchone()
        return not row or row["status"] == "suspended" or bool(row["forgotten_at"])

    def today(self) -> date:
        return self.now().date()

    def local(self, stored: str) -> datetime:
        return datetime.fromisoformat(stored).astimezone(self.now().tzinfo)

    def taken_on(self, day: date, ignoring: int | None = None) -> set[datetime]:
        start = datetime.combine(day, time(), self.now().tzinfo)
        rows = self.db.execute("SELECT starts_at FROM appointment_slots WHERE business_id = ? AND starts_at >= ? AND starts_at < ? AND appointment_id IS NOT ?",
                               (self.business_id, stamp(start), stamp(start + timedelta(days=1)), ignoring))
        return {self.local(r["starts_at"]) for r in rows}

    def own_appointment(self) -> sqlite3.Row | None:
        return self.db.execute("SELECT * FROM appointments WHERE business_id = ? AND call_id = ? AND status = 'booked' ORDER BY id DESC LIMIT 1", (self.business_id, self.call_id)).fetchone()

    def phone(self, given: str | None) -> str | None:
        if not given:
            return self.caller
        said = private.said_digits(given)  # the AI sometimes passes on the words, such as "nine eight seven"
        try:
            return numbers.to_international(given if re.search(r"\d{5}", given) else f"{'+' * given.strip().startswith('+')}{said}")
        except numbers.BadNumber:
            raise NeedsDetail("That phone number is not complete. Ask for it again.", "Sorry, I didn't get the whole number. Could you say it once more?") from None


class Action:
    id: str
    tells_ai: str
    saves = True
    private = False
    Details: type[BaseModel]
    question = "Is that right?"

    def resolve(self, ctx: Context, given: BaseModel) -> dict:
        """Exact, complete details, or NeedsDetail."""
        return given.model_dump()

    def check(self, ctx: Context, d: dict, late: bool = False) -> None:
        """Raises CannotDo when it is not possible right now. `late` means the caller has already said yes."""

    def verified(self, ctx: Context, d: dict) -> bool:
        return True

    def read_back(self, ctx: Context, d: dict) -> str: ...
    def save(self, ctx: Context, d: dict) -> None: ...
    def saved(self, ctx: Context, d: dict) -> str: ...
    def result(self, ctx: Context, d: dict) -> str:
        """One line for the owner's list of calls."""
    def find(self, ctx: Context, d: dict) -> tuple[str, str]:
        """For actions that only look something up: facts for the AI, and anything the caller must hear first."""


# Appointments ------------------------------------------------------------------------------------

def _service(ctx: Context, name: str) -> Service:
    said = name.lower()
    for s in ctx.content.services:
        if s.name.lower() in said or said in s.name.lower():
            return s
    offered = ", ".join(s.name for s in ctx.content.services) or "none yet"
    raise NeedsDetail(f"That service is not offered. Services: {offered}. Ask which one they want.")


def _day(ctx: Context, said: str) -> date:
    day = booking.parse_day(languages.day_in_english(said), ctx.today())
    if not day or day < ctx.today():
        raise NeedsDetail("The day is not clear, or has already passed. Ask which day they want.", "Sorry, which day was that?")
    return day


_NOT_A_NAME = re.compile(r"\W*|(?:the |a |an )?(?:caller|customer|client|user|guest|person|someone|somebody|unknown|anonymous|unnamed|name|first name|full name|sir|madam|ma'am|none|null|nil|n/?a|not (?:provided|given|known|specified|sure)|tbd|test|placeholder)\W*", re.I)


def _name(ctx: Context, said: str) -> str:
    if _NOT_A_NAME.fullmatch(said.strip()):
        raise NeedsDetail("The caller has not said their name. Ask for it, and never fill in one yourself.", ASKS["name"])
    name = tidy_name(languages.name_in_our_letters(said))
    first, _, rest = name.partition(" ")
    if ctx.spelled and SequenceMatcher(None, first.lower(), ctx.spelled.lower()).ratio() >= 0.5:
        return f"{ctx.spelled} {rest}".strip()
    return name


def _on(ctx: Context, day: date) -> str:
    if ctx.lang != "en":
        return ctx.date(day)
    words = say_date(day, ctx.today())
    return words if words in ("today", "tomorrow") else f"on {words}"


def _cap(text: str) -> str:
    return text[:1].upper() + text[1:]


def _why_closed(ctx: Context, day: date, minutes: int, taken: set[datetime]) -> str | None:
    """The sentence a caller must hear first when a whole day is impossible."""
    if (day - ctx.today()).days > booking.FURTHEST:
        return ctx.t("I can only book up to three months ahead.")
    if not (ctx.content.hours or {}).get(day.weekday()):
        return ctx.t("We're closed on {day}s.", day=DAYS[day.weekday()] if ctx.lang == "en" else languages.weekday(day, ctx.lang))
    if not booking.open_times(ctx.content.hours, minutes, day, taken, ctx.now()):
        when = ctx.date(day)
        return ctx.t("There's nothing left today.") if day == ctx.today() else ctx.t("{When} is fully booked.", When=_cap(when), when=when)
    return None


def _offer(ctx: Context, day: date, minutes: int, near: time | None, ignoring: int | None) -> str:
    hours, now = ctx.content.hours or {}, ctx.now()
    times = booking.open_times(hours, minutes, day, ctx.taken_on(day, ignoring), now)
    if times and near:
        gap = lambda t: abs((t.hour - near.hour) * 60 + t.minute - near.minute)
        picks = sorted(sorted(times, key=gap)[:2])
        return ctx.t("I have {times} instead. Would {those} work?", times=ctx.either([ctx.time(t) for t in picks]), those="either of those" if len(picks) > 1 else "that")
    found = booking.nearest(hours, minutes, min(day, now.date() + timedelta(days=booking.FURTHEST - 14)), lambda d: ctx.taken_on(d, ignoring), now)
    if not found:
        return ctx.t("I can't see another time soon. Shall I take a message instead?")
    day, times = found
    picks = booking.spread(times, 2)
    return ctx.t("The nearest I have is {when}, at {times}. Would {those} work?", when=ctx.date(day), times=ctx.either([ctx.time(t, part=True) for t in picks]), those="either of those" if len(picks) > 1 else "that")


def _check_slot(ctx: Context, start: datetime, minutes: int, late: bool, ignoring: int | None = None) -> None:
    day, at = start.date(), start.timetz().replace(tzinfo=None)
    taken = ctx.taken_on(day, ignoring)
    if why := _why_closed(ctx, day, minutes, taken):
        raise CannotDo(f"{why} {_offer(ctx, day, minutes, None, ignoring)}")
    if at in booking.open_times(ctx.content.hours, minutes, day, taken, ctx.now()):
        return
    opens, closes = ctx.content.hours[day.weekday()]
    if taken & set(booking.slots_for(start, minutes)):
        why = ctx.t("Sorry, {time} {on} has just gone." if late else "{Time} {on} is taken.", time=ctx.time(at), Time=_cap(ctx.time(at)), on=_on(ctx, day))
    elif start <= ctx.now():
        why = ctx.t("That time has already passed.")
    elif at < opens or at >= closes:
        why = ctx.t("We're not open at {time} {on}.", time=ctx.time(at, part=True), on=_on(ctx, day))
    else:
        why = ctx.t("I can't fit that in at {time}.", time=ctx.time(at))
    raise CannotDo(f"{why} {_offer(ctx, day, minutes, at, ignoring)}")


def _when(ctx: Context, stored: str) -> str:
    at = ctx.local(stored)
    if ctx.lang != "en":
        return f"{_on(ctx, at.date())} {ctx.time(at.time())}"
    return f"{_on(ctx, at.date())} at {say_time(at.time())}"


def _when_exactly(ctx: Context, stored: str) -> str:
    at = ctx.local(stored)
    return f"{say_date(at.date(), ctx.today(), full=True)}, at {say_time(at.time(), part=True)}"


def written(at: datetime) -> str:
    return f"{at:%A} {at.day} {at:%B}, {at.hour % 12 or 12}{f':{at:%M}' if at.minute else ''} {'am' if at.hour < 12 else 'pm'}"


def _hold_slots(ctx: Context, appointment: int, d: dict) -> None:
    ctx.db.executemany("INSERT INTO appointment_slots (business_id, starts_at, appointment_id) VALUES (?, ?, ?)",
                       [(ctx.business_id, stamp(s), appointment) for s in booking.slots_for(datetime.fromisoformat(d["starts_at"]), d["minutes"])])


_DAY = Field(description="The day as the caller said it, such as 'friday', 'tomorrow' or '2027-01-15'")
_TIME = Field(description="24-hour time, such as '15:30'")


class CheckTimes(Action):
    id = "check_times"
    tells_ai = "Look up open appointment times for one day. Use it when the caller asks what is free or has not chosen a time."
    saves = False

    class Details(BaseModel):
        service: str
        day: str = _DAY
        after: str | None = Field(None, description="Only times after this, such as '17:00'")
        before: str | None = Field(None, description="Only times before this")

    def resolve(self, ctx, given):
        service, day = _service(ctx, given.service), _day(ctx, given.day)
        limits = {k: t.isoformat() if (t := booking.parse_time(languages.time_in_english(v or ""))) else None for k, v in (("after", given.after), ("before", given.before))}
        return {"service": service.name, "minutes": service.minutes, "day": day.isoformat()} | limits

    def find(self, ctx, d):
        day, minutes = date.fromisoformat(d["day"]), d["minutes"]
        why = _why_closed(ctx, day, minutes, ctx.taken_on(day)) or ""
        if why:
            found = booking.nearest(ctx.content.hours or {}, minutes, day, ctx.taken_on, ctx.now())
            if not found:
                return "No open times soon. Offer to take a message.", why
            day, times = found
        else:
            times = booking.open_times(ctx.content.hours, minutes, day, ctx.taken_on(day), ctx.now())
        wanted = [t for t in times if (not d["after"] or t >= time.fromisoformat(d["after"])) and (not d["before"] or t < time.fromisoformat(d["before"]))]
        clock = lambda t: t.strftime("%H:%M")  # noqa: E731
        free = join([f"from {clock(a)} to {clock(b)}" if a != b else f"at {clock(a)}" for a, b in booking.stretches(wanted or times)])
        note = "" if wanted else " None are in the part of the day they asked for, so say that first."
        rest = "Any other time is taken or closed." if len(wanted or times) == len(times) else "Check again if they ask about another part of the day."
        return (f"{'The caller has been told why that day is not possible. Nearest day' if why else 'Day'}: {say_date(day, ctx.today())} ({day.isoformat()}). "
                f"Free: every half hour {free}.{note} {rest} If the caller has already named one of these times, use it. "
                f"If not, offer two or three, such as {join([clock(t) for t in booking.spread(wanted or times, 3)])}, and let them choose."), why


class BookAppointment(Action):
    id = "book_appointment"
    tells_ai = "Ask to book an appointment. Call it as soon as you know the service, day, time and the caller's name. The system reads it back and waits for a clear yes."
    question = "Shall I book it?"

    class Details(BaseModel):
        service: str
        day: str = _DAY
        time: str = _TIME
        name: str = Field(min_length=1, max_length=80, description="The name the caller gave. Leave it out if they have not said it")
        phone: str | None = Field(None, description="Only if they give a different number to the one they are calling from")

    def resolve(self, ctx, given):
        service, day, at = _service(ctx, given.service), _day(ctx, given.day), booking.parse_time(languages.time_in_english(given.time))
        if not at:
            raise NeedsDetail("The time is not clear. Ask what time they want.", ASKS["time"])
        start = datetime.combine(day, at, ctx.now().tzinfo)
        return {"service": service.name, "minutes": service.minutes, "starts_at": stamp(start), "name": _name(ctx, given.name), "phone": ctx.phone(given.phone)}

    def check(self, ctx, d, late=False):
        _check_slot(ctx, ctx.local(d["starts_at"]), d["minutes"], late)

    def _what(self, d):
        return f"{'an' if d['service'][0] in 'AEIOU' else 'a'} {d['service'].lower()}"

    def read_back(self, ctx, d):
        if ctx.lang != "en":
            at = ctx.local(d["starts_at"])
            return ctx.t("book", service=d["service"], date=ctx.date(at.date(), full=True), time=ctx.time(at.time()), name=d["name"])
        return f"That's {self._what(d)} on {_when_exactly(ctx, d['starts_at'])}, for {d['name']}."

    def save(self, ctx, d):
        row = ctx.db.execute("INSERT INTO appointments (business_id, call_id, service, starts_at, minutes, name, phone) VALUES (?, ?, ?, ?, ?, ?, ?)",
                             (ctx.business_id, ctx.call_id, d["service"], d["starts_at"], d["minutes"], d["name"], d["phone"]))
        _hold_slots(ctx, row.lastrowid, d)

    def saved(self, ctx, d):
        if ctx.lang != "en":
            return ctx.t("booked", service=d["service"], when=_when(ctx, d["starts_at"]), name=d["name"])
        return f"booked: {self._what(d)} {_when(ctx, d['starts_at'])}, for {d['name']}."

    def result(self, ctx, d):
        return f"Booked: {d['service'].lower()}, {written(ctx.local(d['starts_at']))}, for {d['name']}"


class ChangeAppointment(Action):
    id = "change_appointment"
    tells_ai = "Ask to move the appointment that was booked earlier in this same call. The system reads it back and waits for a clear yes."
    question = "Shall I change it?"

    class Details(BaseModel):
        day: str = _DAY
        time: str = _TIME

    def resolve(self, ctx, given):
        current = ctx.own_appointment()
        if not current:
            raise NeedsDetail("Nothing has been booked in this call, so there is nothing to move. For an older booking, offer to take a message.")
        day, at = _day(ctx, given.day), booking.parse_time(languages.time_in_english(given.time))
        if not at:
            raise NeedsDetail("The time is not clear. Ask what time they want.", ASKS["time"])
        start = stamp(datetime.combine(day, at, ctx.now().tzinfo))
        if start == current["starts_at"]:
            raise AlreadyDone(ctx.t("It's already {when}.", when=_when(ctx, start)))
        moves = ctx.db.execute("SELECT count(*) FROM actions WHERE call_id = ? AND action = ? AND decision = 'saved'", (ctx.call_id, self.id)).fetchone()[0]
        return {"appointment": current["id"], "service": current["service"], "minutes": current["minutes"], "from": current["starts_at"], "starts_at": start, "move": moves + 1}

    def check(self, ctx, d, late=False):
        _check_slot(ctx, ctx.local(d["starts_at"]), d["minutes"], late, ignoring=d["appointment"])

    def read_back(self, ctx, d):
        old = ctx.local(d["from"])
        if ctx.lang != "en":
            at = ctx.local(d["starts_at"])
            return ctx.t("move", service=d["service"], old=f"{ctx.date(old.date()).removesuffix(' को')} {ctx.time(old.time())}", date=ctx.date(at.date(), full=True), time=ctx.time(at.time()))
        return f"That moves your {d['service'].lower()} from {say_date(old.date(), ctx.today())} at {say_time(old.time())} to {_when_exactly(ctx, d['starts_at'])}."

    def save(self, ctx, d):
        ctx.db.execute("UPDATE appointments SET starts_at = ? WHERE id = ? AND business_id = ?", (d["starts_at"], d["appointment"], ctx.business_id))
        ctx.db.execute("DELETE FROM appointment_slots WHERE appointment_id = ? AND business_id = ?", (d["appointment"], ctx.business_id))
        _hold_slots(ctx, d["appointment"], d)

    def saved(self, ctx, d):
        if ctx.lang != "en":
            return ctx.t("moved", service=d["service"], when=_when(ctx, d["starts_at"]).replace(" को ", " "))
        return f"moved: your {d['service'].lower()} is now {_when(ctx, d['starts_at'])}."

    def result(self, ctx, d):
        return f"Moved: {d['service'].lower()}, now {written(ctx.local(d['starts_at']))}"


# Orders ------------------------------------------------------------------------------------------

class LookUpOrder(Action):
    id = "look_up_order"
    tells_ai = "Look up one order. Needs the order number and the last four digits of the phone number used for the order. Ask for both. Never say whether an order exists unless this finds it."
    saves = False
    private = True

    class Details(BaseModel):
        order_number: str = Field(min_length=1, max_length=20)
        phone_last_four: str = Field(pattern=r"^\d{4}$")

    def verified(self, ctx, d):
        """The number must match, and guessing is stopped for this call and for this order."""
        since = stamp(ctx.now() - timedelta(days=1))
        wrong = "SELECT count(*) FROM actions WHERE business_id = ? AND decision = 'not verified' AND "
        if (ctx.db.execute(wrong + "call_id = ?", (ctx.business_id, ctx.call_id)).fetchone()[0] >= 3
                or ctx.db.execute(wrong + "json_extract(details, '$.order_number') = ? AND at > ?", (ctx.business_id, d["order_number"], since)).fetchone()[0] >= 5):
            return False
        row = self._row(ctx, d)
        return bool(row) and row["phone"].endswith(d["phone_last_four"])

    def _row(self, ctx, d):
        return ctx.db.execute("SELECT * FROM orders WHERE business_id = ? AND number = ?", (ctx.business_id, d["order_number"])).fetchone()

    def find(self, ctx, d):
        row = self._row(ctx, d)
        return f"Order {row['number']} for {row['name']}: {row['status']}.", ""


class OpenTicket(Action):
    id = "open_ticket"
    tells_ai = "Ask to record a problem for the team. The system reads it back and waits for a clear yes."
    question = "Shall I send that to the team?"

    class Details(BaseModel):
        issue: str = Field(min_length=3, max_length=300, description="The problem in a few words, such as 'the box arrived damaged'")
        name: str = Field(min_length=1, max_length=80)
        order_number: str | None = None
        phone: str | None = None

    def resolve(self, ctx, given):
        return given.model_dump() | {"issue": given.issue.strip(" ."), "name": _name(ctx, given.name), "phone": ctx.phone(given.phone)}

    def read_back(self, ctx, d):
        if ctx.lang != "en":
            return ctx.t("ticket for order" if d["order_number"] else "ticket", name=d["name"], issue=d["issue"], order=" ".join(d["order_number"] or ""))
        about = f" on order {' '.join(d['order_number'])}" if d["order_number"] else ""
        return f"So that's a note from {d['name']}{about}: {d['issue']}."

    def save(self, ctx, d):
        ctx.db.execute("INSERT INTO tickets (business_id, call_id, order_number, issue, name, phone) VALUES (?, ?, ?, ?, ?, ?)", (ctx.business_id, ctx.call_id, d["order_number"], d["issue"], d["name"], d["phone"]))
        follow_up(ctx, d["name"], d["phone"], d["issue"])

    def saved(self, ctx, d):
        return "sent to the team." if ctx.lang == "en" else ctx.t("ticket sent")

    def result(self, ctx, d):
        return f"Ticket opened: {d['issue']}"


# Messages ----------------------------------------------------------------------------------------

def follow_up(ctx: Context, name: str | None, phone: str | None, wants: str) -> None:
    ctx.db.execute("INSERT INTO follow_ups (business_id, call_id, name, phone, wants, at) VALUES (?, ?, ?, ?, ?, ?)", (ctx.business_id, ctx.call_id, name, phone, wants, stamp(ctx.now())))


class TakeMessage(Action):
    id = "take_message"
    tells_ai = "Ask to pass a message to the business. Needs the caller's name and what it is about. The system reads it back and waits for a clear yes."
    question = "Shall I pass that on?"

    class Details(BaseModel):
        name: str = Field(min_length=1, max_length=80)
        about: str = Field(min_length=3, max_length=300, description="What it is about, in a few words, such as 'a colour appointment'")
        phone: str | None = Field(None, description="Only if they give a different number to the one they are calling from")

    def resolve(self, ctx, given):
        phone = ctx.phone(given.phone)
        if not phone:
            raise NeedsDetail("Their number is not known. Ask for a phone number to call back on.", ASKS["phone"])
        return {"name": _name(ctx, given.name), "about": given.about.strip(" ."), "phone": phone}

    def read_back(self, ctx, d):
        if ctx.lang != "en":
            return ctx.t("message", name=d["name"], about=d["about"], phone=", ".join(languages.say_digits(g.replace(" ", ""), ctx.lang) for g in say_phone(d["phone"]).split(", ") if g.replace(" ", "").isdigit()))
        return f"So that's a message from {d['name']}, about {d['about'].removeprefix('about ')}, and the number is {say_phone(d['phone'])}."

    def save(self, ctx, d):
        follow_up(ctx, d["name"], d["phone"], d["about"])

    def saved(self, ctx, d):
        return f"Thanks, {d['name']}. I've passed that on." if ctx.lang == "en" else ctx.t("message sent", name=d["name"])

    def result(self, ctx, d):
        return f"Left a message: {d['about']}"


CATALOG: dict[str, Action] = {a.id: a for a in (CheckTimes(), BookAppointment(), ChangeAppointment(), LookUpOrder(), OpenTicket(), TakeMessage())}
ALWAYS = ("take_message",)


def allowed(content: Content) -> list[Action]:
    return [CATALOG[i] for i in (*content.actions, *ALWAYS) if i in CATALOG]


def as_json(details: dict) -> str:
    return json.dumps(details, sort_keys=True, ensure_ascii=False, default=str)
