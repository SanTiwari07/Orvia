"""The action gate. The AI can only ask. This code decides, and writes down every decision.

1. Is this action on the agent's list?      5. Did the caller clearly say yes after the full read-back?
2. Are the details complete and valid?      6. Is it still available?
3. Is this the caller's latest request?     7. Has it already been done?
4. Is this the right person, if private?
"""
import hashlib
import logging
import secrets
import sqlite3
from dataclasses import dataclass, replace

from pydantic import ValidationError

from .actions import ASKS, AlreadyDone, CannotDo, Context, NeedsDetail as MissingDetail, allowed, as_json
from .db import stamp, transaction
from .listening import is_clear_yes

log = logging.getLogger(__name__)
NO_MATCH = "I can't find an order with those details. Could you check the order number, and the last four digits of the phone number on it?"
SAVE_FAILED = "Sorry, I couldn't save that just now, so nothing is confirmed. Shall I try again, or take a message?"


@dataclass(frozen=True)
class Pending:
    """One exact request, waiting for the caller's yes."""

    id: str
    action: str
    details: dict
    read_back: str
    question: str


@dataclass(frozen=True)
class Blocked:
    pass


@dataclass(frozen=True)
class NeedsDetail:
    ask: str
    say: str = ""  # the question itself, when it needs no thought


@dataclass(frozen=True)
class Unavailable:
    say: str


@dataclass(frozen=True)
class ReadBack:
    pending: Pending


@dataclass(frozen=True)
class Found:
    facts: str
    say_first: str


@dataclass(frozen=True)
class NotConfirmed:
    pass


@dataclass(frozen=True)
class Saved:
    say: str
    action: str


@dataclass(frozen=True)
class AlreadySaved:
    say: str


@dataclass(frozen=True)
class Failed:
    say: str


class Gate:
    def __init__(self, ctx: Context) -> None:
        self.ctx = ctx
        self.actions = {a.id: a for a in allowed(ctx.content)}
        self.pending: Pending | None = None
        self.saved: list[str] = []
        self.unfinished = ""  # the last thing that was read back and never saved

    def request(self, action_id: str, given: dict) -> Blocked | NeedsDetail | Unavailable | ReadBack | Found | AlreadySaved:
        self.drop("replaced")  # 3: a new request always replaces the old one
        action = self.actions.get(action_id)
        if not action:  # 1
            self._note(action_id, given, "blocked")
            return Blocked()
        try:  # 2
            details = action.resolve(self.ctx, action.Details.model_validate(given))
        except ValidationError as e:
            fields = ", ".join(sorted({str(x["loc"][0]) for x in e.errors() if x["loc"]}))
            self._note(action_id, given, "needs detail")
            first = next((f for f in action.Details.model_fields if f in fields.split(", ")), "")
            return NeedsDetail(f"Missing or not valid: {fields}. Ask the caller for it.", ASKS.get(first, ""))
        except MissingDetail as e:
            self._note(action_id, given, "needs detail")
            return NeedsDetail(str(e), e.say)
        except AlreadyDone as e:
            return AlreadySaved(str(e))
        if action.private and not action.verified(self.ctx, details):  # 4
            self._note(action_id, details, "not verified")
            return Unavailable(NO_MATCH)
        if not action.saves:
            facts, first = action.find(self.ctx, details)
            self._note(action_id, details, "looked up")
            return Found(facts, first)
        if self._done(action_id, details):  # 7
            self.unfinished = ""
            return AlreadySaved(self._already(action, details) if action_id != "take_message" else "I've already passed that on.")
        try:  # 6
            action.check(self.ctx, details)
        except CannotDo as e:
            self._note(action_id, details, "unavailable")
            return Unavailable(str(e))
        self.pending = Pending(secrets.token_hex(4), action_id, details, action.read_back(self.ctx, details), self.ctx.t(action.question))
        return ReadBack(self.pending)

    def again(self, old: Pending) -> ReadBack | Unavailable:
        """The same request once more, after a side question. It is read back in full and needs its own yes."""
        action = self.actions[old.action]
        try:
            action.check(self.ctx, old.details)
        except CannotDo as e:
            self._note(old.action, old.details, "unavailable")
            return Unavailable(str(e))
        self.pending = replace(old, id=secrets.token_hex(4), read_back=action.read_back(self.ctx, old.details), question=self.ctx.t(action.question))
        return ReadBack(self.pending)

    def confirm(self, request_id: str, answer: str, *, heard: bool, keypad: bool = False) -> NotConfirmed | Unavailable | Saved | AlreadySaved | Failed:
        pending = self.pending
        if not pending or pending.id != request_id:  # 3
            return NotConfirmed()
        if not heard or not (answer == "1" if keypad else is_clear_yes(answer, pending.read_back)):  # 5
            return NotConfirmed()
        self.pending = None
        action = self.actions[pending.action]
        try:
            with transaction(self.ctx.db):
                if self._done(pending.action, pending.details):  # 7
                    return AlreadySaved(self._already(action, pending.details))
                action.check(self.ctx, pending.details, late=True)  # 6
                action.save(self.ctx, pending.details)
                self._note(pending.action, pending.details, "saved", action.result(self.ctx, pending.details))
        except CannotDo as e:
            self._note(pending.action, pending.details, "unavailable")
            return Unavailable(str(e))
        except sqlite3.Error:
            log.exception("Saving %s failed for call %s", pending.action, self.ctx.call_id)
            self._note(pending.action, pending.details, "failed")
            return Failed(SAVE_FAILED)
        self.saved.append(pending.action)
        self.unfinished = ""
        said = action.saved(self.ctx, pending.details)
        if self.ctx.lang != "en":
            return Saved(said, pending.action)
        return Saved({"book_appointment": f"You're {said}", "change_appointment": f"That's {said}", "open_ticket": f"That's {said}"}.get(pending.action, said), pending.action)

    def _already(self, action, details: dict) -> str:
        said = action.saved(self.ctx, details)
        return f"That's already {said}" if self.ctx.lang == "en" else f"{self.ctx.t('already')} {said}"

    def drop(self, why: str) -> None:
        """An unconfirmed request is cancelled, never kept for later."""
        if self.pending:
            self._note(self.pending.action, self.pending.details, why)
            self.unfinished = self.pending.action
            self.pending = None

    def _key(self, action_id: str, details: dict) -> str:
        return hashlib.sha256(f"{self.ctx.call_id}|{action_id}|{as_json(details)}".encode()).hexdigest()

    def _done(self, action_id: str, details: dict) -> bool:
        return bool(self.ctx.db.execute("SELECT 1 FROM actions WHERE unique_key = ?", (self._key(action_id, details),)).fetchone())

    def _note(self, action_id: str, details: dict, decision: str, result: str | None = None) -> None:
        self.ctx.db.execute("INSERT INTO actions (business_id, call_id, action, details, decision, result, unique_key, at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                            (self.ctx.business_id, self.ctx.call_id, action_id, as_json(details), decision, result, self._key(action_id, details) if decision == "saved" else None, stamp(self.ctx.now())))
