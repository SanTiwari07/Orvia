"""Real calls through Twilio: from any phone, or from the browser through Twilio's Voice SDK.

Twilio's Conversation Relay listens and speaks. It sends us the caller's words over one connection, and says
what we send back. The engine, the action gate and the records are the same as in a preview call. Every
request has to carry Twilio's signature, so nobody else can reach these addresses.

Field names come from Twilio's documentation, read on 25 December 2026. No real call has been made yet, so
nothing here is called working until one has.
"""
import asyncio
import base64
import contextlib
import hashlib
import hmac
import json
import logging
import math
import re
import sqlite3
import time
from collections.abc import AsyncIterator, Callable, Iterable
from contextlib import aclosing
from dataclasses import dataclass
from datetime import datetime
from urllib.parse import parse_qsl
from xml.etree import ElementTree as ET

import httpx2
from fastapi import APIRouter, Request, Response, WebSocket
from starlette.websockets import WebSocketDisconnect

from . import accounts, calls, db as database, limits, numbers, voices
from .engine import HangUp, Output, Say, Transfer
from .model import Model
from .settings import Settings
from .web import Problem

log = logging.getLogger(__name__)
router = APIRouter(prefix="/twilio")

# Dollars for each started minute, from Twilio's price pages in December 2026. Used only for the cost shown to admins.
RELAY_MINUTE = 0.07
PHONE_MINUTE, BROWSER_MINUTE = 0.0085, 0.004  # a call to our US number, or one from the browser
IN_MINUTE = PHONE_MINUTE + RELAY_MINUTE
DIAL_MINUTE = {"IN": 0.0496, "US": 0.0140}  # to a mobile. An Indian landline is 0.0699
MOST_AT_ONCE = 5
FIRST_WORD = 10  # seconds for Twilio to say which call a connection is for
LARGEST = 64_000  # bytes in one message
RING_FOR = 25  # seconds a person's phone rings before we take a message

NOBODY = "Sorry, this number isn't taking calls right now. Goodbye."
BUSY = "Sorry, every line is busy right now. Please try again in a few minutes. Goodbye."
BROKE = "Sorry, something went wrong on our side. Please call again. Goodbye."
STOPPED = "I have to end the call here. Goodbye."


@dataclass(frozen=True)
class Pace:
    """Seconds, except `speaks`."""

    quiet: float = 8  # silence before the agent asks if anyone is there
    speaks: float = 15  # characters a voice says in a second. Twilio does not tell us when it has finished speaking
    nod: float = 1.5  # a key pressed this close to the end of a question is its answer
    warn: float = 30  # before the longest time
    goodbye: float = 12  # the most the last words may take
    look: float = 1  # how often we check that the call may go on
    back: float = 20  # how long a lost connection has to come back
    ring: float = 30  # how long Twilio has to connect after we answer


# Is it really Twilio? ------------------------------------------------------------------------------------


def signature(token: str, url: str, params: Iterable[tuple[str, str]] = ()) -> str:
    """The address Twilio called, then every parameter by name, signed with our auth token."""
    text = url + "".join(k + v for k, v in sorted(params))
    return base64.b64encode(hmac.new(token.encode(), text.encode(), hashlib.sha1).digest()).decode()


def is_signed(settings: Settings, urls: list[str], params: list[tuple[str, str]], given: str) -> bool:
    token = settings.twilio_auth_token.get_secret_value()
    if not token or not given:
        return False
    found = [hmac.compare_digest(signature(token, url, params).encode(), given.encode("utf-8", "replace")) for url in urls]
    return any(found)


async def from_twilio(request: Request) -> dict[str, str]:
    """The checked parameters of one request from Twilio, or a refusal."""
    settings: Settings = request.app.state.settings
    if not settings.twilio_ready:
        raise Problem(403, "This address is only for Twilio.")
    given = parse_qsl((await request.body()).decode("utf-8", "replace"), keep_blank_values=True)
    form, query = dict(given), f"?{request.url.query}" if request.url.query else ""
    if not is_signed(settings, [f"{settings.phone_url}{request.url.path}{query}"], given, request.headers.get("x-twilio-signature", "")) or form.get("AccountSid") != settings.twilio_account_sid:
        log.warning("Refused a request to %s that Twilio did not sign", request.url.path)
        raise Problem(403, "This address is only for Twilio.")
    return form


