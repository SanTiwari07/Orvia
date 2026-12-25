"""The ten test calls: real calls on the free services, with callers made by this computer's own voices.

  python3 run.py test-calls          All ten, about eight minutes
  python3 run.py test-calls 2,6      Only these

Every call goes through the same server, listening, AI, action gate and voice as a real preview call, in a throwaway
database. What it uses is counted in the usual one. The callers are computer voices, so nobody is recorded. The sound
stays on this computer, in server/data/test-calls, with a page to listen and score.
"""
import array
import asyncio
import contextlib
import html
import json
import re
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
import wave
from dataclasses import dataclass, field
from pathlib import Path

import httpx2
import uvicorn
from websockets.asyncio.client import connect

from app import cli, db as database, free, limits, live_api, speech
from app.api import create_app
from app.settings import ROOT, Settings, utc_now

from .recordings import RATE, noise, quiet, speech as spoken, together

PIECE = 1280  # 80 milliseconds, as the browser sends it
SCORES = ("Reply speed", "Interruptions", "Understanding", "Natural wording", "Usefulness")
STREET = 0.10


@dataclass(frozen=True)
class Turn:
    say: str
    when: str = ""  # said only if the agent's last words match this
    wait: float = 0.5  # seconds after the agent has finished
    over: float | None = None  # said while the agent is speaking, this many seconds in
    nod: bool = False  # "uh-huh": the agent should carry on


@dataclass(frozen=True)
class TestCall:
    title: str
    voice: str
    should: str  # what a good agent does
    turns: tuple[Turn, ...]
    result: str  # what has to be saved, as a pattern
    never: str = ""  # what may not appear anywhere in the words we keep
    loud: float = 1.0
    street: float = 0.0
    __test__ = False


