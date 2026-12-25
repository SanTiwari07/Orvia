"""One call from start to finish: who it belongs to, its limits, its result, its minutes and its cost."""
import json
import secrets
import sqlite3
import statistics
from collections.abc import Callable
from datetime import datetime, timedelta

from . import free, limits
from .actions import Context
from .db import stamp, transaction
from .engine import Conversation
from .gate import Gate
from .model import ClaudeModel, GeminiModel, Model, Tokens
from .settings import Settings


class NotAnswering(Exception):
    """This business takes no calls right now. The text can be said to the caller as it is."""


ONLY_DEMO = "This agent can't take calls yet. The free AI may only talk for demo businesses with made-up details."


def make_model(settings: Settings, db: sqlite3.Connection, clock: Callable[[], datetime], http=None) -> Model:
    """The one place that turns AI_CALL_MODEL into an AI."""
    if settings.ai_is_free:
        return GeminiModel(settings.ai_call_model, settings.gemini_api_key.get_secret_value(), http, free.Requests(db, settings, clock))
    return ClaudeModel(settings.ai_call_model, settings.anthropic_api_key.get_secret_value() or "none")


def open_call(db: sqlite3.Connection, settings: Settings, *, business_id: int, version_id: int, channel: str, now: datetime,
              caller: str | None = None, audience: str = "business", visitor: str | None = None, provider_id: str | None = None) -> sqlite3.Row:
    """Starts a call, or raises NotAnswering or LimitReached. The call keeps this version even if a new one goes live."""
    with transaction(db):  # one at a time, so calls that start together cannot all take the last place, or slip in while the business is suspended
        business = db.execute("SELECT status, is_demo FROM businesses WHERE id = ?", (business_id,)).fetchone()
        if not business or business["status"] == "suspended" or (channel == "phone" and business["status"] != "approved"):
            raise NotAnswering("Sorry, this number isn't taking calls right now. Goodbye.")
        if settings.ai_is_free:  # Google may read what its free AI is sent
            if not business["is_demo"]:
                raise NotAnswering(ONLY_DEMO)
            free.check_ai(db, settings, now)
        if channel == "preview":
            free.check_speech(db, settings, now)
        limits.check_new_call(db, settings, audience, visitor, now)
        return db.execute("INSERT INTO calls (id, business_id, version_id, channel, audience, provider_id, caller, visitor, started_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?) RETURNING *",
                          (secrets.token_urlsafe(9), business_id, version_id, channel, audience, provider_id, caller, visitor, stamp(now))).fetchone()


class CallSession:
    """What a channel holds while a call is going on."""

    def __init__(self, db: sqlite3.Connection, settings: Settings, call: sqlite3.Row, model: Model, clock: Callable[[], datetime], *, can_transfer: bool) -> None:
        self.db, self.settings, self.call, self.model, self.clock = db, settings, call, model, clock
        if getattr(model, "read_by_others", False) and not db.execute("SELECT is_demo FROM businesses WHERE id = ?", (call["business_id"],)).fetchone()["is_demo"]:
            raise NotAnswering(ONLY_DEMO)
        self.ai_micros = self.speech_micros = 0
        self.times: list[tuple[int, int]] = []  # for each reply: milliseconds to the AI's first words, and to the first sound
        self.interruptions, self.trouble = 0, ""  # for admins. The trouble never holds anything a caller said
        self.gate = Gate(Context.for_call(db, call, clock, settings.transfer_regions))
        self.conversation = Conversation(self.gate, model, can_transfer=can_transfer, on_tokens=self._count)

    @property
    def longest(self) -> timedelta:
        return timedelta(minutes=self.settings.demo_call_minutes if self.call["audience"] == "demo" else self.settings.max_call_minutes)

    def _count(self, tokens: Tokens) -> None:
        cost = limits.cost_micros(self.model.name, tokens)
        self.ai_micros += cost
        limits.add(self.db, "ai_micros", cost, self.clock())

    def listened(self, seconds: float) -> None:
        self.speech_micros += free.count_speech(self.db, self.clock(), seconds=seconds)

    def spoke(self, characters: int) -> None:
        self.speech_micros += free.count_speech(self.db, self.clock(), characters=characters)

    def answered(self, words: float, sound: float) -> None:
        """How long this reply took, in seconds from the moment the caller was known to have finished."""
        self.times.append((round(words * 1000), round(sound * 1000)))

    def finish(self, *, transferred: bool = False, error: bool = False) -> None:
        """Safe to call twice. The result comes only from what was really saved."""
        now, talk = self.clock(), self.conversation
        with transaction(self.db):
            ended = self.db.execute("UPDATE calls SET ended_at = ? WHERE id = ? AND ended_at IS NULL RETURNING started_at, forgotten_at", (stamp(now), self.call["id"])).fetchone()
            if not ended:  # finished already, or the account was deleted
                return
            talk.ended = True
            seconds = max(0, round((now - datetime.fromisoformat(ended["started_at"])).total_seconds()))
            self.db.execute("INSERT INTO usage (call_id, business_id, seconds, speech_micros, ai_micros, ai_model, prices_from) VALUES (?, ?, ?, ?, ?, ?, ?)",
                            (self.call["id"], self.call["business_id"], seconds, self.speech_micros, self.ai_micros, self.model.name, limits.PRICES_FROM))
            speed = [f(t[i] for t in self.times) if self.times else None for i in (0, 1) for f in (lambda ms: round(statistics.median(ms)), max)]
            self.db.execute("UPDATE calls SET replies = ?, words_typical_ms = ?, words_slowest_ms = ?, typical_ms = ?, slowest_ms = ?, interruptions = ?, trouble = ? WHERE id = ?",
                            (len(self.times), *speed, self.interruptions, (self.trouble or talk.trouble)[:300], self.call["id"]))
            if self.call["audience"] != "business":
                limits.add(self.db, f"{self.call['audience']}_seconds", seconds, now)
            if ended["forgotten_at"]:  # the owner deleted this caller during the call, so nothing they said is kept
                return
            self.gate.drop("call ended")
            saved = [r["result"] for r in self.db.execute("SELECT result FROM actions WHERE call_id = ? AND decision = 'saved' ORDER BY id", (self.call["id"],))]
            messages = self.db.execute("SELECT count(*) FROM follow_ups WHERE call_id = ?", (self.call["id"],)).fetchone()[0]
            if talk.wanted_person and not transferred and not messages:
                self.db.execute("INSERT INTO follow_ups (business_id, call_id, phone, wants, at) VALUES (?, ?, ?, ?, ?)",
                                (self.call["business_id"], self.call["id"], self.call["caller"], "Wanted to speak to a person, but left before leaving a message", stamp(now)))
                messages = 1
            outcome = "transferred" if transferred else "error" if error else "done" if "book_appointment" in self.gate.saved else "message" if messages else "answered" if talk.transcript else "left"
            result = "; ".join(saved) or {"transferred": "Put through to a person", "message": "Needs a person", "answered": "Asked a question. Nothing was saved", "left": "Hung up straight away", "error": "The call was cut off by a fault"}[outcome]
            self.db.execute("UPDATE calls SET outcome = ?, result = ? WHERE id = ?", (outcome, result, self.call["id"]))
            self.db.execute("INSERT INTO transcripts (call_id, business_id, lines, delete_after) VALUES (?, ?, ?, ?)",
                            (self.call["id"], self.call["business_id"], json.dumps(talk.transcript, ensure_ascii=False), stamp(now + timedelta(days=self.settings.transcript_days))))