# What we answer ----------------------------------------------------------------------------------------------


def twiml(*parts: ET.Element) -> Response:
    whole = ET.Element("Response")
    whole.extend(parts)
    return Response('<?xml version="1.0" encoding="UTF-8"?>' + ET.tostring(whole, encoding="unicode"), media_type="text/xml")


def say_and_end(text: str) -> Response:
    words = ET.Element("Say")
    words.text = text
    return twiml(words, ET.Element("Hangup"))


def connect(settings: Settings, call: "PhoneCall", greeting: str | None) -> ET.Element:
    """Hands the call to Conversation Relay, in the agent's own voice."""
    voice, words = call.voice, call.words
    others = [] if call.other_voice else [x for x in call.talk.ctx.content.languages if x != "en"]  # after a fault, only what every call can do
    whole = ET.Element("Connect", {"action": f"{settings.phone_url}/twilio/after-relay", "method": "POST"})
    about = {
        "url": f"{settings.phone_url.replace('https://', 'wss://', 1)}/twilio/relay",
        "language": voice.language, "ttsProvider": voice.provider, "voice": voice.voice, "transcriptionProvider": "Deepgram",
        "interruptible": "speech",  # a key pressed during a question is its answer, not an interruption
        "reportInputDuringAgentSpeech": "dtmf", "dtmfDetection": "true", "ignoreBackchannel": "true", "applicationReconnect": "true",
        "hints": ",".join(dict.fromkeys(re.sub(r"[,\s]+", " ", w).strip() for w in words if w.strip()))[:900],
    }
    if greeting:
        about |= {"welcomeGreeting": greeting, "welcomeGreetingInterruptible": "any"}
    if others:  # Deepgram finds out which of these is spoken. What is said is in the language of the caller's last words
        now = voices.speaking(voice, call.talk.ctx.lang)
        about |= {"language": now.language, "ttsLanguage": now.language, "ttsProvider": now.provider, "voice": now.voice, "transcriptionLanguage": "multi", "speechModel": "flux"}
    relay = ET.SubElement(whole, "ConversationRelay", about)
    for x in ["en", *others] if others else []:
        v = voices.speaking(voice, x)
        ET.SubElement(relay, "Language", {"code": v.language, "ttsProvider": v.provider, "voice": v.voice, "transcriptionProvider": "Deepgram", "speechModel": "flux"})
    return whole


# One call ----------------------------------------------------------------------------------------------------