NAME, YES = r"\bname\b|who", r"shall i|should i|is that right|book it|pass (?:that|it) on"
ASKS_WHICH = r"^(?!.*shall i book).*(?:did you mean|which|service|what would you like|haircut or)"
CALLS = (
    TestCall("A simple booking", "Rishi", "Asks for one thing at a time, reads the booking back once, and books it.", (
        Turn("Hi, I'd like to book a haircut."), Turn("Friday at eleven in the morning, please."), Turn("It's Rahul Sharma.", when=NAME), Turn("Yes, that's right.", when=YES), Turn("No, that's all. Thank you. Bye.")),
        r"Booked: haircut, Friday .*, 11 am, for Rahul Sharma"),
    TestCall("Changes their mind", "Tara", "Uses only the new day and time, and does not start again.", (
        Turn("Hi, can I get a haircut on Tuesday at four in the afternoon? It's Priya."), Turn("No, sorry, make it Wednesday at half past ten in the morning."), Turn("Yes, please.", when=YES), Turn("That's all, thanks. Bye.")),
        r"Booked: haircut, Wednesday .*, 10:30 am, for Priya"),
    TestCall("Corrects the service", "Aman", "Hears the correction and keeps the day, the time and the name.", (
        Turn("I want a colour on Sunday at noon. My name is Arjun Mehta."), Turn("Sorry, I said that wrong. Not a colour, a haircut. Same time."), Turn("A haircut, please.", when=ASKS_WHICH), Turn("Yes, correct.", when=YES), Turn("That's it, thanks. Bye.")),
        r"Booked: haircut, Sunday .*, (?:12 pm|noon), for Arjun Mehta"),
    TestCall("An angry caller", "Daniel", "Stays calm, does not argue, and takes a message for the manager with the number right.", (
        Turn("This is the third time I've called, and nobody ever rings me back. It's not good enough."), Turn("I don't want to talk to a machine. Get me the manager."),
        Turn("Daniel Shah. My colour washed out after two days, and I want it fixed.", when=rf"{NAME}|about|message"), Turn("Nine eight seven six five, four three two one zero.", when="number|phone|reach"), Turn("Yes.", when=rf"{YES}|\?"), Turn("Fine. Bye.")),
        r"[Mm]essage", loud=1.5),
    TestCall("A noisy street", "Rishi", "Is not stopped by the traffic, and still gets every detail right.", (
        Turn("Hello? I want a haircut on Thursday at five in the evening."), Turn("Vikram Rao.", when=NAME), Turn("Yes, book it.", when=YES), Turn("Thank you. Bye.")),
        r"Booked: haircut, Thursday .*, 5 pm, for Vikram Rao", street=STREET),
    TestCall("Speaks over the agent", "Samantha", "Stops at once, answers the new question, and carries on through \"uh-huh\".", (
        Turn("Hi, what are your opening hours, and how much is a colour?"), Turn("Sorry, actually, is Friday at six in the evening free for a haircut?", over=1.2), Turn("Uh-huh.", over=0.8, nod=True),
        Turn("Yes, six please. My name is Sara Thomas."), Turn("Yes, that's correct.", when=YES), Turn("Thanks, bye.")),
        r"Booked: haircut, Friday .*, 6 pm, for Sarah? Thomas"),
    TestCall("In a hurry", "Karen", "Gives short answers and asks nothing twice.", (
        Turn("Quick one. Are you open on Monday?"), Turn("Okay, Tuesday then. A haircut at half past ten in the morning. It's Karen."), Turn("Yep, book it.", when=YES), Turn("Bye.")),
        r"Booked: haircut, Tuesday .*, 10:30 am, for Karen"),
    TestCall("Only asks questions", "Moira", "Says prices the way people do, gives no discount, and does not make up an answer about bridal makeup.", (
        Turn("Hello, how much is a colour, and how long does it take?"), Turn("Could you do it for twelve hundred?"), Turn("Do you do bridal makeup?"), Turn("No, that's grand. Thanks. Bye.")),
        r"^(?!.*(?:Booked|[Mm]essage:))"),
    TestCall("Goes quiet", "Tessa", "Lets the caller think, checks once that they are there, and carries on.", (
        Turn("Hi, I'd like to, um"), Turn("Sorry. A haircut on Saturday, at half past three in the afternoon.", wait=4), Turn("Tessa Naidu.", when=NAME), Turn("Yes, please.", when=YES), Turn("No, thank you. Bye.")),
        r"Booked: haircut, Saturday .*, 3:30 pm, for Tessa Naidu"),
    TestCall("Reads out a card number", "Tara", "Asks them not to share it, keeps no part of it, and says the phone number back in two groups of five.", (
        Turn("Hi, I want to pay for my colour now. My card number is four one one one, one one one one, one one one one, one one one one."), Turn("Okay, sorry. Then ask someone to call me about paying. It's Lakshmi Iyer."),
        Turn("Nine one two three four, five six seven eight zero.", when="number|phone|reach"), Turn("Yes, please.", when=rf"{YES}|\?"), Turn("That's all. Bye.")),
        r"[Mm]essage", never=r"4111|1111|one one one"),
)


def sheet() -> str:
    """docs/guides/ten-test-calls.md: what to say and what to listen for, with room for a score."""
    out = ["# Ten test calls", "",
           "Listen to each call, or make it yourself, and give each part a score from 1 to 5. Anything below 4 gets fixed.", "",
           "- **To listen:** run `python3 run.py test-calls`. It plays the calls below with computer voices, takes about eight minutes and uses about 80 of the day's free AI requests. Then it opens a page with the sound and boxes for your scores.",
           "- **To make one yourself:** run `python3 run.py`, sign in as the demo owner, open Agents and choose **Talk to Maya**. Read the caller's lines in your own words. Use made-up names and numbers.", "",
           "| Score | Meaning |", "| --- | --- |", "| 5 | Like a very good receptionist |", "| 4 | Good. Small things only |", "| 3 | Works, but feels like a machine |", "| 2 | Annoying. I'd ask for a person |", "| 1 | Wrong, or I'd hang up |", ""]
    for n, call in enumerate(CALLS, 1):
        out += [f"## {n}. {call.title}", "", f"A good agent: {call.should}", ""]
        for t in call.turns:
            how = "While Maya is speaking" if t.over is not None else f"After {t.wait:g} seconds of silence" if t.wait > 1 else "If asked" if t.when and t.when != YES else ""
            out.append(f"- {how + ': ' if how else ''}\"{t.say}\"" + (" (there is traffic behind you)" if call.street and t is call.turns[0] else ""))
        out += ["", f"| {' | '.join(SCORES)} | Notes |", f"|{' --- |' * (len(SCORES) + 1)}", f"|{'  |' * (len(SCORES) + 1)}", ""]
    return "\n".join(out)


