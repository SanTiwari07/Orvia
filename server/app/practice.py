"""A practice call: the real call screen, engine, gate and connection, with no keys, no cost and nothing sent anywhere.

A stand-in on this computer takes Deepgram's place and speaks its documented messages. It understands nothing.
When it hears someone talking, it "hears" the next line of a script. The AI's answers are scripted too.
The automated tests use the same stand-in.
"""
import array
import asyncio
import contextlib
import json
import math
import re
import shutil
import subprocess
import tempfile
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

from fastapi import FastAPI
from websockets.asyncio.server import serve
from websockets.exceptions import ConnectionClosed

from . import samples
from .api import create_app
from .model import Tool
from .settings import Settings, utc_now
from .speech import HEAR_RATE, VOICE_MS, VOICE_RATE, DeepgramEars, DeepgramVoice

LOUD = 500  # out of 32,768. Quieter than this is an empty room
QUIET_ENDS = 0.6  # seconds of quiet that end a turn


def tone(text: str) -> bytes:
    """A soft hum as long as the words would take. For tests, and for computers without a built-in voice."""
    count = int(VOICE_RATE * len(text) * 0.06)
    return array.array("h", (int(2500 * math.sin(i * 0.05) * abs(math.sin(i * 0.0006))) for i in range(count))).tobytes()


def built_in_voice(text: str) -> bytes:
    """The Mac's own voice, so a practice call can be heard."""
    with tempfile.TemporaryDirectory() as folder:
        file = Path(folder) / "voice.wav"
        done = subprocess.run(["say", "-v", "Rishi", "-o", file, f"--data-format=LEI16@{VOICE_RATE}", "--", text], capture_output=True)
        return tone(text) if done.returncode else _sound_in(file.read_bytes())


def _sound_in(wav: bytes) -> bytes:
    at = wav.index(b"data")
    return wav[at + 8:][: int.from_bytes(wav[at + 4: at + 8], "little")]


def best_voice() -> Callable[[str], bytes]:
    return built_in_voice if shutil.which("say") else tone


def loudness(sound: bytes) -> float:
    samples = array.array("h", sound)
    return math.sqrt(sum(s * s for s in samples) / len(samples)) if samples else 0