class PhoneCall:
    """One call while it goes on. Twilio does the listening and speaking, and this decides what is said."""

    def __init__(self, session: calls.CallSession, *, ours: str, voice: voices.RelayVoice, pace: Pace) -> None:
        self.session, self.talk, self.ours, self.voice, self.pace = session, session.conversation, ours, voice, pace
        content = session.gate.ctx.content
        self.words = [session.gate.ctx.business, content.name, *(s.name for s in content.services)]
        self.events: asyncio.Queue[tuple[str, str]] = asyncio.Queue()
        self.line: WebSocket | None = None
        self.transfer: Transfer | None = None
        self.next = "greeting"  # what the agent does when Twilio connects: greeting, going on, or nobody picked up
        self.task: asyncio.Task | None = None
        self.finished = self.stopped = self.other_voice = False
        self._speaks = self.talk.ctx.lang
        self.dialled, self.region = 0, "IN"  # seconds that a person was on the line, and where
        self._work: asyncio.Task | None = None
        self._said: list[str] = []
        self._done_at = 0.0  # when the last words have been spoken, as far as we can tell
        self._asked = 0.0  # when the caller finished, while they wait for an answer
        self._key = ""  # pressed at the very end of a question
        self._hang_up = self._warned = self._ending = False
        self.started = self._quiet_since = self._looked = time.monotonic()

    async def greeting(self) -> str:
        """Twilio says this the moment it connects, so the caller never waits for our connection first."""
        async with aclosing(self.talk.greet()) as steps:
            async for out in steps:
                if isinstance(out, Say):
                    self._said.append(out.text)
        return self.said

    @property
    def said(self) -> str:
        return " ".join(self._said)

    @property
    def working(self) -> bool:
        return bool(self._work and not self._work.done())

    @property
    def speaking(self) -> bool:
        return self.working or time.monotonic() < self._done_at

    # The connection --------------------------------------------------------------------------------

    def attach(self, line: WebSocket) -> None:
        self.line = line
        self.events.put_nowait(("connected", ""))

    def detach(self, line: WebSocket) -> None:
        if line is self.line:
            self.line = None
            self.events.put_nowait(("gone", ""))

    async def send(self, message: dict) -> None:
        if self.line:
            with contextlib.suppress(Exception):  # it has just gone, and the loop will hear about it. Each server says so in its own way
                await asyncio.wait_for(self.line.send_text(json.dumps(message, ensure_ascii=False)), 5)

    # The conversation ------------------------------------------------------------------------------

    async def run(self) -> None:
        """Until Conversation Relay is over. What happens after that arrives as an ordinary request."""
        broken = False
        try:
            await self._loop()
        except Exception as e:
            broken = True
            self.session.trouble = f"A fault in our code: {type(e).__name__}"
            log.exception("A phone call broke")
            await self.send({"type": "end"})
        finally:
            await self._stop_work()
            if broken or not self.transfer:
                self.finish(error=broken)

    async def _loop(self) -> None:
        wait_until = time.monotonic() + self.pace.ring
        while not self.finished:
            now = time.monotonic()
            if not self.line and now > wait_until:
                return
            if self.line and self.events.empty() and await self._on_time(now):
                return
            try:
                kind, value = await asyncio.wait_for(self.events.get(), min(self.pace.look, 0.1) if self.speaking or self._hang_up or self.transfer else self.pace.look)
            except TimeoutError:
                continue
            match kind:
                case "connected":
                    await self._connected()
                case "gone" if not self.line:
                    wait_until = time.monotonic() + self.pace.back
                case "interrupt":
                    await self._stop_work()
                    self.session.interruptions += 1
                    self.talk.interrupted(value)
                    self._quiet()
                case "heard":
                    await self._new_turn()
                    self._quiet()
                    await self._start(self.talk.hear(value), asked=time.monotonic())
                case "press":
                    await self._pressed(value)

    def _quiet(self) -> None:
        self._done_at, self._quiet_since, self._hang_up = 0.0, time.monotonic(), self.talk.ended

    async def _new_turn(self) -> None:
        """The caller goes on while the agent is still putting its answer together. They heard what was sent."""
        if self.working:
            await self._stop_work()
            self.talk.interrupted(self.said)

    async def _connected(self) -> None:
        first, self.next = self.next, "going on"
        if first == "greeting":  # Twilio is saying it now
            self._done_at = time.monotonic() + len(self.said) / self.pace.speaks
            return
        await self._stop_work()
        if first == "nobody picked up":
            self.started = max(self.started, time.monotonic() - self.session.longest.total_seconds() + 90)  # enough time to take a message
            await self._start(self.talk.transfer_failed())
        else:
            unsaid = max(0, round((self._done_at - time.monotonic()) * self.pace.speaks))
            self.talk.cut_off(self.said[: len(self.said) - unsaid].rpartition(" ")[0] if unsaid else self.said)
            self._quiet()
            await self._start(self.talk.back())

    async def _on_time(self, now: float) -> bool:
        """Everything that happens because of the clock. True when this part of the call is over."""
        if now - self._looked >= self.pace.look:
            self._looked = now
            if self.talk.ctx.stopped():
                self.stopped = True  # said by after_relay, so nothing else is spoken first
                self.talk.gate.drop("suspended")
                await self.send({"type": "end"})
                return True
        left = self.started + self.session.longest.total_seconds() - now
        if self.speaking and left > -self.pace.goodbye:
            self._quiet_since = now
            return False
        if self._hang_up or self.transfer or left <= -self.pace.goodbye:
            await self.send({"type": "end"} | ({"handoffData": json.dumps({"reasonCode": "live-agent-handoff"})} if self.transfer else {}))
            return True
        if self._key:
            await self._start(self.talk.press(self._key))
        elif left <= 0 and not self._ending:
            self._ending = True
            await self._start(self.talk.time_up())
        elif left <= self.pace.warn and not self._warned and not self._ending:
            self._warned = True
            await self._start(self.talk.time_warning())
        elif now - self._quiet_since > self.pace.quiet and not self._ending:
            await self._start(self.talk.silence())
        return False

    async def _pressed(self, digit: str) -> None:
        """A key does not stop the agent's sentence. One pressed at the end of a question is its answer."""
        if self.speaking and digit != "0":
            self._key = digit if not self.working and self._done_at - time.monotonic() <= self.pace.nod else ""
            return
        await self._new_turn()
        await self._start(self.talk.press(digit))

    async def _start(self, steps: AsyncIterator[Output], asked: float = 0.0) -> None:
        self._said, self._key, self._asked = [], "", asked
        self._work = asyncio.create_task(self._perform(steps))
        await asyncio.sleep(0)

    async def _perform(self, steps: AsyncIterator[Output]) -> None:
        try:
            async with aclosing(steps):
                async for out in steps:
                    if isinstance(out, HangUp):
                        self._hang_up = True
                    elif isinstance(out, Transfer):
                        self.transfer, self.region = out, numbers.region(out.phone)
                    elif isinstance(out, Say):
                        if self._asked:  # Twilio makes the sound, so the time ends when the words go to Twilio
                            self.session.answered(*[time.monotonic() - self._asked] * 2)
                            self._asked = 0.0
                        await self._speak(self.talk.ctx.lang)
                        self._said.append(out.text)
                        self._done_at = max(self._done_at, time.monotonic()) + len(out.text) / self.pace.speaks
                        await self.send({"type": "text", "token": f"{out.text} ", "last": False})
            if self._said:
                await self.send({"type": "text", "token": "", "last": True})
        except Exception as e:
            log.exception("A turn broke")
            self.session.trouble = f"A fault in our code: {type(e).__name__}"
            self._hang_up = True

    async def _stop_work(self) -> None:
        if self.working:
            self._work.cancel()
            await asyncio.gather(self._work, return_exceptions=True)
        self._work = None

    async def _speak(self, lang: str) -> None:
        if lang != self._speaks and not self.other_voice:
            self._speaks, v = lang, voices.speaking(self.voice, lang)
            await self.send({"type": "language", "ttsLanguage": v.language, "ttsProvider": v.provider, "voice": v.voice})

    async def use_backup_voice(self) -> None:
        """Every voice has a second one from another company. Twilio does not say which part failed, so this is tried once."""
        if not self.other_voice:
            self.other_voice = True
            self.voice = voices.backup(self.voice)
            await self.send({"type": "language", "ttsLanguage": self.voice.language, "ttsProvider": self.voice.provider, "voice": self.voice.voice})

    # The end ---------------------------------------------------------------------------------------

    def finish(self, *, transferred: bool = False, error: bool = False) -> None:
        """Kept once, whoever says it first: Twilio, our own clock or a fault."""
        if not self.finished:
            self.finished = True
            self.talk.close()
            self.session.finish(transferred=transferred, error=error)
            self.events.put_nowait(("over", ""))


