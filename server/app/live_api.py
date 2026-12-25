"""Opening a preview call from the browser, and guarding the connection while it is open.

A signed-in owner of a demo business asks for a pass, then opens the connection with it. The pass works once,
for that person, for 30 seconds. Keys stay on the server, and no message can carry typed words to an agent.
"""
import asyncio
import contextlib
import hmac
import ipaddress
import json
import logging
import secrets
import sqlite3
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from urllib.parse import urlsplit

import httpx2
from fastapi import APIRouter, WebSocket
from pydantic import BaseModel, ConfigDict
from starlette.requests import HTTPConnection
from starlette.websockets import WebSocketDisconnect

from . import accounts, agents, calls, db as database, forget, free, limits, samples, twilio
from .db import stamp
from .hosting import ONLY_THIS_COMPUTER
from .live import LiveCall
from .model import Model
from .settings import Settings
from .speech import HEAR_RATE, PLACES, DeepgramEars, DeepgramVoice, SpeechDown, listener
from .web import COOKIE, PASSED_ON, Config, Db, Now, Owner, Problem

log = logging.getLogger(__name__)
router = APIRouter()

PASS_LASTS = timedelta(seconds=30)
FIRST_WORD = 5  # seconds to show the pass
MOST_AT_ONCE = 3
KEEP_LINE = 120  # seconds the line to the AI stays open between two answers. Opening it again takes about a fifth of a second
LARGEST = 8192  # bytes in one message. A normal one has 2,560 bytes of sound
SERVER = {"ws_max_size": 2 * LARGEST, "ws_max_queue": 64, "ws_ping_interval": 5, "ws_ping_timeout": 10, "ws_per_message_deflate": False}  # for uvicorn

# Everything a browser may say during a call. None of it is text for the agent.
MESSAGES = {"stopped": {"turn": int, "ms": int}, "played": {"ms": int}, "finished": {"turn": int}, "press": {"digit": str}, "mute": {"on": bool}, "end": {}}

NOT_HERE = "Preview calls work only on the computer that runs this program."
NOT_DEMO = "For now, preview calls work only for demo businesses with made-up details. The company behind the free AI we test with may read what is said."
NOT_SET_UP = "Preview calls aren't set up on this computer yet. The System page in admin says what is missing."


# Who may call ------------------------------------------------------------------------------------------


def on_this_computer(connection: HTTPConnection, settings: Settings) -> bool:
    """True only for a browser on this computer. A tunnel, or a website that points its own name here, is refused."""
    try:
        name = urlsplit(f"//{connection.headers.get('host', '')}").hostname
        near = bool(connection.client) and ipaddress.ip_address(connection.client.host).is_loopback
    except ValueError:
        return False
    passed_on = any(h in connection.headers for h in PASSED_ON)
    return settings.is_local and near and name in ONLY_THIS_COMPUTER and not passed_on


def from_our_page(ws: WebSocket) -> bool:
    """A browser always says which website opens a connection. The usual cookie rules do not cover this."""
    origin = urlsplit(ws.headers.get("origin", ""))
    return origin.scheme == "http" and bool(origin.netloc) and origin.netloc == ws.headers.get("host")


@dataclass(frozen=True)
class Person:
    """Who is calling: a signed-in owner, or a visitor to the demo."""
    business_id: int
    user_id: int | None = None
    visitor: str | None = None

    @property
    def audience(self) -> str:
        return "business" if self.user_id else "demo"

    @property
    def key(self) -> int | str:
        return self.user_id or self.visitor


def why_not(connection: HTTPConnection, settings: Settings, db: sqlite3.Connection, business_id: int, practice: bool) -> tuple[int, str] | None:
    if not on_this_computer(connection, settings):
        return 403, NOT_HERE
    if not db.execute("SELECT is_demo FROM businesses WHERE id = ?", (business_id,)).fetchone()["is_demo"]:
        return 403, NOT_DEMO
    ai = settings.gemini_api_key if settings.ai_is_free else settings.anthropic_api_key
    if not practice and not (ai.get_secret_value() and settings.deepgram_api_key.get_secret_value()):
        return 409, NOT_SET_UP
    return None


# The pass ----------------------------------------------------------------------------------------------


