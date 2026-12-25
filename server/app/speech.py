"""Hearing and speaking, each behind a small interface. Deepgram does both for preview calls.

Every request opts out of Deepgram's training, and the addresses are fixed, so sound and keys go nowhere else.
Nothing here is ever tried again by itself.
"""
import asyncio
import json
import logging
from collections.abc import AsyncIterator, Iterable, Sequence
from dataclasses import dataclass
from typing import Protocol
from urllib.parse import urlencode

from websockets.asyncio.client import connect
from websockets.exceptions import ConnectionClosed, InvalidHandshake, InvalidStatus

log = logging.getLogger(__name__)

HEAR_RATE, VOICE_RATE = 16_000, 24_000  # samples a second, two bytes each
VOICE_MS = VOICE_RATE * 2 // 1000  # bytes in a millisecond
PLACES = {"india": "wss://api.in.deepgram.com", "us": "wss://api.deepgram.com"}  # Deepgram's own addresses. From India, the first answers in a tenth of the time
MOST_WORDS, LONGEST_WORDS = 50, 700  # Deepgram takes up to 500 tokens
# When a caller has finished, tested with 24 recorded sentences on 25 December 2026. At Deepgram's usual 0.7 it cut into three of them, one a phone number.
TURNS = {"eot_threshold": 0.8, "eager_eot_threshold": 0.5, "eot_timeout_ms": 3000}
# Which listener understands which languages, tested on 25 December 2026. Only the newest one knows Marathi, and Deepgram offers that one only from the United States.
# It is told the business's own words, and never a list of common names: with such a list, "Aayush" became "Aishwarya" every time.
VOICES = {"en": "flux-priya-en", "hi": "flux-shreya-hi", "mr": "flux-pooja-mr"}  # temporary, all female. The final voices wait for Twilio
SPEEDS = {"en": (0.85, 1.2), "hi": (0.85, 1.15), "mr": (0.85, 1.15)}  # Deepgram's limits are wider for English, but it stops sounding natural


def listener(languages: Sequence[str], place: str) -> tuple[str, str]:
    """The model, and where it is."""
    if "mr" in languages:
        return "flux-general-multi-v1.5", PLACES["us"]
    return "flux-general-multi" if "hi" in languages else "flux-general-en", PLACES[place]


class SpeechDown(Exception):
    """The speech service could not start, or stopped. `status` is its answer, or 0 for none."""

    def __init__(self, status: int = 0) -> None:
        super().__init__("The speech service didn't answer. Try again in a few minutes.")
        self.status = status


@dataclass(frozen=True)
class Heard:
    """What the caller has said so far in this turn."""

    text: str
    done: bool = False
    sure: float = 1.0  # about the word it is most sure of
    likely: bool = False  # they have probably finished, but may still go on


class Finished:
    """The voice has sent all the sound of one reply."""


def _weight(text: str) -> int:
    """How long words take to say, with the pauses after commas and sentences."""
    return len(text) + 6 * sum(text.count(c) for c in ".?!") + 3 * text.count(",")


def words_played(text: str, played_ms: int, whole_ms: int = 0) -> str:
    """The whole words that fit in the sound that was played. Used when the voice service cannot say, and never more than was heard."""
    share = played_ms / max(whole_ms or 70 * _weight(text), 1)
    if share >= 1:
        return text
    kept, most = "", share * _weight(text)
    for word in text.split(" "):
        longer = f"{kept} {word}".strip()
        if _weight(longer.rstrip(".?!,")) > most:
            break
        kept = longer
    return kept


class Ears(Protocol):
    async def open(self) -> None: ...
    async def hear(self, sound: bytes) -> None: ...
    def words(self) -> AsyncIterator[Heard]: ...
    async def close(self) -> None: ...


class Voice(Protocol):
    async def open(self) -> None: ...
    async def tune(self, language: str, speed: float) -> None: ...
    async def say(self, text: str) -> None: ...
    async def finish(self) -> None: ...
    async def stop(self, played_ms: int) -> str | None: ...
    def sounds(self) -> AsyncIterator[bytes | Finished]: ...
    async def close(self) -> None: ...


async def _open(address: str, key: str, **options):
    try:
        return await connect(f"{address}?{urlencode(options | {'mip_opt_out': 'true'}, doseq=True)}", additional_headers={"Authorization": f"Token {key}"}, open_timeout=5, close_timeout=1, max_size=2**20, compression=None)
    except InvalidStatus as e:
        log.warning("Deepgram refused with %s", e.response.status_code)
        raise SpeechDown(e.response.status_code) from None
    except (InvalidHandshake, OSError, TimeoutError) as e:
        log.warning("Could not reach Deepgram: %s", type(e).__name__)
        raise SpeechDown from None