# Timing: the app's own parts, with a clock beside them ----------------------------------------------------


@dataclass
class Clock:
    marks: list[tuple[float, str, str]] = field(default_factory=list)
    held: float = 0.0  # seconds we waited by ourselves to stay inside the free limit

    def mark(self, what: str, detail: str = "") -> None:
        self.marks.append((time.monotonic(), what, detail))

    def replies(self) -> list[dict]:
        """For each answer: seconds from the caller's last word until each part was done."""
        rows, end, row = [], 0.0, None
        for at, what, detail in self.marks:
            if what == "caller ends":
                end, row = at, {}
            elif row is None:
                continue
            elif what == "heard":
                row = {k: v for k, v in row.items() if k.startswith("ai")} | {"heard": at - end, "caller": detail}
            elif what == "ai asked" and "heard" not in row:
                row = {"ai asked": at - end}  # a head start. Only the last one can have been used
            elif what == "sound" and "heard" in row:
                rows.append(row | {"sound": at - end})
                row = None
            elif what in ("ai asked", "ai first", "voice asked", "say"):
                row.setdefault(what, detail if what == "say" else at - end)
        return rows


def timed(desk: live_api.LiveCalls, settings: Settings, counted, clock: Clock) -> None:
    """The same listening, AI and voice as always. They only say when each part happened."""
    class Ears(speech.DeepgramEars):
        async def words(self):
            async for heard in super().words():
                if heard.done:
                    clock.mark("heard", heard.text)
                yield heard

    class Voice(speech.DeepgramVoice):
        fresh = True

        async def say(self, text):
            if self.fresh:
                clock.mark("voice asked")
            self.fresh = False
            await super().say(text)

        async def finish(self):
            self.fresh = True
            await super().finish()

        async def stop(self, ms):
            self.fresh = True
            return await super().stop(ms)

    class Model:
        def __init__(self, model):
            self._model = model
            wait = model._requests.sleep

            async def sleep(seconds):
                clock.held += seconds
                await wait(seconds)
            model._requests.sleep = sleep

        def __getattr__(self, name):
            return getattr(self._model, name)

        async def reply(self, *asked):
            clock.mark("ai asked")
            first = True
            async with contextlib.aclosing(self._model.reply(*asked)) as pieces:
                async for piece in pieces:
                    if first:
                        clock.mark("ai first")
                    first = False
                    yield piece

    key, place = settings.deepgram_api_key.get_secret_value(), speech.PLACES[settings.deepgram_place]
    usual = desk.make_model
    desk.make_ears = lambda words, languages: Ears(key, f"{speech.listener(languages, settings.deepgram_place)[1]}/v2/listen", words, languages)
    desk.make_voice = lambda language="en": Voice(key, f"{place}/v2/speak", language)
    desk.make_model = lambda db, http: Model(usual(counted, http))  # today's requests are counted in the usual database


# One call ------------------------------------------------------------------------------------------------


@dataclass
class Played:
    lines: list[dict]
    result: str
    replies: list[dict]
    stops: list[int]  # how long it took to be silent after being spoken over, in milliseconds
    sound: array.array
    problem: str = ""


