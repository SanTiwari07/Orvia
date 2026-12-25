"""The AI may begin on an answer while the caller is finishing. Nothing is said, saved or written down until they really have."""
import asyncio

import pytest

from app import free, live
from app.model import Down, ScriptedModel, Tool
from app.speech import Heard

from .test_free import budget, demo, on_free  # noqa: F401
from .test_stopping import BOOK, READ_BACK, phone, until  # noqa: F401

pytestmark = pytest.mark.anyio


class Early(ScriptedModel):
    """An AI with requests to spare."""

    room = True

    def has_room(self):
        return self.room


@pytest.fixture
def early(ring):
    def start(script, **more):
        call = ring((), **more)
        call.talk.model = Early(script)
        return call
    return start


async def settle():
    for _ in range(5):
        await asyncio.sleep(0)


async def test_the_answer_is_already_there_when_the_caller_finishes(early):
    call = early([["We open at ten."]])
    before = list(call.talk.transcript), list(call.talk.items)
    call.talk.expect("When are you open")
    await settle()
    assert len(call.talk.model.seen) == 1 and (call.talk.transcript, call.talk.items) == before
    assert await call.say("When are you open?") == "We open at ten."  # the question mark came later, but the words are the same
    assert len(call.talk.model.seen) == 1 and call.talk.transcript[-2:] == [("caller", "When are you open?"), ("agent", "We open at ten.")]


async def test_when_the_caller_goes_on_the_early_answer_is_never_said(early):
    call = early([["Which day?"], ["Friday at eleven it is."]])
    call.talk.expect("I'd like a haircut")
    await settle()
    assert await call.say("I'd like a haircut on Friday at eleven") == "Friday at eleven it is."
    assert "Which day" not in str(call.talk.transcript) + str(call.talk.items)


async def test_a_newer_guess_replaces_an_older_one_and_the_same_words_are_asked_once(early):
    call = early([["One."], ["Two."]])
    for words in ("A haircut", "a haircut.", "A haircut, please", "a haircut please?"):
        call.talk.expect(words)
        await settle()
    assert len(call.talk.model.seen) == 2
    assert await call.say("A haircut, please.") == "Two."


async def test_a_yes_saves_nothing_until_the_caller_has_finished(early, db):
    call = early([BOOK, ["Which day?"]])
    await call.say("Haircut Friday at eleven, Riya")
    call.talk.expect("Yes")
    await settle()
    assert len(call.talk.model.seen) == 1 and call.talk.gate.pending  # code answers a yes, so the AI has nothing to begin on
    assert db.execute("SELECT count(*) FROM appointments").fetchone()[0] == 0
    await call.say("Yes, but make it Saturday")
    assert db.execute("SELECT count(*) FROM appointments").fetchone()[0] == 0


async def test_a_correction_gets_a_head_start_too(early):
    call = early([[Tool("book_appointment", {"service": "haircut", "day": "tuesday", "time": "16:00", "name": "Riya"})], BOOK])
    await call.say("Haircut Tuesday at four, Riya")
    call.talk.expect("No, sorry, Friday at eleven")
    await settle()
    assert call.talk.gate.pending  # still waiting: the caller may not have finished
    assert await call.say("No, sorry, Friday at eleven.") == READ_BACK and len(call.talk.model.seen) == 2


@pytest.mark.parametrize("words", ["my code is four seven one two", "4111 1111 1111 1111", "nine eight seven six five", "Can I speak to a person?", "", "  "])
async def test_private_numbers_and_requests_for_a_person_are_never_sent_early(early, words):
    call = early([])
    call.talk.expect(words)
    await settle()
    assert call.talk.model.seen == []


async def test_nothing_begins_early_for_a_suspended_business_or_an_ended_call(early, db):
    call = early([])
    db.execute("UPDATE businesses SET status = 'suspended'")
    call.talk.expect("When are you open?")
    db.execute("UPDATE businesses SET status = 'approved'")
    call.talk.ended = True
    call.talk.expect("When are you open?")
    await settle()
    assert call.talk.model.seen == []


async def test_only_an_ai_with_requests_to_spare_gets_a_head_start(early, ring):
    call = early([["Hello."]])
    call.talk.model.room = False
    call.talk.expect("When are you open?")
    paid = ring([["Hello."]])  # an AI that does not say so, such as a paid one
    paid.talk.expect("When are you open?")
    await settle()
    assert call.talk.model.seen == paid.talk.model.seen == []


async def test_when_the_early_request_fails_the_caller_hears_the_usual_help(early):
    call = early([Down()])
    call.talk.expect("When are you open?")
    await settle()
    assert "once more" in await call.say("When are you open?") and len(call.talk.model.seen) == 1


async def test_there_is_room_only_well_below_the_free_limits(budget, db, clock):  # noqa: F811
    for _ in range(5):
        assert budget.has_room()
        await budget.take()
    assert not budget.has_room()
    clock.forward(minutes=2)
    assert budget.has_room()
    db.executemany("INSERT INTO ai_requests (at) VALUES (?)", [(clock().astimezone(free.PACIFIC).isoformat(),)] * 25)
    clock.forward(minutes=2)
    assert not budget.has_room()


async def test_in_a_live_call_the_early_sign_starts_the_ai_and_the_end_starts_the_voice(phone):  # noqa: F811
    model = Early([["We open at ten."]])
    p = phone(model)
    await p.finish(1)
    p.ears[-1].said.put_nowait(Heard("When are you open", likely=True))
    await until(lambda: model.seen)
    await asyncio.sleep(0.05)
    assert p.live.turn == 1 and p.browser.lines[-1][0] == "agent"
    p.hear("When are you open?", done=True)
    await p.finish(2)
    assert p.browser.lines[-1] == ("agent", "We open at ten.") and len(model.seen) == 1


async def test_the_agents_own_voice_and_noise_never_start_the_ai(phone):  # noqa: F811
    model = Early([])
    p = phone(model)
    await p.turn(1)  # the greeting is still playing
    for heard in (Heard("this is Maya the AI assistant", likely=True), Heard("uh-huh", likely=True), Heard("tschk", sure=live.SURE - 0.1, likely=True)):
        p.ears[-1].said.put_nowait(heard)
    await asyncio.sleep(0.05)
    assert model.seen == []


async def test_an_early_answer_does_not_outlive_the_call(phone):  # noqa: F811
    stopped = []

    class Slow(Early):
        async def reply(self, *_):
            self.seen.append(1)
            try:
                await asyncio.sleep(30)
                yield ""
            finally:
                stopped.append(True)

    model = Slow([])
    p = phone(model)
    await p.finish(1)
    p.ears[-1].said.put_nowait(Heard("When are you open", likely=True))
    await until(lambda: model.seen)
    await p.end()
    await settle()
    assert stopped == [True]


async def test_the_head_start_also_works_when_the_language_changes(early):
    call = early([["हाँ, दस बजे से।"], ["Sure."], ["ठीक है।"]])
    call.talk.expect("क्या आप कल खुले हैं")
    await settle()
    assert call.talk.ctx.lang == "en"  # nothing is decided yet
    assert await call.say("क्या आप कल खुले हैं?") == "हाँ, दस बजे से।" and len(call.talk.model.seen) == 1
    call.talk.expect("Can we speak English")
    await settle()
    assert await call.say("अच्छा, कल आता हूँ") == "ठीक है।"  # they said something else in the end