class PhoneCalls:
    """Every real call on this server, by Twilio's name for it."""

    def __init__(self, settings: Settings, clock: Callable[[], datetime]) -> None:
        self.settings, self.clock, self.pace = settings, clock, Pace()
        self.going: dict[str, PhoneCall] = {}
        self._lines: dict[str, tuple[sqlite3.Connection, httpx2.AsyncClient]] = {}

    def make_model(self, db: sqlite3.Connection, http: httpx2.AsyncClient) -> Model:
        return calls.make_model(self.settings, db, self.clock, http)

    @property
    def busy(self) -> bool:
        return sum(not c.finished for c in self.going.values()) >= MOST_AT_ONCE

    async def begin(self, sid: str, *, business: int, version: int, channel: str, caller: str | None, ours: str) -> PhoneCall:
        await self._sweep()
        db, http = database.connect(self.settings.database_path), httpx2.AsyncClient()
        try:
            row = calls.open_call(db, self.settings, business_id=business, version_id=version, channel=channel, caller=caller, provider_id=sid, now=self.clock())
            contact = db.execute("SELECT contact_phone FROM businesses WHERE id = ?", (business,)).fetchone()["contact_phone"]
            session = calls.CallSession(db, self.settings, row, self.make_model(db, http), self.clock, can_transfer=numbers.can_transfer(db, business, contact, self.settings.transfer_regions))
        except BaseException:
            db.close()
            await http.aclose()
            raise
        call = PhoneCall(session, ours=ours, voice=voices.find(session.gate.ctx.content.voice, session.gate.ctx.currency), pace=self.pace)
        self.going[sid], self._lines[sid] = call, (db, http)
        self.go_on(call)
        return call

    def go_on(self, call: PhoneCall) -> None:
        call.task = asyncio.create_task(call.run())

    async def over(self, sid: str, *, transferred: bool = False, error: bool = False) -> None:
        """This call has ended. Everything it held is let go."""
        if not (call := self.going.pop(sid, None)):
            return
        call.finish(transferred=transferred, error=error)
        await asyncio.wait([call.task], timeout=5)
        db, http = self._lines.pop(sid)
        db.close()
        await http.aclose()

    async def _sweep(self) -> None:
        """Calls that Twilio never told us the end of."""
        longest = 60 * (self.settings.max_call_minutes + self.settings.transfer_minutes + 5)
        for sid in [s for s, c in self.going.items() if time.monotonic() - c.started > longest]:
            await self.over(sid)

    async def close(self) -> None:
        """The server is stopping. Every call is finished and kept."""
        for sid in list(self.going):
            await self.over(sid, error=True)