def give_pass(db: sqlite3.Connection, person: Person, version_id: int, call_id: str | None, now: datetime, purpose: str = "call") -> str:
    """Only its fingerprint is kept. Asking again makes the last one useless."""
    token = secrets.token_urlsafe(32)
    with database.transaction(db):
        db.execute("DELETE FROM call_passes WHERE user_id = ? OR visitor = ? OR expires_at <= ?", (person.user_id, person.visitor, stamp(now)))
        db.execute("INSERT INTO call_passes (fingerprint, user_id, visitor, version_id, call_id, expires_at, purpose) VALUES (?, ?, ?, ?, ?, ?, ?)", (accounts.fingerprint(token), person.user_id, person.visitor, version_id, call_id, stamp(now + PASS_LASTS), purpose))
    return token


def use_pass(db: sqlite3.Connection, people: list[Person], token: object, now: datetime, purpose: str = "call") -> tuple[Person, sqlite3.Row] | None:
    """Looking and removing are one step, so two connections can never use the same pass."""
    if not isinstance(token, str) or len(token) > 100 or not token.isascii():
        return None
    for person in people:
        row = db.execute("DELETE FROM call_passes WHERE fingerprint = ? AND (user_id = ? OR visitor = ?) RETURNING *", (accounts.fingerprint(token), person.user_id, person.visitor)).fetchone()
        if row:
            return (person, row) if row["expires_at"] > stamp(now) and row["purpose"] == purpose else None
    return None


# Calls going on ----------------------------------------------------------------------------------------


@dataclass
class Going:
    call_id: str
    live: LiveCall
    task: asyncio.Task


class LiveCalls:
    """Every preview call on this server. Practice mode and tests give it other ears, voices and AIs."""

    def __init__(self, settings: Settings, clock: Callable[[], datetime]) -> None:
        self.settings, self.clock, self.practice = settings, clock, False
        self.going: dict[int | str, Going] = {}  # by person
        self._secret = secrets.token_bytes(32)  # new each time the program starts, so a kept visitor can never be turned back into an address

    def make_model(self, db: sqlite3.Connection, http: httpx2.AsyncClient) -> Model:
        return calls.make_model(self.settings, db, self.clock, http)

    def make_ears(self, words: list[str], languages: list[str]):
        return DeepgramEars(self.settings.deepgram_api_key.get_secret_value(), f"{listener(languages, self.settings.deepgram_place)[1]}/v2/listen", words, languages)

    def make_writer(self, words: list[str]):
        """Ears for an owner who speaks the job description."""
        return self.make_ears(words, ["en"])

    def make_voice(self, language: str = "en"):
        return DeepgramVoice(self.settings.deepgram_api_key.get_secret_value(), f"{PLACES[self.settings.deepgram_place]}/v2/speak", language)

    def visitor(self, connection: HTTPConnection) -> str:
        """The same address gives the same mark, which is how one visitor's calls are counted."""
        return hmac.new(self._secret, connection.client.host.encode(), "sha256").hexdigest()

    def demo_for(self, connection: HTTPConnection, db: sqlite3.Connection) -> tuple[Person, int] | None:
        """The visitor and Maya's version, or None while the demo is switched off or cannot work here."""
        if not self.settings.public_demo or not on_this_computer(connection, self.settings):
            return None
        business, version = samples.public_salon(db, self.clock())
        if why_not(connection, self.settings, db, business, self.practice) or db.execute("SELECT status FROM businesses WHERE id = ?", (business,)).fetchone()["status"] == "suspended":
            return None
        return Person(business, visitor=self.visitor(connection)), version

    def refuse_new(self, person: Person) -> None:
        mine = self.going.get(person.key)
        if mine and mine.live.line:
            raise calls.NotAnswering("You already have a call open, perhaps in another tab. End that one first.")
        if len(self.going) - bool(mine) >= MOST_AT_ONCE:
            raise limits.LimitReached("Other preview calls are going on right now. Try again in a few minutes.")

    async def begin(self, person: Person, version_id: int, cookie: str) -> Going:
        self.refuse_new(person)
        if old := self.going.get(person.key):  # lost, and now replaced
            old.live.let_go()
            await asyncio.wait([old.task])
        db, http = database.connect(self.settings.database_path), httpx2.AsyncClient(limits=httpx2.Limits(keepalive_expiry=KEEP_LINE))
        try:
            call = calls.open_call(db, self.settings, business_id=person.business_id, version_id=version_id, channel="preview", audience=person.audience, visitor=person.visitor, now=self.clock())
            session = calls.CallSession(db, self.settings, call, self.make_model(db, http), self.clock, can_transfer=False)
        except BaseException:
            db.close()
            await http.aclose()
            raise

        def refused(status: int) -> str:
            return free.speech_refused(db, status, self.clock()) if status in (402, 429) else str(SpeechDown())

        content = session.gate.ctx.content
        words = [session.gate.ctx.business, content.name, *(s.name for s in content.services)]
        live = LiveCall(session, lambda: self.make_ears(words, content.languages), lambda: self.make_voice(session.gate.ctx.lang), allowed=lambda: person.visitor or accounts.who(db, "owner", cookie, self.clock()), refused=refused)

        async def warm() -> None:
            with contextlib.suppress(Exception):  # only a head start
                await session.model.warm()

        async def run() -> None:
            warming = asyncio.create_task(warm()) if hasattr(session.model, "warm") else None
            try:
                await live.run()
            finally:
                if warming:
                    warming.cancel()
                    await asyncio.gather(warming, return_exceptions=True)
                self.going.pop(person.key, None)
                try:
                    if person.visitor:
                        forget.demo_call(db, call["id"], self.clock())  # if this ever fails, the hourly cleaning does it
                finally:
                    db.close()
                    await http.aclose()

        self.going[person.key] = Going(call["id"], live, asyncio.create_task(run()))
        return self.going[person.key]

    async def close(self) -> None:
        """The server is stopping. Every call is finished and kept."""
        tasks = [g.task for g in self.going.values()]
        for task in tasks:
            task.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)


