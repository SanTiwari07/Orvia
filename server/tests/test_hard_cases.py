"""Mistakes found by reading the code with a suspicious eye. Each one failed before it was fixed."""
import time

import pytest

from app import calls, guard, jobs, limits, listening
from app.engine import Conversation
from app.model import Tokens, Tool

pytestmark = pytest.mark.anyio
ask = lambda day, at: Tool("book_appointment", {"service": "haircut", "day": day, "time": at, "name": "Riya"})


async def test_two_requests_in_one_breath_never_confirm_the_one_that_was_not_read_back(ring, db):
    call = ring([[ask("tuesday", "16:00"), ask("friday", "11:00")]])
    said = await call.say("Tuesday at four, or Friday at eleven, for Riya")
    assert "Tuesday" in said and "Friday" not in said
    await call.say("yes")
    booked = db.execute("SELECT starts_at FROM appointments").fetchall()
    assert [call.session.gate.ctx.local(b["starts_at"]).strftime("%A") for b in booked] == ["Tuesday"]


async def test_an_interrupted_reply_is_still_paid_for(ring, db, clock):
    call = ring([[Tokens(fresh=2000), "We're open from ten. ", "And we close at eight. ", Tokens(out=20)]])
    call.session.model.name = "gemini-3.5-flash-lite"
    turn = call.talk.hear("When are you open?")
    assert (await anext(turn)).text == "We're open from ten."
    await turn.aclose()  # the caller cuts in, so the rest is never asked for
    assert call.session.ai_micros >= 600
    assert limits.used(db, "ai_micros", clock()) == call.session.ai_micros


async def test_calls_in_progress_count_towards_the_demo_minutes(ring, settings, clock):
    settings.daily_demo_minutes = 6
    first, _ = ring([], audience="demo", visitor="v1"), ring([], audience="demo", visitor="v2")
    with pytest.raises(limits.LimitReached):  # two calls of three minutes could already use all six
        ring([], audience="demo", visitor="v3")
    first.session.finish()
    ring([], audience="demo", visitor="v3")


async def test_a_call_lost_in_a_crash_does_not_block_the_demo_all_day(ring, settings, clock):
    settings.daily_demo_minutes = 3
    ring([], audience="demo", visitor="v1")
    clock.forward(minutes=5)
    ring([], audience="demo", visitor="v2")


@pytest.mark.parametrize("read", [Conversation.is_mumble, listening.wants_person, listening.sounds_angry, lambda t: listening.is_clear_yes(t, "a haircut"), jobs.read_job, guard.amounts,
                                  lambda t: guard.check(t, [], {400}), guard.promises_transfer])
@pytest.mark.parametrize("text", ["m" * 4000 + "x", "hm " * 1300 + "x", "a" + " " * 4000 + "x", "a " * 2000, "one " * 1000, "I'll " * 800, "9" * 4000, "no " * 1300, "is " * 1300, "monday " * 550, "10 am " * 660],
                         ids=lambda t: t[:6].strip())
async def test_strange_text_never_freezes_a_call(read, text):
    start = time.process_time()
    read(text)
    assert time.process_time() - start < 0.5


async def test_work_that_is_passed_on_gives_no_permission():
    job = jobs.read_job("Answer questions about prices. Pass complaints to the manager.")
    assert job.actions == [] and [(h.when, h.to) for h in job.handover] == [("angry", "manager")]
    assert [(h.when, h.to) for h in jobs.read_job("Send bridal questions to me.").handover] == [("the call is about bridal questions", "owner")]


@pytest.mark.parametrize("sound, mumble", [("mmmmmmm", True), ("Uh-huh.", True), ("hm, what?", True), ("say that again", True), ("...", True), ("mmm yes", False), ("maximum", False), ("Friday", False)])
async def test_which_sounds_are_mumbles(sound, mumble):
    assert Conversation.is_mumble(sound) is mumble