def count_minutes(db: sqlite3.Connection, sid: str, seconds: int, dialled: int, region: str, now: datetime) -> None:
    """What Twilio measured replaces our own estimate. Safe to do twice."""
    row = db.execute("SELECT c.id, c.channel, u.seconds, u.phone_micros FROM calls c JOIN usage u ON u.call_id = c.id WHERE c.provider_id = ?", (sid,)).fetchone()
    if not row:
        return
    started = lambda s: math.ceil(s / 60)  # noqa: E731
    leg = BROWSER_MINUTE if row["channel"] == "browser" else PHONE_MINUTE
    dollars = started(seconds) * leg + started(max(0, seconds - dialled)) * RELAY_MINUTE + started(dialled) * DIAL_MINUTE.get(region, max(DIAL_MINUTE.values()))
    with database.transaction(db):
        limits.add(db, "phone_seconds", max(0, seconds - (row["seconds"] if row["phone_micros"] else 0)), now)
        db.execute("UPDATE usage SET seconds = ?, phone_micros = ? WHERE call_id = ?", (seconds, round(dollars * 1_000_000), row["id"]))


# Twilio's requests ----------------------------------------------------------------------------------------------


@router.post("/voice", include_in_schema=False)
async def voice(request: Request) -> Response:
    """Someone is calling. We say which agent answers, or say politely that nobody does."""
    asked = await from_twilio(request)
    desk: PhoneCalls = request.app.state.phone
    settings, sid = desk.settings, asked.get("CallSid", "")
    if call := desk.going.get(sid):  # Twilio asks again when an answer was slow
        return twiml(connect(settings, call, call.said or None))
    outgoing = asked.get("Direction", "").startswith("outbound")  # only the test call from the System page
    ours, caller = (asked.get("From", ""), asked.get("To", "")) if outgoing else (asked.get("To", ""), asked.get("From", ""))
    with contextlib.closing(database.connect(settings.database_path)) as db:
        channel = "browser" if caller.startswith("client:") else "phone"
        found = _from_browser(db, asked.get("pass", ""), desk.clock()) if channel == "browser" else db.execute("SELECT business_id, version_id FROM phone_numbers WHERE number = ? AND status = 'live' AND is_demo = 0", (ours,)).fetchone()
        if not found:
            return say_and_end(NOBODY)
        if asked.get("ForwardedFrom"):
            numbers.was_forwarded(db, ours, asked["ForwardedFrom"], desk.clock())
        if desk.busy:
            return say_and_end(BUSY)
        if limits.used(db, "phone_seconds", desk.clock()) >= 60 * settings.daily_phone_minutes:
            log.warning("The daily limit for phone minutes is reached")
            return say_and_end(NOBODY)
    try:
        call = await desk.begin(sid, business=found["business_id"], version=found["version_id"], channel=channel, caller=numbers.or_none(caller), ours=ours if channel == "phone" else settings.twilio_number)
    except (calls.NotAnswering, limits.LimitReached) as e:
        log.info("A call was not answered: %s", e)
        return say_and_end(NOBODY)
    return twiml(connect(settings, call, await call.greeting()))


