"""Whole calls with recorded sound: silence, noise, "uh-huh", two people at once, a lost connection, and private numbers said aloud.

The recordings go through our real Deepgram code to a stand-in on this computer, which hears by loudness and reads the words from a script.
So these tests prove how a call behaves, not how well Deepgram understands people. That needs the real service.
"""
import asyncio
import time

import pytest

from app import live, practice
from app.calls import CallSession, open_call
from app.model import ScriptedModel, Tool
from app.speech import HEAR_RATE, DeepgramEars, DeepgramVoice

from .recordings import after, noise, quiet, speech, together

pytestmark = pytest.mark.anyio
FAST = 3  # sound is played and heard three times faster than real, so the tests are short
HAIRCUT, REPLY = "Hi, I'd like a haircut.", "Sure, what day and time would you like?"
BOOK = [Tool("book_appointment", {"service": "haircut", "day": "friday", "time": "11:00", "name": "Riya"})]


class Phone:
    """The caller's side. It plays what it is sent at a steady speed, as a real speaker does."""

    def __init__(self, call):
        self.call, self.messages, self.cut_at = call, [], None
        self._new(0)
        self.ticking = asyncio.create_task(self._tick())

    def _new(self, turn):
        self.turn, self.sent, self.began, self.whole, self.playing = turn, 0, None, None, True

    @property
    def played(self):
        return 0 if self.began is None else int(min(self.sent, (time.monotonic() - self.began) * 1000 * FAST))

    async def send(self, message):
        self.messages.append(message)
        match message["type"]:
            case "speaking":
                self._new(message["turn"])
            case "spoken":
                self.whole = message["ms"]
            case "stop":
                self.cut_at, self.playing = self.played, False
                self.call.receive({"type": "stopped", "turn": message["turn"], "ms": self.cut_at})

    async def sound(self, sound):
        self.began = self.began or time.monotonic()
        self.sent += len(sound) // 48

    async def _tick(self):
        while True:
            await asyncio.sleep(0.01)
            if self.playing and self.began:
                self.call.receive({"type": "played", "ms": self.played})
                if self.whole is not None and self.played >= self.whole:
                    self.playing = False
                    self.call.receive({"type": "finished", "turn": self.turn})

    def of(self, kind):
        return [m for m in self.messages if m["type"] == kind]

    @property
    def lines(self):
        return [(x["who"], x["text"]) for x in self.of("lines")[-1]["lines"]]


class Recorded:
    def __init__(self, db, settings, clock, salon, stand_in, answers):
        call = open_call(db, settings, business_id=salon[0], version_id=salon[1], channel="test", now=clock())
        self.db, self.unheard = db, stand_in.lines["caller"]  # the script lines no sound has reached yet
        session = CallSession(db, settings, call, ScriptedModel(answers), clock, can_transfer=False)
        self.live = live.LiveCall(session, lambda: DeepgramEars("test", f"{stand_in.address}/v2/listen/caller"), lambda: DeepgramVoice("test", f"{stand_in.address}/v2/speak"),
                                  allowed=lambda: True, refused=lambda status: f"Refused {status}", pace=live.Pace(quiet=8 / FAST, answer=0.3, look=0.05, back=2))
        self.phone = Phone(self.live)
        self.live.attach(self.phone)
        self.tasks = [asyncio.create_task(self.live.run())]

    def play(self, sound):
        """Speaks the recording into the call, then stays quiet, as an open microphone does."""
        async def speak():
            data, piece, at = sound.tobytes(), HEAR_RATE * 2 * 80 // 1000, time.monotonic()
            for i in range(10**6):
                part = data[i * piece: (i + 1) * piece]
                await self.live.hear(part.ljust(piece, b"\0"))
                at += 0.08 / FAST
                await asyncio.sleep(max(0, at - time.monotonic()))
        self.tasks.append(asyncio.create_task(speak()))

    async def until(self, ready, seconds=8):
        async with asyncio.timeout(seconds):
            while not ready():
                assert not self.tasks[0].done(), self.phone.messages[-3:]
                await asyncio.sleep(0.005)

    def done(self, turn):
        """The caller heard all of this turn."""
        return lambda: self.phone.turn == turn and self.phone.whole is not None and not self.phone.playing and not self.live.speaking

    async def end(self):
        if not self.tasks[0].done():
            self.live.receive({"type": "end"})
            await asyncio.wait_for(self.tasks[0], 5)
        for t in [*self.tasks[1:], self.phone.ticking]:
            t.cancel()


@pytest.fixture
async def ring_up(db, settings, clock, salon):
    made = []
    async with practice.StandIn({}, practice.tone) as stand_in:
        def start(heard, answers=()):
            stand_in.lines["caller"] = list(heard)
            made.append(Recorded(db, settings, clock, salon, stand_in, list(answers)))
            return made[-1]

        yield start
        for r in made:
            await r.end()


