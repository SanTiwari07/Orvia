"""The caller talks over the agent. It stops at once, and only the words the caller really heard are kept."""
import asyncio

import pytest

from app import live, speech
from app.calls import CallSession, open_call
from app.listening import is_nod
from app.model import ScriptedModel, Tool
from app.speech import Finished, Heard, SpeechDown

pytestmark = pytest.mark.anyio
BOOK = [Tool("book_appointment", {"service": "haircut", "day": "friday", "time": "11:00", "name": "Riya"})]
READ_BACK = "That's a haircut on Friday the first of January, at eleven in the morning, for Riya. Shall I book it?"


# The engine --------------------------------------------------------------------------------------------


async def test_words_are_trimmed_even_when_a_sentence_was_still_being_sent(ring):
    call = ring([["We open at ten. We close at eight."]])
    turn = call.talk.hear("When are you open?")
    await anext(turn)
    await turn.aclose()
    call.talk.interrupted("We open")
    assert call.talk.transcript[-1] == ("agent", "We open")


async def test_a_reply_nobody_heard_leaves_no_empty_line_and_no_older_words_are_lost(ring):
    call = ring([["We open at ten."]])
    await call.greet()
    greeting = call.talk.transcript[-1]
    turn = call.talk.hear("When are you open?")
    await anext(turn)
    await turn.aclose()
    call.talk.interrupted("")
    assert call.talk.transcript == [greeting, ("caller", "When are you open?")]


async def test_a_caller_who_goes_on_while_the_ai_thinks_changes_nothing_older(ring):
    call = ring([["Hello"]])
    await call.greet()
    before = list(call.talk.transcript)
    turn = call.talk.hear("I'd like")
    await turn.aclose()
    call.talk.interrupted("")
    assert call.talk.transcript == [*before, ("caller", "I'd like")]


async def test_after_a_lost_connection_the_read_back_is_said_again_in_full(ring, db):
    call = ring([BOOK])
    await call.say("Haircut Friday at eleven, Riya")
    call.talk.cut_off("That's a haircut on")
    assert await call._play(call.talk.back()) == f"Sorry, we got cut off. {READ_BACK}"
    await call.say("yes")
    assert db.execute("SELECT count(*) FROM appointments").fetchone()[0] == 1


async def test_after_a_lost_connection_a_new_call_is_greeted_and_an_older_one_goes_on(ring):
    call = ring([["We open at ten."]])
    greeting = await call.greet()
    call.talk.cut_off("Hi, this")
    assert await call._play(call.talk.back()) == greeting
    await call.say("When are you open?")
    assert await call._play(call.talk.back()) == "Sorry, we got cut off for a moment. What were you saying?"


async def test_live_captions_hide_private_details_before_the_sentence_is_finished(ring):
    call = ring([["Okay."]])
    show = call.talk.preview
    assert show("Friday at eleven please") == "Friday at eleven please"
    for said in ("my code is four seven one two", "it's 4111 1111 11", "4 1 1 1", "my OTP is 48"):
        assert not any(d in show(said) for d in ("four seven", "4111", "4 1 1", "48")), show(said)
    await call.say("My card number is")
    assert "4 5" not in show("4 5 3 2")


@pytest.mark.parametrize("text, nod", [("uh-huh", True), ("Uh huh.", True), ("Mm-hmm", True), ("yeah", True), ("Okay, right.", True), ("I see", True), ("Haan ji", True), ("achha", True),
                                       ("yeah but Friday", False), ("no", False), ("wait", False), ("stop", False), ("sorry?", False), ("Hello", False), ("right now", False), ("", False)])
async def test_which_words_only_mean_go_on(text, nod):
    assert is_nod(text) is nod


@pytest.mark.parametrize("played, words", [(0, ""), (100, ""), (1400, "We open at ten."), (2800, "We open at ten. We close at eight."), (9000, "We open at ten. We close at eight.")])
async def test_words_are_worked_out_from_the_sound_that_was_played(played, words):
    assert speech.words_played("We open at ten. We close at eight.", played, 2800) == words


