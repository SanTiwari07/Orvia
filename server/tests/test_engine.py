"""Whole conversations. The AI is scripted, sometimes badly behaved. The engine, gate and database are real."""
import pytest

from app import accounts, engine
from app.model import Down, Tool

from .conftest import confirmed, salon_content

pytestmark = pytest.mark.anyio
BOOK = {"service": "haircut", "day": "tuesday", "time": "11:00", "name": "Riya"}
FRIDAY = BOOK | {"day": "friday"}


def booked(db):
    return [(r["service"], r["starts_at"], r["name"]) for r in db.execute("SELECT * FROM appointments WHERE status = 'booked'")]


def kinds(call):
    return [type(e).__name__ for e in call.events]


async def test_tuesday_no_friday_saves_one_correct_booking(ring, db):
    call = ring([["Sure.", Tool("book_appointment", BOOK)], ["No problem.", Tool("book_appointment", FRIDAY)]])
    assert await call.greet() == "Hi, this is Maya, the AI assistant at Glow Hair Salon. How can I help?"
    assert "Tuesday the twenty-ninth of December" in await call.say("Hi, it's Riya. Can I get a haircut on Tuesday at eleven?")
    assert "Friday the first of January" in await call.say("Tuesday. No, wait, Friday.")
    assert booked(db) == []  # nothing is saved before a yes
    assert await call.say("Yes please") == "You're booked: a haircut on Friday at eleven, for Riya. Anything else?"
    assert booked(db) == [("Haircut", "2027-01-01T05:30:00+00:00", "Riya")]


async def test_saying_yes_twice_saves_once(ring, db):
    call = ring([[Tool("book_appointment", FRIDAY)], [Tool("book_appointment", FRIDAY)]])
    await call.say("Haircut on Friday at eleven, it's Riya")
    await call.say("yes")
    assert await call.say("yes") == "That's already booked: a haircut on Friday at eleven, for Riya."
    assert len(booked(db)) == 1


async def test_cutting_in_during_the_read_back_cancels_it(ring, db):
    call = ring([[Tool("book_appointment", BOOK)], ["Sure, what day?"]])
    await call.say("Haircut on Tuesday at eleven for Riya")
    call.talk.interrupted("That's a haircut on Tuesday")
    assert await call.say("yes") == "Sure, what day?"  # this yes was not to the whole read-back
    assert booked(db) == []


async def test_a_yes_that_overlaps_only_the_closing_question_still_counts(ring, db):
    call = ring([[Tool("book_appointment", FRIDAY)]])
    await call.say("Haircut on Friday at eleven for Riya")
    call.talk.interrupted("That's a haircut on Friday the first of January, at eleven in the morning, for Riya. Shall")
    await call.say("yes")
    assert len(booked(db)) == 1


async def test_after_an_interruption_the_ai_only_remembers_what_was_heard(ring):
    call = ring([["We open at ten. We close at eight. Parking is round the back."], ["OK."]])
    await call.say("When are you open?")
    call.talk.interrupted("We open at ten. We close")
    await call.say("And Mondays?")
    said = [i.text for i in call.talk.model.seen[-1] if isinstance(i, engine.Agent)]
    assert said == ["We open at ten. We close"]


async def test_a_question_in_the_middle_is_answered_then_the_booking_returns(ring, db):  # problem 13
    call = ring([[Tool("book_appointment", FRIDAY)], ["It's four hundred rupees.", Tool("book_appointment", FRIDAY)]])
    await call.say("Haircut on Friday at eleven for Riya")
    reply = await call.say("How much is it?")
    assert reply == "It's four hundred rupees. That's a haircut on Friday the first of January, at eleven in the morning, for Riya. Shall I book it?"
    await call.say("yes")
    assert len(booked(db)) == 1


async def test_a_mumble_after_the_read_back_repeats_it_and_offers_the_keypad(ring, db):
    call = ring([[Tool("book_appointment", FRIDAY)]])
    await call.say("Haircut on Friday at eleven for Riya")
    reply = await call.say("uh-huh")
    assert reply.startswith("Sorry, I want to get this right.") and "Friday the first of January" in reply and "press 1" in reply
    await call.press("1")
    assert len(booked(db)) == 1


async def test_a_closed_day_is_explained_first(ring):  # problem 4
    call = ring([["Let me see.", Tool("check_times", {"service": "haircut", "day": "monday"})], ["Tuesday at ten is free."]])
    assert (await call.say("Anything on Monday?")).startswith("Let me see. We're closed on Mondays.")


async def test_a_person_is_only_promised_when_one_can_answer(ring, db, salon):  # problem 5
    call = ring([])
    reply = await call.say("Can I talk to a real person?")
    assert reply == "I can't put you through right now, but I can take a message and pass it on. What's your name, and what's it about?"
    assert kinds(call) == ["Say"]
    accounts.set_contact(db, salon[0], "Asha", "+919876543210")
    confirmed(db, salon[0], "+919876543210")
    call = ring([])
    assert await call.say("Can I talk to a real person?") == "Of course. I'll put you through to Asha now."
    assert call.events[-1] == engine.Transfer("+919876543210", "Asha", "The caller asked for a person.")