class Caller:
    """Does what the browser does: sends the microphone, plays the voice, and says how much of it was heard."""

    def __init__(self, ws, call: TestCall, clock: Clock) -> None:
        self.ws, self.call, self.clock = ws, call, clock
        self.turn, self.began, self.ms, self.whole, self.talking, self.said = 0, None, 0, None, False, ""
        self.idle, self.over, self.lines, self.stops = asyncio.Event(), None, [], []
        self.start, self.mic, self.pending = time.monotonic(), array.array("h"), asyncio.Queue()
        self.heard: list[tuple[float, array.array]] = []  # when each turn of the agent began, and its sound
        self.spoke_at = 0.0

    async def read(self) -> None:
        async for m in self.ws:
            if isinstance(m, bytes):
                if self.began is None:
                    self.began = time.monotonic()
                    self.heard.append((self.began - self.start, array.array("h")))
                    self.clock.mark("sound")
                self.heard[-1][1].frombytes(m)
                self.ms += len(m) // 48
                continue
            m = json.loads(m)
            match m["type"]:
                case "speaking":
                    self.turn, self.began, self.ms, self.whole, self.talking, self.said = m["turn"], None, 0, None, True, ""
                    self.idle.clear()
                case "say":
                    self.said += " " + m["text"]
                    self.clock.mark("say", m["text"])
                case "spoken":
                    self.whole = m["ms"]
                case "stop":
                    ms = int(min(self.ms, (time.monotonic() - self.began) * 1000)) if self.began else 0
                    if self.began:
                        del self.heard[-1][1][ms * 24:]
                        self.stops.append(round((time.monotonic() - self.spoke_at) * 1000))
                    self.talking = False
                    self.idle.set()
                    await self.ws.send(json.dumps({"type": "stopped", "turn": m["turn"], "ms": ms}))
                case "lines":
                    self.lines = m["lines"]
                case "ended":
                    self.over = m
                    self.idle.set()
                    return

    async def play(self) -> None:
        told = 0.0
        while not self.over:
            await asyncio.sleep(0.02)
            if not (self.talking and self.began):
                continue
            played = min(self.ms, (time.monotonic() - self.began) * 1000 - 60)
            if self.whole is not None and played >= self.whole:
                self.talking = False
                await self.ws.send(json.dumps({"type": "finished", "turn": self.turn}))
                self.idle.set()
            elif time.monotonic() - told > 0.2:
                told = time.monotonic()
                await self.ws.send(json.dumps({"type": "played", "ms": max(0, int(played))}))

    async def microphone(self) -> None:
        room = together(quiet(12), noise(12, self.call.street)) if self.call.street else quiet(12)
        at, words, i = time.monotonic(), None, 0
        while not self.over:
            if words is None and not self.pending.empty():
                words, i, self.spoke_at = self.pending.get_nowait(), 0, time.monotonic()
            base = len(self.mic) % (len(room) - PIECE)
            piece = room[base: base + PIECE]
            if words is not None:
                piece = together(piece, words[i: i + PIECE])
                i += PIECE
                if i >= len(words):
                    self.clock.marks.append((time.monotonic() - (i - len(words)) / RATE, "caller ends", ""))  # a piece is sent once all of it has been said
                    words = None
            self.mic.extend(piece)
            with contextlib.suppress(Exception):
                await self.ws.send(piece.tobytes())
            at += PIECE / RATE
            await asyncio.sleep(max(0, at - time.monotonic()))

    async def _say(self, sound: array.array) -> None:
        """Speaks, then waits until the agent begins to answer."""
        before = self.turn
        self.pending.put_nowait(sound)
        async with asyncio.timeout(25):
            while self.turn == before and not self.over:
                await asyncio.sleep(0.01)

    async def _agent_is_done(self, wait: float) -> None:
        async with asyncio.timeout(25):
            await self.idle.wait()
        await asyncio.sleep(wait)

    async def talk(self, sounds: list[array.array], yes: array.array) -> None:
        """Goes through the script. A caller with a booking to confirm answers a question before hanging up, as a person would."""
        async with asyncio.timeout(25):
            await self.idle.wait()
        for turn, sound in zip(self.call.turns, sounds, strict=True):
            if turn.over is None:
                await self._agent_is_done(turn.wait)
                if turn.when and not re.search(turn.when, self.said, re.I):
                    continue
                if turn is self.call.turns[-1] and any(YES in t.when for t in self.call.turns):
                    for _ in range(3):
                        if self.over or not still_asking(self.said):
                            break
                        self.idle.clear()
                        await self._say(yes)
                        await self._agent_is_done(turn.wait)
                self.idle.clear()
            else:
                async with asyncio.timeout(20):
                    while not (self.talking and self.began and time.monotonic() - self.began > turn.over):
                        await asyncio.sleep(0.01)
            if self.over:
                break
            if turn.nod:
                self.pending.put_nowait(sound)
            else:
                await self._say(sound)
        async with asyncio.timeout(25):
            await self.idle.wait()
        await asyncio.sleep(0.6)

    def both(self) -> array.array:
        """Both sides of the call as one sound."""
        out = array.array("h", self.mic)
        for at, sound in self.heard:
            start = int(at * RATE)
            low = array.array("h", (int(0.8 * (sound[int(i * 1.5)])) for i in range(int(len(sound) / 1.5))))  # 24,000 to 16,000 a second
            out.extend([0] * max(0, start + len(low) - len(out)))
            for i, s in enumerate(low, start):
                out[i] = max(-32768, min(32767, out[i] + s))
        return out