# The connection ----------------------------------------------------------------------------------------


class Rude(Exception):
    """The browser sent something our page never sends."""


class Hung(Exception):
    """The browser closed the page or the call."""


class Browser:
    """One connection. It checks and measures everything that comes in."""

    def __init__(self, ws: WebSocket) -> None:
        self.ws, self.dead = ws, False
        self._sound, self._words = 3.0, 60.0  # seconds of sound and messages it may send right now
        self._dropped, self._at = 0.0, time.monotonic()

    async def _out(self, sending) -> None:
        if self.dead:
            sending.close()
            return
        try:
            async with asyncio.timeout(5):
                await sending
        except (WebSocketDisconnect, RuntimeError, TimeoutError):  # gone, or not reading any more
            self.dead = True

    async def send(self, message: dict) -> None:
        await self._out(self.ws.send_text(json.dumps(message, ensure_ascii=False)))

    async def sound(self, sound: bytes) -> None:
        await self._out(self.ws.send_bytes(sound))

    async def _next(self) -> str | bytes:
        message = await self.ws.receive()
        if message["type"] == "websocket.disconnect":
            raise Hung if message.get("code") in (1000, 1001) else WebSocketDisconnect(message.get("code") or 1006)
        data = message.get("bytes") or message.get("text") or ""
        if not data or len(data) > LARGEST:
            raise Rude
        now = time.monotonic()
        self._sound, self._words = min(3.0, self._sound + (now - self._at) * 1.25), min(60.0, self._words + (now - self._at) * 20)
        self._at = now
        return data

    async def first(self) -> object:
        """The pass has to be the first thing said."""
        data = await self._next()
        try:
            said = json.loads(data) if isinstance(data, str) else None
        except ValueError:
            said = None
        if not isinstance(said, dict) or set(said) != {"type", "pass"} or said["type"] != "start":
            raise Rude
        return said["pass"]

    async def read(self) -> dict | bytes | None:
        """The next message, checked. None means it was sound beyond what a person can make, so it was dropped."""
        data = await self._next()
        if isinstance(data, bytes):
            seconds = len(data) / 2 / HEAR_RATE
            if len(data) % 2:
                raise Rude
            if seconds > self._sound:
                self._dropped += seconds
                if self._dropped > 10:
                    raise Rude
                return None
            self._sound -= seconds
            return data
        self._words -= 1
        try:
            said = json.loads(data)
            kinds = MESSAGES[said["type"]]
        except (ValueError, KeyError, TypeError):
            raise Rude from None
        given = {k: v for k, v in said.items() if k != "type"}
        good = set(given) == set(kinds) and all(type(v) is kinds[k] for k, v in given.items()) and all(0 <= v < 10_000_000 for v in given.values() if type(v) is int)
        if self._words < 0 or not good or given.get("digit", "0") not in tuple("0123456789*#"):
            raise Rude
        return said