class DeepgramEars:
    """Flux speech-to-text. It decides when a caller starts and finishes a turn."""

    def __init__(self, key: str, address: str, words: Iterable[str] = (), languages: Sequence[str] = ("en",)) -> None:
        """`words` are names and services this business uses, so that "balayage" is heard as itself."""
        self._key, self._address, self._line, self._words = key, address, None, []
        self._model, self._hints = listener(languages, "india")[0], {"language_hint": list(languages)} if set(languages) != {"en"} else {}
        for word in dict.fromkeys(" ".join(w.split()) for w in words):
            new = word.lower() not in map(str.lower, self._words) and 0 < len(word) <= 60
            if new and len(self._words) < MOST_WORDS and sum(map(len, self._words)) + len(word) <= LONGEST_WORDS:
                self._words.append(word)

    async def open(self) -> None:
        self._line = await _open(self._address, self._key, model=self._model, encoding="linear16", sample_rate=HEAR_RATE, **TURNS, **self._hints, **({"keyterm": self._words} if self._words else {}))

    async def hear(self, sound: bytes) -> None:
        try:
            await self._line.send(sound)
        except ConnectionClosed:
            pass  # words() reports it

    async def words(self) -> AsyncIterator[Heard]:
        async for message in _messages(self._line):
            if message.get("type") == "Error":
                log.warning("Deepgram stopped listening: %s", message.get("code"))
                raise SpeechDown
            if message.get("type") == "TurnInfo" and (text := message["transcript"].strip()):
                yield Heard(text, message["event"] == "EndOfTurn", max((float(w["confidence"]) for w in message["words"]), default=1.0), message["event"] == "EagerEndOfTurn")
        raise SpeechDown  # it only ends by itself when something is wrong

    async def close(self) -> None:
        if self._line:
            await self._line.close()


async def _messages(line) -> AsyncIterator[dict | bytes]:
    """Ends when the line closes, for any reason. The caller decides whether that is a problem."""
    try:
        async for message in line:
            yield message if isinstance(message, bytes) else json.loads(message)
    except ConnectionClosed as e:
        if e.rcvd or not e.sent:  # not when we hung up ourselves
            log.warning("The line to Deepgram dropped: %s", e.rcvd.code if e.rcvd else "no reason")


class DeepgramVoice:
    """Flux text-to-speech. After an interruption it can say which words were really heard."""

    ANSWER_WITHIN = 0.6  # seconds, because the caller is already talking

    def __init__(self, key: str, address: str, language: str = "en") -> None:
        self._key, self._address, self._line, self._language = key, address, None, language
        self._closed = False
        self._stopping: asyncio.Future | None = None
        self._leaving: set[asyncio.Task] = set()

    async def open(self) -> None:
        self._line = await _open(self._address, self._key, model=VOICES[self._language], encoding="linear16", sample_rate=VOICE_RATE)
        self._before = self._bytes = 0  # milliseconds of earlier replies, and sound made for this one
        self._making = False  # Deepgram can only stop a reply it is still making
        self._speed = 1.0

    async def _new_line(self) -> None:
        """Hanging up the old one can take seconds, so nobody waits for that."""
        old = self._line
        await self.open()
        self._leaving = {t for t in self._leaving if not t.done()} | {asyncio.create_task(old.close())}

    async def tune(self, language: str, speed: float) -> None:
        """Before a reply: the caller's language, which is another voice on another line, and about their speed."""
        if language != self._language:
            self._language = language
            await self._new_line()
        slowest, fastest = SPEEDS[language]
        speed = round(min(max(speed, slowest), fastest) * 20) / 20  # it takes steps of 0.05
        if speed != self._speed:
            self._speed = speed
            await self._send({"type": "Configure", "speed": speed})

    async def _send(self, message: dict) -> None:
        try:
            await self._line.send(json.dumps(message))
        except ConnectionClosed:
            raise SpeechDown from None

    async def say(self, text: str) -> None:
        self._making = True
        await self._send({"type": "Speak", "text": f"{text} "})  # it never adds a space between sentences itself

    async def finish(self) -> None:
        await self._send({"type": "Flush"})

    async def stop(self, played_ms: int) -> str | None:
        """Stops this reply. Returns the words that were heard, or None when Deepgram cannot say.

        It makes sound much faster than it plays, so a reply is often finished here while the caller still hears it.
        """
        if not self._making:
            return None
        self._stopping = asyncio.get_running_loop().create_future()
        at = self._before + max(1, min(played_ms, self._bytes // VOICE_MS))
        try:
            await self._send({"type": "Interrupt", "playback_offset": {"type": "time_ms", "value": at}})
            heard = await asyncio.wait_for(self._stopping, self.ANSWER_WITHIN)
        except TimeoutError:
            heard = None
        finally:
            self._stopping = None
        if heard is not None:
            self._before, self._bytes, self._making = at, 0, False
        elif self._making:  # it may still be talking, so start again with a clean line
            await self._new_line()
        return heard

    async def sounds(self) -> AsyncIterator[bytes | Finished]:
        while not self._closed:
            line = self._line
            async for message in _messages(line):
                if isinstance(message, bytes):
                    self._bytes += len(message)
                    if not self._stopping:
                        yield message
                    continue
                match message.get("type"):
                    case "SpeechMetadata":
                        self._before, self._bytes, self._making = self._before + self._bytes // VOICE_MS, 0, False
                        if not self._stopping:
                            yield Finished()
                        elif not self._stopping.done():  # it finished just before we asked it to stop
                            self._stopping.set_result(None)
                    case "SpeechInterrupted" if self._stopping and not self._stopping.done():
                        self._stopping.set_result(message.get("text_spoken"))
                    case "ConfigureFailure":
                        log.warning("Deepgram kept its usual speed: %s", message.get("code"))
                    case "Warning":
                        log.info("Deepgram's voice says: %s", message.get("code"))
                        if self._stopping and not self._stopping.done() and message.get("code") in ("NO_AUDIO_GENERATED", "INVALID_INTERRUPT_OFFSET", "INTERRUPT_IN_PROGRESS"):
                            self._stopping.set_result(None)
                    case "Error":
                        log.warning("Deepgram stopped speaking: %s", message.get("code"))
                        raise SpeechDown
            if line is self._line and not self._closed:
                raise SpeechDown

    async def close(self) -> None:
        self._closed = True
        if self._line:
            await asyncio.gather(self._line.close(), *self._leaving, return_exceptions=True)