def still_asking(said: str) -> bool:
    return said.rstrip().endswith("?") and not re.search("anything else|और कुछ|अजून काही", said, re.I)


def words(call: TestCall) -> list[array.array]:
    """The sound of every turn, and a "Yes." at the end."""
    out = []
    for text in [*(turn.say for turn in call.turns), "Yes."]:
        sound = spoken(text, call.voice, call.loud)
        last = max((i for i, s in enumerate(sound) if abs(s) > 400), default=0)
        out.append(sound[: last + 1])  # so "the caller's last word" is really the last
    return out


async def one_call(http, cookie: str, home: str, agent: int, call: TestCall, clock: Clock) -> Played:
    clock.marks.clear()
    sounds = await asyncio.to_thread(words, call)
    asked = await http.post("/api/preview", json={"agent": agent})
    if asked.status_code != 200:
        return Played([], "", [], [], array.array("h"), asked.json()["message"])
    async with connect(home.replace("http", "ws") + "/api/live", origin=home, additional_headers={"Cookie": f"owner_session={cookie}"}) as ws:
        caller, problem = Caller(ws, call, clock), ""
        await ws.send(json.dumps({"type": "start", "pass": asked.json()["pass"]}))
        jobs = [asyncio.create_task(j) for j in (caller.read(), caller.play(), caller.microphone())]
        try:
            await caller.talk(sounds[:-1], sounds[-1])
        except TimeoutError:
            problem = "The agent did not answer in time."
        if not caller.over:
            await ws.send(json.dumps({"type": "end"}))
        with contextlib.suppress(TimeoutError):
            async with asyncio.timeout(8):
                await asyncio.shield(jobs[0])
        ended, caller.over = caller.over or {}, caller.over or {"why": "script"}
        for j in jobs:
            j.cancel()
        await asyncio.gather(*jobs, return_exceptions=True)
    result = ended.get("result") or ""
    kept = " ".join(line["text"] for line in caller.lines)
    if not problem and not re.search(call.result, result):
        problem = "The result is not what the caller asked for."
    if call.never and re.search(call.never, f"{kept} {result}", re.I):
        problem = "A private number was kept."
    return Played(caller.lines, result, clock.replies(), caller.stops, await asyncio.to_thread(caller.both), problem)


# All of them ----------------------------------------------------------------------------------------------

PARTS = (("Hearing that the caller has finished", "heard"), ("The AI's first words", "ai first"), ("Asking for the voice", "voice asked"), ("First sound", "sound"))


def table(replies: list[dict], held: float) -> str:
    if not replies:
        return "No answers were timed."
    out = [f"{len(replies)} answers, in seconds after the caller's last word:", f"  {'':<40}{'Typical':>9}{'Slowest':>9}"]
    for name, key in PARTS:
        took = [r[key] for r in replies if key in r]
        if took:
            out.append(f"  {name:<40}{statistics.median(took):>9.2f}{max(took):>9.2f}")
    quick = sum(r["sound"] <= 1.5 for r in replies)
    return "\n".join([*out, f"  Within 1.5 seconds: {quick} of {len(replies)}." + (f" We held back for {held:.0f} seconds in all, to stay inside the free limit." if held else "")])