async def _listen(browser: Browser, live: LiveCall) -> None:
    """Passes on what the browser sends until it goes away."""
    try:
        while True:
            said = await browser.read()
            if isinstance(said, bytes):
                await live.hear(said)
            elif said:
                live.receive(said)
    except WebSocketDisconnect:
        live.detach(browser)  # it may come back
    except (Hung, Rude):
        live.receive({"type": "end"})
        raise


@router.websocket("/api/live")
async def connect(ws: WebSocket) -> None:
    desk: LiveCalls = ws.app.state.live
    cookie = ws.cookies.get(COOKIE["owner"], "")
    with contextlib.closing(database.connect(desk.settings.database_path)) as db:
        people = []
        if from_our_page(ws):
            user = accounts.who(db, "owner", cookie, desk.clock())
            if user and not why_not(ws, desk.settings, db, user["business_id"], desk.practice):
                people.append(Person(user["business_id"], user["id"]))
            if demo := desk.demo_for(ws, db):
                people.append(demo[0])
        if not people:
            await ws.close(1008)
            return
        await ws.accept()
        browser = Browser(ws)
        try:
            used = use_pass(db, people, await asyncio.wait_for(browser.first(), FIRST_WORD), desk.clock())
        except (Rude, Hung, TimeoutError, WebSocketDisconnect):
            used = None
    going = None
    if used and used[1]["call_id"]:
        mine = desk.going.get(used[0].key)
        going = mine if mine and mine.call_id == used[1]["call_id"] else None
    elif used:
        try:
            going = await desk.begin(used[0], used[1]["version_id"], cookie)
        except (calls.NotAnswering, limits.LimitReached) as e:
            await browser.send({"type": "ended", "why": "closed", "text": str(e), "result": None})
    if not going:
        await _close(ws, 1008)
        return
    going.live.attach(browser)
    listening = asyncio.create_task(_listen(browser, going.live))
    await asyncio.wait([listening, going.task], return_when=asyncio.FIRST_COMPLETED)
    rude = listening.done() and isinstance(listening.exception(), Rude)
    if rude:
        await asyncio.wait([going.task], timeout=5)
    listening.cancel()
    await asyncio.gather(listening, return_exceptions=True)
    await _close(ws, 1008 if rude else 1000)


async def _close(ws: WebSocket, code: int) -> None:
    with contextlib.suppress(RuntimeError, WebSocketDisconnect):  # closed already
        await ws.close(code)


def _pass(desk: LiveCalls, db: sqlite3.Connection, person: Person, version_id: int, call: str | None, now: datetime) -> dict:
    """A pass for a new call, or for coming back to one that lost its connection."""
    if call is not None:
        mine = desk.going.get(person.key)
        if not mine or mine.call_id != call:
            raise Problem(409, "That call is over.")
    else:
        try:
            desk.refuse_new(person)
            if desk.settings.ai_is_free:
                free.check_ai(db, desk.settings, now)
            free.check_speech(db, desk.settings, now)
            limits.check_new_call(db, desk.settings, person.audience, person.visitor, now)
        except calls.NotAnswering as e:
            raise Problem(409, str(e)) from None
        except limits.LimitReached as e:
            raise Problem(429, str(e)) from None
    return {"pass": give_pass(db, person, version_id, call, now), "seconds": int(PASS_LASTS.total_seconds())}


VOICE = "Temporary voice"


class Ask(BaseModel):
    agent: int
    call: str | None = None  # to come back to a call that lost its connection