class StandIn:
    """Deepgram's two addresses, on this computer only. `lines` gives the script for each path."""

    def __init__(self, lines: dict[str, list], voice: Callable[[str], bytes] = tone) -> None:
        self.lines, self.voice = lines, voice
        self.asked: list[tuple[str, dict, str]] = []  # address, options and key of each connection
        self.said: list[str] = []
        self.sound: dict[str, bytearray] = {}  # what each listener was sent. Only for tests, and only in memory
        self.keep_sound = False
        self.interrupts = 0
        self.refuse_with = 0
        self.lines_open: set = set()

    async def __aenter__(self) -> "StandIn":
        async def door(_, request):
            if self.refuse_with:
                return _.respond(self.refuse_with, "no")
        self._server = await serve(self._connected, "127.0.0.1", 0, process_request=door, compression=None)
        self.address = f"ws://127.0.0.1:{self._server.sockets[0].getsockname()[1]}"
        return self

    async def __aexit__(self, *_) -> None:
        self._server.close()
        await self._server.wait_closed()

    async def _connected(self, line) -> None:
        url = urlsplit(line.request.path)
        self.asked.append((url.path, {k: v if k in ("keyterm", "language_hint") else v[0] for k, v in parse_qs(url.query).items()}, line.request.headers.get("Authorization", "")))
        self.lines_open.add(line)
        try:
            await line.send(json.dumps({"type": "Connected", "request_id": "stand-in", "sequence_id": 0}))
            _, _, kind, *name = url.path.split("/")
            await (self._listen(line, "/".join(name), "eager_eot_threshold" in parse_qs(url.query)) if kind == "listen" else self._speak(line))
        except ConnectionClosed:
            pass
        finally:
            self.lines_open.discard(line)

    async def _listen(self, line, name: str, early: bool) -> None:
        script = self.lines.setdefault(name, [])
        turn, words, told, loud, quiet, since, likely = 0, None, 0, 0.0, 0.0, 0.0, False

        async def tell(event: str, text: str, sure: float = 0.95) -> None:
            await line.send(json.dumps({"type": "TurnInfo", "event": event, "request_id": "stand-in", "sequence_id": 1, "turn_index": turn, "audio_window_start": 0, "audio_window_end": 0, "transcript": text,
                                        "words": [{"word": w, "confidence": sure} for w in text.split()], "end_of_turn_confidence": 0.1} | ({"trigger": "model"} if event == "EndOfTurn" else {})))

        async for sound in line:
            if isinstance(sound, str):
                continue
            if self.keep_sound:
                self.sound.setdefault(name, bytearray()).extend(sound)
            length = len(sound) / 2 / HEAR_RATE
            since += length
            if loudness(sound) > LOUD:
                loud, quiet = loud + length, 0.0
                if likely:
                    likely = False
                    await tell("TurnResumed", " ".join(words.split()[:told]), sure)
            else:
                quiet += length
            if words is None and loud >= 0.2 and script:
                words, sure = (script.pop(0), 0.95)
                if isinstance(words, dict):  # words it is not sure about, as noise can give
                    words, sure = words["text"], words["sure"]
                told = 0
            if words and since >= 0.25 and loud:
                shown = min(len(words.split()), told + 2)
                await tell("Update" if told else "StartOfTurn", " ".join(words.split()[:shown]), sure)
                told, since = shown, 0.0
            elif since >= 0.25:
                await tell("Update", " ".join((words or "").split()[:told]))
                since = 0.0
            if early and words and told and not likely and quiet >= QUIET_ENDS / 2:
                likely, told = True, len(words.split())
                await tell("EagerEndOfTurn", words, sure)
            if quiet >= QUIET_ENDS:
                likely = False
                if words and told:
                    await tell("EndOfTurn", words, sure)
                    turn += 1
                words, loud = None, 0.0

    async def _speak(self, line) -> None:
        """Sound comes faster than it plays, as it does from Deepgram. Only one reply at a time."""
        waiting: asyncio.Queue = asyncio.Queue()
        made: list[tuple[str, int, int]] = []  # words, and when they start and end, counted in played sound
        state = {"at": 0, "last": 0, "talking": False, "stop": 0}

        async def make() -> None:
            while True:
                text, stop = await waiting.get()
                if stop != state["stop"]:
                    continue
                if text is None:
                    await line.send(json.dumps({"type": "Flushed", "speech_id": "s"}))
                    await line.send(json.dumps({"type": "SpeechMetadata", "speech_id": "s", "audio_duration_ms": 0, "billable_character_count": 0}))
                    state["talking"] = False
                    made[:] = [("", state["at"], state["at"])]  # an Interrupt is only ever about the reply being made
                    continue
                sound = await asyncio.to_thread(self.voice, text)
                if stop != state["stop"]:
                    continue
                made.append((text, state["at"], state["at"] + len(sound) // VOICE_MS))
                state["at"] += len(sound) // VOICE_MS
                for i in range(0, len(sound), 100 * VOICE_MS):
                    if stop != state["stop"]:
                        break
                    await line.send(sound[i: i + 100 * VOICE_MS])
                    await asyncio.sleep(0.004)

        work = asyncio.create_task(make())
        try:
            async for message in line:
                message = json.loads(message)
                match message["type"]:
                    case "Speak":
                        self.said.append(message["text"].strip())
                        if not state["talking"]:
                            state["talking"] = True
                            await line.send(json.dumps({"type": "SpeechStarted", "speech_id": "s"}))
                        waiting.put_nowait((message["text"], state["stop"]))
                    case "Configure":
                        await line.send(json.dumps({"type": "ConfigureSuccess", "speed": message["speed"]}))
                    case "Flush":
                        waiting.put_nowait((None, state["stop"]))
                    case "Interrupt":
                        self.interrupts += 1
                        offset = message["playback_offset"]["value"]
                        if not made or offset <= state["last"]:
                            await line.send(json.dumps({"type": "Warning", "code": "INVALID_INTERRUPT_OFFSET" if made else "NO_AUDIO_GENERATED", "description": ""}))
                            continue
                        state["stop"] += 1
                        spoken = []
                        for text, start, end in made:
                            if start < min(end, offset):
                                words = text.split()
                                spoken += words[: int(len(words) * min(1, (offset - start) / (end - start)))]
                        state.update(last=offset, at=offset, talking=False)
                        made[:] = [("", offset, offset)]
                        await line.send(json.dumps({"type": "SpeechInterrupted", "audio_played_ms": offset, "text_spoken": " ".join(spoken), "text_remaining": "", "metadata": {}}))
        finally:
            work.cancel()


# The practice conversation ---------------------------------------------------------------------------

_book = lambda day, at: [Tool("book_appointment", {"service": "haircut", "day": day, "time": at, "name": "Riya"})]
ANSWERS = {
    "Hi, I'd like a haircut.": ["Sure, what day and time would you like, and what's your name?"],
    "Tuesday at four. It's Riya.": _book("tuesday", "16:00"),
    "No, sorry, Friday at eleven.": _book("friday", "11:00"),
    "What else do you do?": ["We also do colour. It's fifteen hundred rupees and takes about ninety minutes. We're open from Tuesday to Sunday, ten in the morning until eight in the evening, and we're closed on Mondays. Would you like to add that?"],
    "No thanks, that's all. Bye.": [Tool("end_call", {})],
}
PRACTICE = ["Hi, I'd like a haircut.", "Tuesday at four. It's Riya.", "No, sorry, Friday at eleven.", "Yes, please.", "What else do you do?", "No thanks, that's all. Bye."]
CAREFUL = "Sorry, I can't do that, and I don't know, but I can take a message."  # what the practice AI says to every test caller


class PracticeModel:
    """Answers the lines it knows, and asks again for any other."""

    name = "scripted"

    def __init__(self, answers: dict = ANSWERS, otherwise: list = ("Sorry, could you say that again?",)) -> None:
        self.answers, self.otherwise = answers, otherwise

    async def reply(self, system, items, tools):
        said = next((i.text for i in reversed(items) if type(i).__name__ == "Caller"), "")
        for piece in self.answers.get(said, self.otherwise):
            yield piece


# The practice server ---------------------------------------------------------------------------------


def settings(mine: Settings) -> Settings:
    """The usual settings, with another address, another database and no keys at all."""
    port = mine.port + 1
    return Settings(_env_file=None, port=port, public_url=f"http://localhost:{port}", bind_address="127.0.0.1", database_path=mine.database_path.parent / "practice" / "app.db", web_path=mine.web_path,
                    gemini_api_key="", deepgram_api_key="", anthropic_api_key="", public_demo=mine.public_demo)


def make_app(settings: Settings, clock: Callable[[], datetime] = utc_now, lines: list = PRACTICE, answers: dict = ANSWERS, voice: Callable[[str], bytes] | None = None) -> FastAPI:
    app = create_app(settings, clock)
    desk, usual = app.state.live, app.router.lifespan_context
    desk.practice = True

    @contextlib.asynccontextmanager
    async def running(app: FastAPI):
        async with StandIn({}, voice or best_voice()) as deepgram, usual(app) as state:
            app.state.stand_in = deepgram
            script = lambda: f"{len(deepgram.lines)}"

            def new_call(*_) -> PracticeModel:  # asked for once in each call, so every call starts the script again
                deepgram.lines[str(len(deepgram.lines) + 1)] = list(lines)
                return PracticeModel(answers)

            desk.make_model = new_call
            desk.make_ears = lambda words, languages: DeepgramEars("practice", f"{deepgram.address}/v2/listen/{script()}", words, languages)
            desk.make_voice = lambda language="en": DeepgramVoice("practice", f"{deepgram.address}/v2/speak", language)

            def new_writer(words: list[str]) -> DeepgramEars:  # an owner who reads out the example job
                key = str(len(deepgram.lines) + 1)
                deepgram.lines[key] = re.split(r"(?<=\.)\s+", samples.SALON_JOB)
                return DeepgramEars("practice", f"{deepgram.address}/v2/listen/{key}", words)

            desk.make_writer = new_writer
            app.state.checker.make_model, app.state.checker.practice = lambda *_: PracticeModel({}, [CAREFUL]), True
            yield state

    app.router.lifespan_context = running
    return app