async def test_an_angry_caller_is_handed_over(ring, db, salon):  # problem 14
    accounts.set_contact(db, salon[0], "Asha", "+919876543210")
    confirmed(db, salon[0], "+919876543210")
    call = ring([["Shall we look at Friday?"]])
    assert await call.say("This is ridiculous, I've been waiting all week!") == "I'm sorry about that. I'll put you through to Asha now."
    assert kinds(call)[-1] == "Transfer"


async def test_nobody_answers_the_transfer_so_the_agent_takes_a_message(ring, db, salon):
    accounts.set_contact(db, salon[0], "Asha", "+919876543210")
    confirmed(db, salon[0], "+919876543210")
    call = ring([[Tool("take_message", {"name": "Riya", "about": "a colour appointment"})]])
    await call.say("Put me through to the owner")
    assert "Asha didn't pick up" in await call._play(call.talk.transfer_failed())
    await call.say("It's Riya, about a colour appointment")
    assert await call.say("yes") == "Thanks, Riya. I've passed that on. Anything else?"
    assert db.execute("SELECT wants FROM follow_ups").fetchone()[0] == "a colour appointment"


async def test_a_preview_call_cannot_transfer_so_it_takes_a_message(ring, db, salon):
    accounts.set_contact(db, salon[0], "Asha", "+919876543210")
    confirmed(db, salon[0], "+919876543210")
    call = ring([], can_transfer=False)
    assert "take a message" in await call.say("Can I talk to a real person?")


async def test_an_ai_that_claims_a_booking_is_stopped(ring, db):
    call = ring([["Great, you're all booked for Friday!"]])
    assert await call.say("Friday please") == "Nothing is booked yet."


async def test_an_ai_that_promises_a_transfer_triggers_the_real_one(ring):  # problem 5
    call = ring([["Sure, I'll transfer you to the manager now. They'll sort it out."]])
    reply = await call.say("My stylist was late")
    assert reply == "I can't put you through right now, but I can take a message and pass it on. What's your name, and what's it about?"


@pytest.mark.parametrize("invented", ["A colour is ₹1,200.", "That's about 1200 rupees.", "It costs twelve hundred rupees.", "Colour starts at one thousand two hundred rupees."])
async def test_an_ai_that_invents_a_price_is_stopped(ring, invented):
    call = ring([[invented]])
    assert await call.say("How much is a colour?") == "I don't have a price for that, and I don't want to guess. I can take a message if that helps."


@pytest.mark.parametrize("known", ["A haircut is ₹400.", "It's four hundred rupees.", "That's eight hundred rupees for two."])
async def test_a_real_price_is_said(ring, known):
    assert await ring([[known]]).say("How much is a haircut?") == known


async def test_a_blocked_action_is_refused_and_the_call_goes_on(ring, db):
    call = ring([[Tool("refund_order", {"order": "1042"})], ["I can't do refunds, sorry."]])
    assert await call.say("I want a refund") == "I can't do refunds, sorry."
    assert db.execute("SELECT action, decision FROM actions").fetchone()[:] == ("refund_order", "blocked")


async def test_when_the_ai_is_down_the_message_is_taken_word_for_word(ring, db):
    call = ring([Down()])
    assert "having trouble" in await call.say("Hello?")
    await call.say("It's Riya on 98123 45678, please call me about Friday")
    assert db.execute("SELECT wants FROM follow_ups").fetchone()[0] == "It's Riya on 98123 45678, please call me about Friday"
    assert kinds(call)[-1] == "HangUp"


async def test_an_ai_that_keeps_asking_for_tools_cannot_loop_forever(ring):
    call = ring([[Tool("check_times", {"service": "haircut", "day": "friday"})]] * 20)
    assert "take a message" in await call.say("Friday?")


async def test_silence_gets_one_prompt_then_a_polite_goodbye(ring):
    call = ring([])
    assert await call.quiet() == "Are you still there?"
    assert "Goodbye" in await call.quiet()
    assert kinds(call)[-1] == "HangUp"


async def test_the_longest_call_ends_with_a_warning_then_a_message(ring):
    call = ring([])
    assert "about half a minute" in await call._play(call.talk.time_warning())
    assert "Goodbye" in await call._play(call.talk.time_up())
    assert call.talk.ended and await call.say("hello?") == ""


async def test_the_ai_is_told_the_rules_the_facts_and_the_limits(ring):
    call = ring([["Hi."]])
    await call.say("hello")
    system = call.talk.model.systems[-1]
    for needed in ("Never offer discounts", "closed on Mondays", "Haircut", "400", "Monday 28 December 2026", "Take haircut bookings"):
        assert needed in system
    assert {"book_appointment", "check_times", "take_message", "hand_over", "end_call"} <= set(call.talk.model.tools[-1])
    assert "look_up_order" not in call.talk.model.tools[-1]


async def test_the_caller_can_say_goodbye(ring):
    call = ring([["Thanks for calling, bye!", Tool("end_call", {})]])
    assert await call.say("That's all, thanks") == "Thanks for calling, bye!"
    assert kinds(call)[-1] == "HangUp"


async def test_a_greeting_always_says_it_is_an_ai(ring):
    call = ring([], content=salon_content(greeting="Thanks for calling Glow, this is Maya. How can I help?"))
    assert await call.greet() == "Thanks for calling Glow, this is Maya, the AI assistant. How can I help?"