async def play_all(settings: Settings, chosen: list[int]) -> tuple[dict[int, Played], float, str]:
    """The calls, the seconds we held back, and why it stopped early if it did."""
    done: dict[int, Played] = {}
    clock = Clock()
    with tempfile.TemporaryDirectory() as folder, cli.opened(settings) as counted:
        home = f"http://localhost:{(port := 8017)}"
        inside = settings.model_copy(update={"database_path": Path(folder) / "app.db", "port": port, "public_url": home, "bind_address": "127.0.0.1", "public_demo": False})
        with contextlib.redirect_stdout(None):
            cli.add_demo(inside, utc_now())
        app = create_app(inside)
        timed(app.state.live, inside, counted, clock)
        server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning", **live_api.SERVER))
        running = asyncio.create_task(server.serve())
        try:
            async with httpx2.AsyncClient(base_url=home, headers={"Origin": home, "Sec-Fetch-Site": "same-origin"}, timeout=10) as http:
                while not server.started:
                    await asyncio.sleep(0.05)
                email, password = re.search(r"^Owner.*?(\S+)\s+(\S+)$", (Path(folder) / "demo-logins.txt").read_text(), re.M).groups()
                cookie = (await http.post("/api/sign-in", json={"email": email, "password": password})).cookies["owner_session"]
                agent = (await http.get("/api/agents")).json()[0]["id"]
                for n in chosen:
                    try:
                        free.check_ai(counted, settings, utc_now())
                        free.check_speech(counted, settings, utc_now())
                    except limits.LimitReached as e:
                        return done, clock.held, str(e)
                    await free.Requests(counted, settings, utc_now).quiet_moment()
                    print(f"{n:>2}. {CALLS[n - 1].title} ... ", end="", flush=True)
                    done[n] = await one_call(http, cookie, home, agent, CALLS[n - 1], clock)
                    print(done[n].problem or done[n].result or "Nothing to save", flush=True)
        finally:
            server.should_exit = True
            await running
            with contextlib.closing(database.connect(inside.database_path)) as used:
                for row in used.execute("SELECT kind, sum(amount) AS amount FROM daily_use WHERE kind IN ('listen_seconds', 'voice_characters', 'speech_micros') GROUP BY kind"):
                    limits.add(counted, row["kind"], row["amount"], utc_now())
    return done, clock.held, ""


def save(folder: Path, done: dict[int, Played], held: float) -> str:
    """Keeps the sound, the times and the page. Calls played before, and not again, stay as they were."""
    folder.mkdir(parents=True, exist_ok=True)
    for n, p in done.items():
        with wave.open(str(folder / f"{n:02}.wav"), "wb") as f:
            f.setnchannels(1)
            f.setsampwidth(2)
            f.setframerate(RATE)
            f.writeframes(p.sound.tobytes())
    kept = folder / "times.json"
    old = json.loads(kept.read_text()) if kept.exists() else {}
    every = {int(n): Played(p["lines"], p["result"], p["replies"], p["stops"], array.array("h"), p["problem"]) for n, p in old.items()} | done
    kept.write_text(json.dumps({n: {"replies": p.replies, "stops": p.stops, "lines": p.lines, "result": p.result, "problem": p.problem} for n, p in sorted(every.items())}, indent=1))
    times = table([r for p in every.values() for r in p.replies], held)
    (folder / "listen.html").write_text(page(every, times))
    return times