@router.get("/api/preview")
def preview(owner: Owner, db: Db, config: Config, connection: HTTPConnection) -> dict:
    """Whether "Talk to" can be used here, and why not."""
    desk: LiveCalls = connection.app.state.live
    no = why_not(connection, config, db, owner["business_id"], desk.practice)
    dictation = not no
    if config.twilio_browser_ready and not desk.practice:
        demo = db.execute("SELECT is_demo FROM businesses WHERE id = ?", (owner["business_id"],)).fetchone()["is_demo"]
        why = NOT_DEMO if config.ai_is_free and not demo else ""
        return {"open": not why, "why": why, "practice": False, "voice": "Through Twilio", "twilio": True, "dictation": dictation}
    return {"open": not no, "why": no[1] if no else "", "practice": desk.practice, "voice": VOICE, "twilio": False, "dictation": dictation}


@router.post("/api/preview")
def ask(form: Ask, owner: Owner, db: Db, config: Config, now: Now, connection: HTTPConnection) -> dict:
    desk: LiveCalls = connection.app.state.live
    if no := why_not(connection, config, db, owner["business_id"], desk.practice):
        raise Problem(*no)
    version = db.execute("SELECT id FROM versions WHERE agent_id = ? AND business_id = ? ORDER BY number DESC LIMIT 1", (form.agent, owner["business_id"])).fetchone()
    if not version:
        raise Problem(404, "There is no such agent.")
    return _pass(desk, db, Person(owner["business_id"], owner["id"]), version["id"], form.call, now)


@router.post("/api/calls/token")
def browser_call(form: Ask, owner: Owner, db: Db, config: Config, now: Now) -> dict:
    """For a call from the browser through Twilio: a short token for Twilio, and a pass that says which agent. The pass works once."""
    if not config.twilio_browser_ready:
        raise Problem(409, "Calls through Twilio aren't set up yet. The System page in admin says what is missing.")
    version = db.execute("SELECT id FROM versions WHERE agent_id = ? AND business_id = ? ORDER BY number DESC LIMIT 1", (form.agent, owner["business_id"])).fetchone()
    if not version:
        raise Problem(404, "There is no such agent.")
    return {"token": twilio.browser_token(config, f"owner_{owner['id']}", now), "pass": give_pass(db, Person(owner["business_id"], owner["id"]), version["id"], None, now, "browser")}


@router.get("/api/calls/live/{sid}")
def follow(sid: str, owner: Owner, db: Db, connection: HTTPConnection) -> dict:
    """Captions for a browser call through Twilio, whose sound never passes through here. The call screen asks again and again."""
    row = db.execute("SELECT id, ended_at, result FROM calls WHERE provider_id = ? AND business_id = ? AND channel = 'browser'", (sid, owner["business_id"])).fetchone()
    if not row:
        raise Problem(404, "There is no such call.")
    call = connection.app.state.phone.going.get(sid)
    if row["ended_at"] or not call:
        return {"over": True, "result": row["result"], "lines": [], "reply": "", "notice": ""}
    return {"over": False, "result": None, "lines": [{"who": who, "text": text} for who, text in call.talk.transcript if text], "reply": call.said if call.working else "", "notice": call.talk.trouble}


class AskDemo(BaseModel):
    model_config = ConfigDict(extra="forbid")  # a visitor cannot name an agent
    call: str | None = None


@router.get("/api/demo")
def demo(db: Db, connection: HTTPConnection) -> dict:
    """"Talk to it yourself". While it is switched off, this says nothing more."""
    desk: LiveCalls = connection.app.state.live
    if not (found := desk.demo_for(connection, db)):
        return {"open": False}
    content = agents.read(db, found[0].business_id, found[1])
    return {"open": True, "agent": content.name, "role": content.role, "business": db.execute("SELECT name FROM businesses WHERE id = ?", (found[0].business_id,)).fetchone()["name"], "practice": desk.practice, "voice": VOICE}


@router.post("/api/demo")
def ask_demo(form: AskDemo, db: Db, now: Now, connection: HTTPConnection) -> dict:
    desk: LiveCalls = connection.app.state.live
    if not (found := desk.demo_for(connection, db)):
        raise Problem(404, "There is nothing at this address.")
    return _pass(desk, db, *found, form.call, now)