async def test_a_recorded_caller_is_heard_and_answered(ring_up):
    sound = speech(HAIRCUT)  # always made before the call starts, because making it takes a moment
    r = ring_up([HAIRCUT], [[REPLY]])
    await r.until(r.done(1))
    r.play(sound)
    await r.until(r.done(2))
    assert r.phone.lines[-2:] == [("caller", HAIRCUT), ("agent", REPLY)] and not r.phone.of("stop")
    assert r.phone.of("hearing")[0]["text"] == "Hi, I'd"  # the words showed while they were being said


async def test_talking_over_the_greeting_keeps_only_what_was_played(ring_up):
    sound = speech(HAIRCUT)
    r = ring_up([HAIRCUT], [[REPLY]])
    await r.until(lambda: r.phone.played > 900)
    r.play(sound)
    await r.until(r.done(2))
    whole = "Hi, this is Maya, the AI assistant at Glow Hair Salon. How can I help?"
    (who, greeting), *rest = r.phone.lines
    assert who == "agent" and whole.startswith(greeting) and 0 < len(greeting) < len(whole) - 10
    assert len(greeting) <= r.phone.cut_at / 60 + 1  # the stand-in takes 60 milliseconds for each letter
    assert rest == [("caller", HAIRCUT), ("agent", REPLY)]


@pytest.mark.parametrize("words", ["Uh-huh.", "Mm-hmm.", "Okay."])
async def test_uh_huh_lets_the_agent_go_on(ring_up, words):
    sound = speech(words, "Samantha")
    r = ring_up([words])
    await r.until(lambda: r.phone.played > 600)
    r.play(sound)
    await r.until(r.done(1))
    assert not r.unheard and not r.phone.of("stop") and r.phone.lines[0][1].endswith("How can I help?")


async def test_a_noisy_street_neither_stops_the_agent_nor_is_answered(ring_up):
    sound = after(noise(2.5), quiet(1), noise(2))
    r = ring_up([{"text": "the", "sure": 0.2}, {"text": "uh", "sure": 0.2}])
    await r.until(lambda: r.phone.played > 600)
    r.play(sound)
    await r.until(r.done(1))
    await r.until(r.done(2), 12)
    assert not r.unheard and not r.phone.of("stop") and all(who == "agent" for who, _ in r.phone.lines)


async def test_silence_is_asked_about_once_and_then_the_call_ends(ring_up):
    r = ring_up([])
    r.play(quiet(1))
    await asyncio.wait_for(asyncio.shield(r.tasks[0]), 20)
    said = [text for _, text in r.phone.lines]
    assert said.count("Are you still there?") == 1 and len(said) == 3
    assert r.phone.of("ended")[0]["why"] == "agent"


async def test_two_people_at_once_are_asked_again_and_nothing_is_booked(ring_up, db):
    sound = together(speech("I'd like a haircut on Friday please."), speech("No, tell them it's for Tuesday morning.", "Samantha", 0.9))
    r = ring_up([{"text": "I'd like no tell haircut Tuesday Friday", "sure": 0.35}], [BOOK])
    await r.until(r.done(1))
    r.play(sound)
    await r.until(r.done(2))
    assert r.phone.lines[-1][0] == "agent" and "Friday" not in str(r.phone.lines)
    await r.end()
    assert db.execute("SELECT count(*) FROM appointments").fetchone()[0] == 0


async def test_a_line_lost_mid_sentence_comes_back_to_the_same_call(ring_up, db):
    sound = speech(HAIRCUT)
    r = ring_up([HAIRCUT], [[REPLY]])
    await r.until(lambda: r.phone.played > 900)
    r.live.detach(r.phone)
    r.phone.ticking.cancel()
    heard = r.phone.played
    await asyncio.sleep(0.3)
    r.phone = Phone(r.live)
    r.live.attach(r.phone)
    await r.until(lambda: r.phone.of("speaking"))
    first = r.phone.lines[0][1]
    assert "Hi, this is Maya".startswith(first[:16]) and len(first.rstrip(",")) <= heard / 60 + 1  # a comma makes no sound
    await r.until(lambda: r.phone.whole is not None and not r.phone.playing)
    r.play(sound)
    await r.until(lambda: ("agent", REPLY) in r.phone.lines)
    assert db.execute("SELECT count(*) FROM calls").fetchone()[0] == 1


@pytest.mark.parametrize("said, secret", [("My card number is four one one one, one one one one, one one one one, one one one one.", ("four", "one one")), ("My OTP is four seven one two nine three.", ("four", "seven", "nine"))])
async def test_private_numbers_said_aloud_reach_neither_the_captions_nor_the_record(ring_up, db, said, secret):
    sound = speech(said)
    r = ring_up([said], [["You don't need to share that."]])
    await r.until(r.done(1))
    r.play(sound)
    await r.until(r.done(2))
    assert len(r.phone.of("hearing")) >= 3  # it was shown piece by piece
    await r.end()
    everything = str(r.phone.messages) + str([tuple(x) for x in db.execute("SELECT lines FROM transcripts")])
    assert not [s for s in secret if s in everything.lower()]