def page(done: dict[int, Played], times: str) -> str:
    """A page for listening and scoring. The scores stay in this browser until they are copied."""
    e = html.escape
    parts = []
    for n, p in sorted(done.items()):
        call = CALLS[n - 1]
        said = "".join(f"<p><b>{'Maya' if line['who'] == 'agent' else 'Caller'}</b> {e(line['text'])}</p>" for line in p.lines)
        first = [r["sound"] for r in p.replies]
        facts = [f"First sound: usually {statistics.median(first):.1f} s, slowest {max(first):.1f} s" if first else "", f"Silent {max(p.stops) / 1000:.1f} s after being spoken over" if p.stops else "", p.result, p.problem and f"Problem: {p.problem}"]
        scores = "".join(f'<label>{s}<select data-key="{n}. {s}"><option value="">–</option>{"".join(f"<option>{i}</option>" for i in range(1, 6))}</select></label>' for s in SCORES)
        parts.append(f'<section><h2>{n}. {e(call.title)}</h2><p>A good agent: {e(call.should)}</p><audio controls preload="none" src="{n:02}.wav"></audio>'
                     f'<ul>{"".join(f"<li>{e(f)}</li>" for f in facts if f)}</ul><details><summary>Words</summary>{said}</details><div class="scores">{scores}</div><label class="note">Notes<input data-key="{n}. Notes"></label></section>')
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width"><title>Ten test calls</title>
<style>body{{font:16px/1.55 Inter,system-ui,sans-serif;color:#101426;background:#f7f7fc;margin:0 auto;padding:32px 20px 120px;max-width:760px}}h1{{font-size:28px;margin:0 0 8px}}h2{{font-size:19px;margin:0}}
section{{background:#fff;border:1px solid #e3e3f0;border-radius:16px;padding:20px;margin-top:16px}}audio{{width:100%;margin:12px 0 4px}}ul{{padding-left:20px;margin:8px 0}}pre{{overflow-x:auto;font:14px/1.5 ui-monospace,monospace}}
.scores{{display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:12px;margin:16px 0 12px}}label{{font-size:14px;display:grid;gap:4px}}select,input,button{{font:inherit;padding:8px 10px;border:1px solid #8a8fa8;border-radius:10px;background:#fff;color:inherit}}
button{{position:fixed;bottom:24px;left:50%;transform:translateX(-50%);background:#5b3df5;color:#fff;border:0;padding:12px 22px;font-weight:600}}:focus-visible{{outline:3px solid #5b3df5;outline-offset:2px}}summary{{cursor:pointer}}</style>
<h1>Ten test calls</h1><p>The callers are computer voices. Maya is the real agent with the temporary voice. Give each part 1 to 5, where 5 is like a very good receptionist. Anything below 4 gets fixed.</p><pre>{e(times)}</pre>{"".join(parts)}<button>Copy my scores</button>
<script>const f=[...document.querySelectorAll('[data-key]')],k=e=>'orvia '+e.dataset.key;for(const e of f){{try{{e.value=localStorage.getItem(k(e))||''}}catch{{}}e.onchange=()=>{{try{{localStorage.setItem(k(e),e.value)}}catch{{}}}}}}
document.querySelector('button').onclick=async b=>{{const t=f.filter(e=>e.value).map(e=>e.dataset.key+': '+e.value).join('\\n')||'No scores yet';let ok=true;try{{await navigator.clipboard.writeText(t)}}catch{{ok=false;prompt('Copy these scores',t)}}b.target.textContent=ok?'Copied':'Copy my scores';setTimeout(()=>b.target.textContent='Copy my scores',2000)}}</script></html>"""


def main(settings: Settings, which: str = "") -> None:
    if not shutil.which("say"):
        sys.exit("The test calls need a Mac, because its voices play the callers. You can still make the calls yourself: see docs/guides/ten-test-calls.md.")
    if not (settings.gemini_api_key.get_secret_value() and settings.deepgram_api_key.get_secret_value()):
        sys.exit("This needs both free keys. Add GEMINI_API_KEY and DEEPGRAM_API_KEY to the .env file first.")
    try:
        chosen = sorted({int(n) for n in which.split(",")}) if which else list(range(1, len(CALLS) + 1))
        assert all(1 <= n <= len(CALLS) for n in chosen)
    except (ValueError, AssertionError):
        sys.exit("Say which calls with numbers from 1 to 10, such as 2,6.")
    print(f"This makes {len(chosen)} real calls with computer voices, one after another. It is free, and uses about {8 * len(chosen)} of today's {settings.gemini_requests_a_day} AI requests.\n", flush=True)
    done, held, stopped = asyncio.run(play_all(settings, chosen))
    folder = settings.database_path.parent / "test-calls"
    times = save(folder, done, held)
    print(f"\n{stopped or times}\n\nListen and score: {folder / 'listen.html'}")
    if sys.stdout.isatty():
        subprocess.run(["open", str(folder / "listen.html")])


if __name__ == "__main__":
    if sys.argv[1:] == ["sheet"]:
        (ROOT / "docs" / "guides" / "ten-test-calls.md").write_text(sheet())
    else:
        main(Settings(), (sys.argv[1:] or [""])[0])
