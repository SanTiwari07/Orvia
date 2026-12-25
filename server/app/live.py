"""A live call: sound in, the engine, sound out. The caller can cut in at any moment.

Only words the caller really heard are kept, so the agent never thinks it said more than it did.
Nothing here writes sound anywhere. It passes through memory and is gone.
"""
import asyncio
import logging
import time
from collections.abc import AsyncIterator, Callable
from contextlib import aclosing
from dataclasses import dataclass, replace
from typing import Protocol

from .calls import CallSession
from .engine import HangUp, Output, Say, _words
from .listening import is_nod
from .speech import HEAR_RATE, VOICE_MS, Ears, Finished, Heard, SpeechDown, Voice, words_played
from .spoken import tidy_capitals

log = logging.getLogger(__name__)
USUAL = 2.6  # words a second in an ordinary phone call
SURE = 0.5  # less certain than this is more likely noise than a word


@dataclass(frozen=True)
class Pace:
    """Seconds."""

    quiet: float = 8  # silence before the agent asks if anyone is there
    nod: float = 1.5  # a "yes" this close to the end of a question is its answer
    answer: float = 0.5  # how long the browser gets to say how much it played
    back: float = 15  # how long a lost caller has to come back
    warn: float = 30  # before the longest time
    goodbye: float = 12  # the most the last words may take
    look: float = 1  # how often we check that the call may go on


class Line(Protocol):
    """The caller's side of the call. Neither method raises when the caller is gone."""

    async def send(self, message: dict) -> None: ...
    async def sound(self, sound: bytes) -> None: ...


class Over(Exception):
    def __init__(self, why: str, text: str) -> None:
        super().__init__(text)
        self.why, self.text = why, text


ENDED = {
    "you": "You ended the call.",
    "agent": "The call has ended.",
    "time": "That's the longest a preview call can be.",
    "stopped": "This call was stopped, because the business can't take calls right now or you signed out.",
    "lost": "The connection was lost.",
    "fault": "Something went wrong on our side, so the call ended.",
}