def _from_browser(db: sqlite3.Connection, token: str, now: datetime) -> dict | None:
    """The pass that a signed-in owner was given a moment ago. It works once."""
    row = db.execute("DELETE FROM call_passes WHERE fingerprint = ? RETURNING version_id, expires_at, purpose", (accounts.fingerprint(token),)).fetchone() if token.isascii() and 0 < len(token) <= 100 else None
    if not row or row["purpose"] != "browser" or row["expires_at"] <= database.stamp(now):
        return None
    return {"version_id": row["version_id"], "business_id": db.execute("SELECT business_id FROM versions WHERE id = ?", (row["version_id"],)).fetchone()["business_id"]}


@router.post("/after-relay", include_in_schema=False)
async def after_relay(request: Request) -> Response:
    """The conversation with the agent is over. The caller may still be on the line."""
    asked = await from_twilio(request)
    desk: PhoneCalls = request.app.state.phone
    sid, here = asked.get("CallSid", ""), asked.get("CallStatus") != "completed"
    call = desk.going.get(sid)
    if call and call.transfer and here:
        dial = ET.Element("Dial", {"callerId": call.ours, "timeLimit": str(60 * desk.settings.transfer_minutes), "timeout": str(RING_FOR), "action": f"{desk.settings.phone_url}/twilio/after-transfer", "method": "POST"})
        ET.SubElement(dial, "Number").text = call.transfer.phone
        return twiml(dial)
    failed = asked.get("SessionStatus") == "failed"
    if call and failed:
        call.session.trouble = f"Twilio {asked.get('ErrorCode', '')}: {asked.get('ErrorMessage', '')}"[:200]
    if call and failed and here and not call.finished and not call.other_voice:
        await call.use_backup_voice()
        return twiml(connect(desk.settings, call, None))
    stopped = bool(call and call.stopped)
    await desk.over(sid, error=failed)
    return say_and_end(STOPPED if stopped else BROKE) if (failed or stopped) and here else twiml(ET.Element("Hangup"))