async def test_a_word_cut_in_half_was_not_heard():
    text = "We open at ten every day of the week"
    for ms in range(0, 2400, 50):
        kept = speech.words_played(text, ms, 2400)
        assert text.startswith(kept) and (not kept or text[len(kept):][:1] in ("", " ")) and len(kept) <= len(text) * ms / 2400 + 1


# A whole call, with hand-worked sound ------------------------------------------------------------------


class Ears:
    def __init__(self):
        self.said, self.got, self.closed, self.refuse = asyncio.Queue(), b"", False, None

    async def open(self):
        if self.refuse is not None:
            raise SpeechDown(self.refuse)

    async def hear(self, sound):
        self.got += sound

    async def words(self):
        while True:
            if (h := await self.said.get()) is None:
                raise SpeechDown
            yield h

    async def close(self):
        self.closed = True


class Voice:
    """Makes 100 milliseconds of sound for each word."""

    def __init__(self):
        self.out, self.stops, self.closed, self.making = asyncio.Queue(), [], False, False
        self.words = []

    async def open(self):
        pass

    async def tune(self, language, speed):
        self.tuned = (language, round(speed, 2))

    async def say(self, text):
        self.words += text.split()
        self.making = True
        await self.out.put(b"\1\0" * 2400 * len(text.split()))

    async def finish(self):
        await self.out.put(Finished())

    async def stop(self, ms):
        self.stops.append(ms)
        heard, self.words = " ".join(self.words[: ms // 100]), []
        return heard if self.making else None  # like Deepgram, which cannot say once all the sound is made

    async def sounds(self):
        while True:
            if isinstance(s := await self.out.get(), Finished):
                self.words, self.making = [], False
            yield s

    async def close(self):
        self.closed = True


class Browser:
    """The caller's side. The test decides how much of the sound it has played."""

    def __init__(self):
        self.messages, self.sound_ms, self.played, self.answers, self.call = [], 0, None, True, None

    async def send(self, message):
        self.messages.append(message)
        if message["type"] == "speaking":
            self.sound_ms, self.played = 0, None
        if message["type"] == "stop" and self.answers:
            self.call.receive({"type": "stopped", "turn": message["turn"], "ms": self.sound_ms if self.played is None else self.played})

    async def sound(self, sound):
        self.sound_ms += len(sound) // 48

    def of(self, kind):
        return [m for m in self.messages if m["type"] == kind]

    @property
    def lines(self):
        return [(x["who"], x["text"]) for x in self.of("lines")[-1]["lines"]]


async def until(ready, seconds=3):
    async with asyncio.timeout(seconds):
        while not ready():
            await asyncio.sleep(0.002)


class Play:
    def __init__(self, db, settings, clock, salon, script, **pace):
        call = open_call(db, settings, business_id=salon[0], version_id=salon[1], channel="test", now=clock())
        self.db, self.id = db, call["id"]
        self.session = CallSession(db, settings, call, script if hasattr(script, "reply") else ScriptedModel(script), clock, can_transfer=False)
        self.ears, self.voice, self.browser = [], [], Browser()
        self.allowed = True

        def make(kind, into):
            into.append(kind())
            return into[-1]

        self.live = live.LiveCall(self.session, lambda: make(Ears, self.ears), lambda: make(Voice, self.voice), allowed=lambda: self.allowed, refused=lambda status: f"Refused {status}",
                                  pace=live.Pace(**({"look": 0.01, "answer": 0.1} | pace)))
        self.browser.call = self.live
        self.live.attach(self.browser)
        self.task = asyncio.create_task(self.live.run())

    async def turn(self, number):
        """Waits until all the sound of this turn has been sent."""
        await until(lambda: any(m["turn"] == number for m in self.browser.of("spoken")) or self.task.done())

    async def finish(self, number):
        await self.turn(number)
        self.live.receive({"type": "finished", "turn": number})
        await until(lambda: not self.live.speaking)

    def hear(self, text, done=False, sure=0.95):
        self.ears[-1].said.put_nowait(Heard(text, done, sure))

    async def end(self):
        self.live.receive({"type": "end"})
        await asyncio.wait_for(self.task, 3)


@pytest.fixture
async def phone(db, settings, clock, salon):
    made = []

    def start(script=(), **pace):
        made.append(Play(db, settings, clock, salon, script, **pace))
        return made[-1]

    yield start
    for p in made:
        if not p.task.done():
            await p.end()


async def test_a_call_is_greeted_answered_and_ended(phone, db):
    p = phone([["We open at ten."]])
    await p.finish(1)
    p.hear("When are")
    p.hear("When are you open?", done=True)
    await p.finish(2)
    assert p.browser.lines[-2:] == [("caller", "When are you open?"), ("agent", "We open at ten.")]
    assert [m["type"] for m in p.browser.messages[:3]] == ["ready", "lines", "speaking"] and p.browser.of("hearing")[0]["text"] == "When are"
    await p.end()
    ended = p.browser.messages[-1]
    assert ended["type"] == "ended" and ended["why"] == "you" and ended["result"] == "Asked a question. Nothing was saved"
    assert p.ears[0].closed and p.voice[0].closed and db.execute("SELECT ended_at FROM calls").fetchone()[0]


async def test_talking_over_the_agent_stops_it_and_keeps_only_what_was_played(phone):
    p = phone([["We open at ten. We close at eight."], ["Yes, on Sunday too."]])
    await p.finish(1)
    p.hear("When are you open?", done=True)
    await p.turn(2)
    p.browser.played = 400
    p.hear("What about")
    await until(lambda: p.browser.of("stop"))
    await until(lambda: ("agent", "We open at ten.") == p.browser.lines[-1])
    p.hear("What about Sunday?", done=True)
    await p.finish(3)
    assert p.voice[0].stops == [400] and p.browser.lines[-3:] == [("agent", "We open at ten."), ("caller", "What about Sunday?"), ("agent", "Yes, on Sunday too.")]


async def test_the_voice_service_says_which_words_were_heard_while_it_is_still_making_them(phone):
    class Long(ScriptedModel):
        async def reply(self, *_):
            yield "We open at ten. "
            yield "We close "
            await asyncio.sleep(30)

    p = phone(Long([]))
    await p.finish(1)
    p.hear("When are you open?", done=True)
    await until(lambda: p.browser.sound_ms == 400)
    p.browser.played = 200
    p.hear("What about")
    await until(lambda: p.browser.lines[-1] == ("agent", "We open"))


async def test_no_sound_follows_a_stop_until_the_next_reply(phone):
    p = phone([["We open at ten."]])
    await p.turn(1)
    p.hear("Hello there")
    await until(lambda: p.browser.of("stop"))
    before = p.browser.sound_ms
    p.voice[0].out.put_nowait(b"\1\0" * 4800)
    await asyncio.sleep(0.03)
    assert p.browser.sound_ms == before


async def test_a_read_back_cut_short_is_not_saved_by_a_yes(phone, db):
    p = phone([BOOK, ["Sure, which day?"]])
    await p.finish(1)
    p.hear("Haircut Friday at eleven, Riya", done=True)
    await p.turn(2)
    p.browser.played = 500
    p.hear("no wait")
    await until(lambda: p.voice[0].stops)
    p.hear("yes", done=True)
    await p.finish(3)
    assert not db.execute("SELECT 1 FROM appointments").fetchone()


async def test_when_the_browser_does_not_answer_only_what_it_last_reported_counts(phone):
    p = phone([["We open at ten. We close at eight."]])
    await p.finish(1)
    p.hear("When are you open?", done=True)
    await p.turn(2)
    p.browser.answers = False
    p.live.receive({"type": "played", "ms": 200})
    p.hear("What about")
    await until(lambda: p.voice[0].stops)
    assert p.voice[0].stops == [200]


async def test_a_browser_cannot_claim_to_have_played_more_than_it_was_sent(phone):
    p = phone([["We open at ten."]])
    await p.finish(1)
    p.hear("When?", done=True)
    await p.turn(2)
    p.browser.played = 999_999
    p.hear("But what about")
    await until(lambda: p.voice[0].stops)
    assert p.voice[0].stops == [400]


async def test_words_are_worked_out_when_the_voice_cannot_say(phone):
    p = phone([["We open at ten. We close at eight."]])
    await p.finish(1)
    p.hear("When are you open?", done=True)
    await p.turn(2)
    p.browser.played = 0
    p.hear("What about")
    await until(lambda: p.voice[0].stops and p.browser.lines[-1][0] == "caller")
    assert p.browser.lines[-1] == ("caller", "When are you open?")


@pytest.mark.parametrize("words, sure", [("uh-huh", 0.9), ("Okay, right", 0.9), ("the the", 0.2)])
async def test_a_nod_or_a_noise_does_not_stop_the_agent(phone, words, sure):
    p = phone([["We open at ten."]])
    await p.finish(1)
    p.hear("When?", done=True)
    await p.turn(2)
    p.hear(words, sure=sure)
    p.hear(words, done=True, sure=sure)
    await asyncio.sleep(0.05)
    assert not p.browser.of("stop") and p.live.speaking


async def test_a_nod_that_becomes_a_sentence_stops_the_agent(phone):
    p = phone([["We open at ten."]])
    await p.finish(1)
    p.hear("When?", done=True)
    await p.turn(2)
    p.hear("yeah")
    p.hear("yeah but on Sunday")
    await until(lambda: p.browser.of("stop"))


async def test_the_agents_own_voice_from_the_speakers_does_not_stop_it(phone):
    p = phone([["We open at ten in the morning every day."]])
    await p.finish(1)
    p.hear("When?", done=True)
    await p.turn(2)
    p.hear("at ten")
    p.hear("at ten in the morning")
    p.hear("at ten in the morning every", done=True)
    await asyncio.sleep(0.05)
    assert not p.browser.of("stop")


async def test_a_yes_as_the_question_ends_is_the_answer_but_a_yes_long_before_is_not(phone, db):
    p = phone([BOOK, BOOK], nod=0.2)
    await p.finish(1)
    p.hear("Haircut Friday at eleven, Riya", done=True)
    await p.turn(2)
    p.hear("yes", done=True)
    await asyncio.sleep(0.3)
    await p.finish(2)
    await asyncio.sleep(0.05)
    assert not db.execute("SELECT 1 FROM appointments").fetchone() and not p.browser.of("stop")
    p.hear("Friday at eleven", done=True)
    await p.turn(3)
    p.hear("yes", done=True)
    await asyncio.sleep(0.03)
    p.live.receive({"type": "finished", "turn": 3})
    await until(lambda: db.execute("SELECT 1 FROM appointments").fetchone())


async def test_going_on_while_the_ai_thinks_starts_again_with_both_lines(phone):
    class Slow(ScriptedModel):
        async def reply(self, system, items, tools):
            self.seen = [i.text for i in items if type(i).__name__ == "Caller"]
            if len(self.seen) == 1:
                await asyncio.sleep(30)
            yield "Sure."

    model = Slow([])
    p = phone(model)
    await p.finish(1)
    p.hear("I'd like a haircut", done=True)
    await until(lambda: getattr(model, "seen", None))
    p.hear("on Friday")
    p.hear("on Friday please", done=True)
    await p.finish(3)
    assert model.seen == ["I'd like a haircut", "on Friday please"] and not p.browser.of("stop")


async def test_keys_work_and_only_zero_stops_the_agent(phone, db):
    p = phone([BOOK])
    await p.finish(1)
    p.hear("Haircut Friday at eleven, Riya", done=True)
    await p.turn(2)
    p.live.receive({"type": "press", "digit": "5"})
    await asyncio.sleep(0.03)
    assert not p.browser.of("stop")
    p.live.receive({"type": "press", "digit": "1"})
    p.live.receive({"type": "finished", "turn": 2})
    await until(lambda: db.execute("SELECT 1 FROM appointments").fetchone())
    await p.turn(3)
    p.live.receive({"type": "press", "digit": "0"})
    await until(lambda: p.browser.of("stop"))
    await p.finish(4)
    assert "take a message" in p.browser.lines[-1][1]


async def test_silence_is_asked_about_once_and_then_the_call_ends(phone):
    p = phone(quiet=0.05)
    await p.finish(1)
    await p.finish(2)
    assert p.browser.lines[-1] == ("agent", "Are you still there?")
    await p.turn(3)
    p.live.receive({"type": "finished", "turn": 3})
    await asyncio.wait_for(p.task, 2)
    assert p.browser.messages[-1]["why"] == "agent"


async def test_a_muted_caller_is_not_asked_whether_they_are_there(phone):
    p = phone(quiet=0.05)
    p.live.receive({"type": "mute", "on": True})
    await p.finish(1)
    await asyncio.sleep(0.15)
    assert p.live.turn == 1


async def test_suspending_the_business_ends_the_call_at_once(phone, db):
    p = phone([["We open at ten."]])
    await p.finish(1)
    p.hear("When?", done=True)
    await p.turn(2)
    db.execute("UPDATE businesses SET status = 'suspended'")
    await asyncio.wait_for(p.task, 1)
    ended = p.browser.messages[-1]
    assert ended["why"] == "stopped" and p.browser.of("stop") and p.voice[0].closed and p.ears[0].closed


@pytest.mark.parametrize("how", ["end", "suspended"])
async def test_however_a_call_ends_only_words_that_were_heard_are_kept_and_nobody_waits(phone, db, how):
    p = phone([["We open at ten. We close at eight."]], answer=5)
    await p.finish(1)
    p.hear("When are you open?", done=True)
    await p.turn(2)
    p.browser.answers = False
    p.live.receive({"type": "played", "ms": 400})
    if how == "end":
        p.live.receive({"type": "end"})
    else:
        db.execute("UPDATE businesses SET status = 'suspended'")
    await asyncio.wait_for(p.task, 1)
    kept = db.execute("SELECT lines FROM transcripts").fetchone()[0]
    assert '["agent", "We open at ten."]' in kept and "eight" not in kept and not p.voice[0].stops


async def test_signing_out_ends_the_call(phone):
    p = phone()
    await p.turn(1)
    p.allowed = False
    await asyncio.wait_for(p.task, 1)
    assert p.browser.messages[-1]["why"] == "stopped"


async def test_a_long_call_is_warned_and_then_ended(phone, settings):
    settings.max_call_minutes = 0.4 / 60
    p = phone(warn=0.3, goodbye=0.3)
    await p.finish(1)
    await p.finish(2)
    assert "half a minute" in p.browser.lines[-1][1]
    await asyncio.wait_for(p.task, 2)
    assert p.browser.messages[-1]["why"] == "time" and "I have to end the call here" in p.browser.of("say")[-1]["text"]


async def test_a_lost_connection_waits_then_goes_on_in_the_same_call(phone):
    p = phone([["We open at ten. We close at eight."], ["Sunday too."]])
    await p.finish(1)
    p.hear("When are you open?", done=True)
    await p.turn(2)
    p.live.receive({"type": "played", "ms": 400})
    p.live.detach(p.browser)
    await until(lambda: p.ears[0].closed and p.voice[0].closed)
    assert not p.task.done()
    again = Browser()
    again.call, p.browser = p.live, again
    p.live.attach(again)
    await p.finish(3)
    assert p.browser.lines[-2:] == [("agent", "We open at ten."), ("agent", "Sorry, we got cut off for a moment. What were you saying?")]
    p.hear("What about Sunday?", done=True)
    await p.finish(4)
    assert len(p.ears) == 2


async def test_a_caller_who_does_not_come_back_is_let_go(phone, db):
    p = phone(back=0.05)
    await p.finish(1)
    p.live.detach(p.browser)
    await asyncio.wait_for(p.task, 1)
    assert db.execute("SELECT ended_at FROM calls").fetchone()[0]


@pytest.mark.parametrize("break_it", [lambda p: p.ears[0].said.put_nowait(None)])
async def test_a_speech_service_that_drops_ends_the_call_with_a_reason_and_is_not_tried_again(phone, break_it):
    p = phone()
    await p.finish(1)
    break_it(p)
    await asyncio.wait_for(p.task, 1)
    assert p.browser.messages[-1]["why"] == "speech" and p.browser.messages[-1]["text"] == "Refused 0" and len(p.ears) == len(p.voice) == 1


async def test_the_reason_the_ai_stopped_is_shown(phone):
    from app.free import NothingLeft

    class Empty(ScriptedModel):
        async def reply(self, *_):
            raise NothingLeft("The free AI is busy. Try again in a minute.")
            yield

    p = phone(Empty([]))
    await p.finish(1)
    p.hear("Hi", done=True)
    await p.finish(2)
    assert [n["text"] for n in p.browser.of("notice")] == ["The free AI is busy. Try again in a minute."]


async def test_credit_is_counted_for_every_sound_heard_and_word_said(phone, db):
    p = phone()
    await p.finish(1)
    await p.live.hear(bytes(32_000 * 3))
    await p.end()
    use = {r["kind"]: r["amount"] for r in db.execute("SELECT kind, amount FROM daily_use")}
    said = "".join(m["text"] + " " for m in p.browser.of("say"))
    assert use["listen_seconds"] == 3 and use["voice_characters"] == len(said)
    assert db.execute("SELECT speech_micros FROM usage").fetchone()[0] == use["speech_micros"] > 0


async def test_private_digits_never_reach_the_captions_or_the_record(phone, db):
    p = phone([["Sorry, please don't share that."]])
    await p.finish(1)
    p.hear("my otp is four")
    p.hear("my otp is four seven one two")
    p.hear("My OTP is four seven one two.", done=True)
    await p.finish(2)
    await p.end()
    everything = str(p.browser.messages) + str([tuple(r) for r in db.execute("SELECT lines FROM transcripts")])
    assert "seven" not in everything and "471" not in everything


async def test_a_name_heard_in_capitals_is_not_kept_that_way(phone):
    p = phone([["Thanks, Ria."]])
    await p.finish(1)
    p.hear("It's RIA.", done=True)
    await p.turn(2)
    assert ("caller", "It's Ria.") in p.browser.lines


# The caller's language and speed -------------------------------------------------------------------------

def test_the_agent_follows_how_fast_the_caller_talks(monkeypatch):
    now = [100.0]
    monkeypatch.setattr(live.time, "monotonic", lambda: now[0])
    def speed(words_a_second):
        call = live.LiveCall.__new__(live.LiveCall)
        call._first, call._newest, call._speed = None, (0.0, 0), 1.0
        for _ in range(3):
            said = "one two three four five six seven eight nine ten".split()
            for n in range(1, 11):
                now[0] += 1 / words_a_second
                call._match(Heard(" ".join(said[:n])))
            now[0] += 2  # the quiet at the end does not count
            call._match(Heard(" ".join(said), done=True))
        return call._speed
    assert speed(4) > 1.15 and 0.95 < speed(2.6) < 1.05 and speed(1.5) < 0.88