class LiveCall:
    def __init__(self, session: CallSession, ears: Callable[[], Ears], voice: Callable[[], Voice], *, allowed: Callable[[], bool], refused: Callable[[int], str], pace: Pace = Pace()) -> None:
        self.session, self.talk, self.pace = session, session.conversation, pace
        self._make_ears, self._make_voice, self._allowed, self._refused = ears, voice, allowed, refused
        self.line: Line | None = None
        self.events: asyncio.Queue[tuple[str, object]] = asyncio.Queue()
        self.ears: Ears | None = None
        self.voice: Voice | None = None
        self._helpers: list[asyncio.Task] = []
        self.turn = 0
        self.speaking = False  # the agent is working on a reply, or its sound is still playing
        self._work: asyncio.Task | None = None
        self._said: list[str] = []
        self._bytes = self._played = 0  # sound sent for this reply, and milliseconds of it that were played
        self._all_sent = False
        self._finish_by = float("inf")  # in case the browser never says that it finished playing
        self._stopped: asyncio.Future[int] | None = None
        self._held: tuple[float, Callable[[], AsyncIterator[Output]]] | None = None
        self._hang_up = self._warned = self._noticed = self._unclear = self._muted = self._let_go = False
        self._ending = ""
        self._started = self._quiet_since = self._looked = time.monotonic()
        self._heard_seconds = 0.0
        self._first: tuple[float, int] | None = None  # when this turn's first words came, and how many
        self._newest = (0.0, 0)
        self._speed = 1.0  # how fast the caller talks, compared with most people
        self._tuning: asyncio.Task | None = None
        self._asked = self._worded = 0.0  # when the caller finished, and when the AI's first words came. Zero when nobody is waiting

    # What the connection calls ---------------------------------------------------------------------

    def attach(self, line: Line) -> None:
        self.line = line
        self.events.put_nowait(("back", line))

    def detach(self, line: Line) -> None:
        if line is self.line:
            self.line = None
            self.events.put_nowait(("gone", None))

    def receive(self, message: dict) -> None:
        """One checked message from the browser."""
        match message:
            case {"type": "stopped", "turn": turn, "ms": ms}:  # the main loop is waiting for exactly this
                if self._stopped and not self._stopped.done() and turn == self.turn:
                    self._stopped.set_result(ms)
            case {"type": "played", "ms": ms}:
                self._played = min(max(ms, self._played), self._sent)
            case {"type": "finished", "turn": turn}:
                self.events.put_nowait(("finished", turn))
            case {"type": "press", "digit": digit}:
                self.events.put_nowait(("press", digit))
            case {"type": "mute", "on": on}:
                self._muted, self._quiet_since = on, time.monotonic()
            case {"type": "end"}:
                self.events.put_nowait(("end", None))

    async def hear(self, sound: bytes) -> None:
        if self.ears and self._helpers:
            self._heard_seconds += len(sound) / 2 / HEAR_RATE
            await self.ears.hear(sound)

    # The call --------------------------------------------------------------------------------------

    async def run(self) -> None:
        end = Over("fault", ENDED["fault"])
        try:
            await self._loop()
        except Over as e:
            end = e
        except SpeechDown as e:
            end = Over("speech", self._refused(e.status))
            self.session.trouble = f"The speech service stopped ({e.status or 'no answer'})"
        except Exception as e:
            self.session.trouble = f"A fault in our code: {type(e).__name__}"
            log.exception("A live call broke")
        finally:
            await self._cut(last=True)
            self.talk.close()
            await self._close_speech()
            self.session.finish(error=end.why in ("speech", "fault"))
            row = self.session.db.execute("SELECT result FROM calls WHERE id = ?", (self.session.call["id"],)).fetchone()
            await self._send({"type": "ended", "why": end.why, "text": end.text, "result": row["result"] if row else None})

    async def _loop(self) -> None:
        while True:
            self._look()
            await self._on_time()
            try:
                kind, value = await asyncio.wait_for(self.events.get(), self.pace.look)
            except TimeoutError:
                continue
            match kind:
                case "back":
                    await self._lose()  # a caller can be back before we noticed they were gone
                    await self._connect()
                case "heard":
                    await self._heard(value)
                case "press":
                    await self._pressed(value)
                case "finished" if value == self.turn and self.speaking and self._all_sent:
                    await self._finished()
                case "nothing said" if value == self.turn:
                    self.speaking, self._quiet_since = False, time.monotonic()
                case "end":
                    raise Over("you", ENDED["you"])
                case "gone" if not self.line:
                    await self._wait_for_caller()
                case "down":
                    raise value

    def _look(self) -> None:
        now = time.monotonic()
        if now - self._looked >= self.pace.look:
            self._looked = now
            if self.talk.ctx.stopped() or not self._allowed():
                raise Over("stopped", ENDED["stopped"])

    async def _on_time(self) -> None:
        now = time.monotonic()
        if not self.ears:
            return
        left = self._started + self.session.longest.total_seconds() - now
        if left <= -self.pace.goodbye:
            raise Over("time", ENDED["time"])
        if self.speaking and now > self._finish_by:
            await self._finished()
        if left <= 0 and not self._ending:
            await self._cut()
            self._ending = "time"
            await self._start(self.talk.time_up())
        elif not self.speaking and not self._ending:
            quiet = now - self._quiet_since
            if left <= self.pace.warn and not self._warned and quiet > min(1, self.pace.warn / 10):
                self._warned = True
                await self._start(self.talk.time_warning())
            elif quiet > self.pace.quiet and not self._muted:
                await self._start(self.talk.silence())

    # Speech and the connection ---------------------------------------------------------------------

    @property
    def _sent(self) -> int:
        return self._bytes // VOICE_MS

    async def _connect(self) -> None:
        """Rings until both speech services are ready, then the agent speaks first."""
        again = self.turn > 0
        await self._close_speech()
        self.ears, self.voice = self._make_ears(), self._make_voice()
        await asyncio.gather(self.ears.open(), self.voice.open())
        self._helpers = [asyncio.create_task(self._listen()), asyncio.create_task(self._pump())]
        if not again:
            self._started = time.monotonic()
        longest = self.session.longest.total_seconds()
        await self._send({"type": "ready", "call": self.session.call["id"], "agent": self.talk.ctx.content.name, "longest": longest, "used": round(time.monotonic() - self._started)})
        await self._start(self.talk.back() if again else self.talk.greet())

    async def _listen(self) -> None:
        try:
            async for heard in self.ears.words():
                self.events.put_nowait(("heard", heard))
        except SpeechDown as e:
            self.events.put_nowait(("down", e))

    async def _pump(self) -> None:
        try:
            async for sound in self.voice.sounds():
                if not self.speaking:
                    continue
                if isinstance(sound, Finished):
                    self._all_sent = True
                    self._finish_by = time.monotonic() + (self._sent - self._played) / 1000 + 3
                    await self._send({"type": "spoken", "turn": self.turn, "ms": self._sent})
                elif self.line:
                    if self._asked and self._worded:
                        self.session.answered(self._worded - self._asked, time.monotonic() - self._asked)
                        self._asked = 0.0
                    self._bytes += len(sound)
                    await self.line.sound(sound)
        except SpeechDown as e:
            self.events.put_nowait(("down", e))

    async def _close_speech(self) -> None:
        helpers = [*self._helpers, *([self._tuning] if self._tuning else [])]
        for task in helpers:
            task.cancel()
        await asyncio.gather(*helpers, return_exceptions=True)
        self._helpers, self._tuning = [], None
        for end in (self.ears, self.voice):
            if end:
                await end.close()
        self.ears = self.voice = None
        if self._heard_seconds:
            self.session.listened(self._heard_seconds)
            self._heard_seconds = 0.0

    async def _lose(self) -> None:
        """The connection dropped. Speech is closed, so it costs nothing while nobody is there."""
        if self.speaking:
            await self._stop_work()
            self.talk.cut_off(words_played(" ".join(self._said), self._played, self._sent if self._all_sent else 0))
        await self._close_speech()

    def let_go(self) -> None:
        """Do not wait for a lost caller any longer."""
        self._let_go = True

    async def _wait_for_caller(self) -> None:
        await self._lose()
        by = time.monotonic() + self.pace.back
        while not self.line:
            self._look()
            if self._let_go or time.monotonic() > by:
                raise Over("lost", ENDED["lost"])
            await asyncio.sleep(min(0.1, self.pace.look))

    async def _send(self, message: dict) -> None:
        if self.line:
            await self.line.send(message)

    async def _lines(self) -> None:
        """Everything said so far, as it is kept. It replaces what the browser showed, so nothing private stays there."""
        await self._send({"type": "lines", "lines": [{"who": who, "text": text} for who, text in self.talk.transcript if text]})

    # The caller ------------------------------------------------------------------------------------

    def _echo(self, heard: Heard) -> bool:
        """The agent's own words, coming back through the caller's speakers."""
        words, said = _words(heard.text), _words(" ".join(self._said))
        same = any(said[i: i + len(words)] == words for i in range(len(said) - len(words) + 1))
        return same and (len(words) >= 4 or not heard.done)  # a caller may repeat a word or two, so those only wait until they finish

    async def _heard(self, heard: Heard) -> None:
        heard, sure = replace(heard, text=tidy_capitals(heard.text)), heard.sure >= SURE
        self._match(heard)
        if self.speaking:
            nod = is_nod(heard.text)
            if nod and heard.done and sure and not self.talk.is_mumble(heard.text):
                self._hold(lambda: self.talk.hear(heard.text))
            if nod or not sure or self._echo(heard):
                return
            await self._cut()
        self._quiet_since = time.monotonic()
        if not heard.done:
            if sure:
                if heard.likely:
                    self.talk.expect(heard.text)
                await self._send({"type": "hearing", "text": self.talk.preview(heard.text)})
        elif sure:
            self._unclear = False
            await self._start(self.talk.hear(heard.text), asked=time.monotonic())
        elif not self._unclear:  # asked once. After that, a noisy room is not a conversation
            self._unclear = True
            await self._start(self.talk.unclear())

    def _match(self, heard: Heard) -> None:
        """How fast they talk, from when each word arrived. Only a longer sentence says anything, and it is followed gently."""
        now, count = time.monotonic(), len(heard.text.split())
        if self._first is None:
            self._first = self._newest = (now, count)
        elif count > self._newest[1]:
            self._newest = (now, count)
        if not heard.done:
            return
        seconds, words = self._newest[0] - self._first[0], self._newest[1] - self._first[1]
        self._first = None
        if words >= 5 and seconds >= 1.5:
            self._speed = (self._speed + min(max(words / seconds / USUAL, 0.8), 1.25)) / 2

    async def _pressed(self, digit: str) -> None:
        if self.speaking and digit != "0":
            self._hold(lambda: self.talk.press(digit))
            return
        await self._cut()
        await self._start(self.talk.press(digit))

    def _hold(self, answer: Callable[[], AsyncIterator[Output]]) -> None:
        """Counts only if the agent finishes right after it. Otherwise it was about something else."""
        self._held = (time.monotonic(), answer)

    # The agent -------------------------------------------------------------------------------------

    async def _start(self, steps: AsyncIterator[Output], asked: float = 0.0) -> None:
        self.turn += 1
        self._asked, self._worded = asked, 0.0
        self.speaking, self._said, self._held = True, [], None
        self._bytes = self._played = 0
        self._all_sent, self._finish_by = False, float("inf")
        await self._lines()
        self._tuning = asyncio.create_task(self._tune(self._tuning))  # while the AI thinks, so it costs no time
        self._work = asyncio.create_task(self._perform(steps, self.turn))
        await asyncio.sleep(0)  # what the caller just said is dealt with before anything newer

    async def _tune(self, before: asyncio.Task | None) -> None:
        if before:
            await asyncio.wait([before])  # one change at a time. It is never cancelled half way, even when the caller cuts in
        if self.voice:
            await self.voice.tune(self.talk.ctx.lang, 1.0 if 0.92 < self._speed < 1.08 else self._speed)

    async def _perform(self, steps: AsyncIterator[Output], turn: int) -> None:
        try:
            tuning = self._tuning
            async with aclosing(steps):
                async for out in steps:
                    if isinstance(out, HangUp):
                        self._hang_up = True
                    elif isinstance(out, Say):  # nobody can be put through from a preview call
                        if not self._said:
                            self._worded = time.monotonic()
                            await self._send({"type": "speaking", "turn": turn})
                        self._said.append(out.text)
                        self.session.spoke(len(out.text) + 1)
                        await self._send({"type": "say", "turn": turn, "text": out.text})
                        await asyncio.shield(tuning)
                        await self.voice.say(out.text)
            if self._said:
                await self.voice.finish()
            else:
                self.events.put_nowait(("nothing said", turn))
            if self.talk.trouble and not self._noticed:
                self._noticed = True
                await self._send({"type": "notice", "text": self.talk.trouble})
        except SpeechDown as e:
            self.events.put_nowait(("down", e))
        except Exception as e:
            log.exception("A turn broke")
            self.events.put_nowait(("down", e))

    async def _finished(self) -> None:
        """The caller has heard all of it."""
        self.speaking, self._quiet_since = False, time.monotonic()
        await self._lines()
        if self._hang_up:
            why = self._ending or "agent"
            raise Over(why, ENDED[why])
        if self._held and time.monotonic() - self._held[0] <= self.pace.nod:
            await self._start(self._held[1]())

    async def _stop_work(self) -> None:
        self.speaking = False  # no sound goes out after this
        if self._work:
            self._work.cancel()
            await asyncio.gather(self._work, return_exceptions=True)
            self._work = None

    async def _stop_sound(self, ask: bool) -> int:
        """The caller's side goes quiet first. Returns how much of this reply it had played."""
        was_speaking, turn = self.speaking, self.turn
        self.speaking = False
        if not was_speaking or not self._said:
            await self._stop_work()
            return 0
        self._stopped = asyncio.get_running_loop().create_future()
        await self._send({"type": "stop", "turn": turn})
        await self._stop_work()
        try:
            return min(max(0, await asyncio.wait_for(self._stopped, self.pace.answer if ask and self.line else 0)), self._sent)
        except TimeoutError:
            return self._played  # it was surely heard up to here
        finally:
            self._stopped = None

    async def _cut(self, last: bool = False) -> None:
        """Stops the agent now, and keeps only the words the caller really heard. At the very end, nobody is asked or waited for."""
        if not self.speaking:
            return
        if self._said and not last:
            self.session.interruptions += 1
        played, whole = await self._stop_sound(not last), self._sent if self._all_sent else 0
        if self._said:
            exact = None if last else await self.voice.stop(played)
            self.talk.interrupted("" if not played else words_played(" ".join(self._said), played, whole) if exact is None else exact)
        else:
            self.talk.interrupted("")
        self._quiet_since = time.monotonic()
        self._hang_up = False  # they did not hear the goodbye, and they have more to say
        await self._lines()