@router.post("/after-transfer", include_in_schema=False)
async def after_transfer(request: Request) -> Response:
    """The person hung up, or never picked up. Then the same agent takes a message."""
    asked = await from_twilio(request)
    desk: PhoneCalls = request.app.state.phone
    call = desk.going.get(asked.get("CallSid", ""))
    if asked.get("DialCallStatus") in ("completed", "answered") or not call or call.finished:
        if call:
            call.dialled = int(asked["DialCallDuration"]) if asked.get("DialCallDuration", "").isdigit() else 0
            call.finish(transferred=True)
        return twiml(ET.Element("Hangup"))
    await asyncio.wait([call.task], timeout=5)
    call.transfer, call.next = None, "nobody picked up"
    desk.go_on(call)
    return twiml(connect(desk.settings, call, None))


@router.post("/status", include_in_schema=False, status_code=204)
async def status(request: Request) -> None:
    """The last word on every call: Twilio's own count of how long it was."""
    asked = await from_twilio(request)
    if asked.get("CallStatus") not in ("completed", "busy", "failed", "no-answer", "canceled"):
        return
    desk: PhoneCalls = request.app.state.phone
    sid = asked.get("CallSid", "")
    call = desk.going.get(sid)
    await desk.over(sid)
    if asked.get("CallDuration", "").isdigit():
        with contextlib.closing(database.connect(desk.settings.database_path)) as db:
            count_minutes(db, sid, int(asked["CallDuration"]), call.dialled if call else 0, call.region if call else "IN", desk.clock())


# Twilio's connection ----------------------------------------------------------------------------------------------


def _read(data: str | None) -> dict:
    """One message from Twilio, or {} when it is not one."""
    try:
        said = json.loads(data) if data and len(data) <= LARGEST else None
    except ValueError:
        said = None
    return said if isinstance(said, dict) else {}


@router.websocket("/relay")
async def relay(ws: WebSocket) -> None:
    desk: PhoneCalls = ws.app.state.phone
    settings = desk.settings
    address = f"{settings.phone_url.replace('https://', 'wss://', 1)}/twilio/relay"
    if not settings.twilio_ready or not is_signed(settings, [address, f"{address}/"], [], ws.headers.get("x-twilio-signature", "")):
        await ws.close(1008)
        return
    await ws.accept()
    try:
        first = _read(await asyncio.wait_for(ws.receive_text(), FIRST_WORD))
    except (TimeoutError, WebSocketDisconnect, KeyError):
        first = {}
    call = desk.going.get(first.get("callSid")) if first.get("type") == "setup" and first.get("accountSid") == settings.twilio_account_sid else None
    if not call or call.finished:
        await _close(ws, 1008)
        return
    before = call.line
    call.attach(ws)
    if before:  # Twilio is back before we noticed that it was gone
        await _close(before, 1000)
    listening, talking = asyncio.create_task(_listen(ws, call)), call.task
    await asyncio.wait([listening, talking], return_when=asyncio.FIRST_COMPLETED)
    await asyncio.wait([listening], timeout=5 if talking.done() else 0)  # after our "end", Twilio closes the line itself
    listening.cancel()
    await asyncio.gather(listening, return_exceptions=True)
    call.detach(ws)
    await _close(ws, 1000)


async def _listen(ws: WebSocket, call: PhoneCall) -> None:
    with contextlib.suppress(WebSocketDisconnect, KeyError, RuntimeError):
        while True:
            match _read(await ws.receive_text()):
                case {"type": "prompt", "voicePrompt": str(words), "last": True}:
                    call.events.put_nowait(("heard", words))
                case {"type": "interrupt", "utteranceUntilInterrupt": str(heard)}:
                    call.events.put_nowait(("interrupt", heard))
                case {"type": "dtmf", "digit": str(digit)} if digit in tuple("0123456789*#"):
                    call.events.put_nowait(("press", digit))
                case {"type": "error"} as fault:
                    log.warning("Twilio reported a fault during a call: %s", str(fault.get("description", ""))[:200])
                    call.session.trouble = f"Twilio: {str(fault.get('description', ''))[:200]}"
                    await call.use_backup_voice()


async def _close(ws: WebSocket, code: int) -> None:
    with contextlib.suppress(Exception):  # closed already
        await ws.close(code)
