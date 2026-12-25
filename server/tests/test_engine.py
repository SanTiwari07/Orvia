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


@pytest.mark.parametrize("known, said", [("A haircut is ₹400.", "A haircut is four hundred rupees."), *[(x, x) for x in ("It's four hundred rupees.", "That's eight hundred rupees for two.")]])
async def test_a_real_price_is_said(ring, known, said):
    assert await ring([[known]]).say("How much is a haircut?") == said


async def test_a_blocked_action_is_refused_and_the_call_goes_on(ring, db):
    call = ring([[Tool("refund_order", {"order": "1042"})], ["I can't do refunds, sorry."]])
    assert await call.say("I want a refund") == "I can't do refunds, sorry."
    assert db.execute("SELECT action, decision FROM actions").fetchone()[:] == ("refund_order", "blocked")


async def test_when_the_ai_is_down_the_message_is_taken_word_for_word(ring, db):
    call = ring([Down(), Down()])
    await call.say("Hello?")
    assert "having trouble" in await call.say("Hello?")
    await call.say("It's Riya on 98123 45678, please call me about Friday")
    assert db.execute("SELECT wants FROM follow_ups").fetchone()[0].endswith("It's Riya on 98123 45678, please call me about Friday")
    assert kinds(call)[-1] == "HangUp"


async def test_one_failure_of_the_ai_does_not_end_the_conversation(ring, db):
    """The free AI sometimes refuses one request. We never ask it again by ourselves: the caller says it once more, and the call goes on."""
    call = ring([Down(), [Tool("book_appointment", FRIDAY)]])
    assert await call.say("Haircut on Friday at eleven, it's Riya") == "Sorry, could you say that once more?"
    assert len(call.talk.model.seen) == 1
    assert "Shall I book it?" in await call.say("A haircut, Friday at eleven, for Riya")


async def test_a_word_for_word_message_keeps_what_they_already_told_us(ring, db):  # a real call once passed on only "Fine, bye."
    call = ring([["What's your name?"], ["And your number?"], Down(), Down()])
    for said in ("My colour washed out after two days", "Daniel Shah", "98765 43210", "98765 43210"):
        await call.say(said)
    assert await call.say("Fine, bye.") == "Thank you. I've passed that on. Goodbye."
    wants = db.execute("SELECT wants FROM follow_ups").fetchone()[0]
    assert wants == "My colour washed out after two days. Daniel Shah. 98765 43210. Fine, bye."


# What is missing is asked for by code, without asking the AI again. That saves the caller a second or two.

@pytest.mark.parametrize("given, asks", [
    ({"service": "haircut", "day": "friday", "time": "11:00"}, "What name shall I put it under?"),
    ({"service": "haircut", "day": "friday", "time": "11:00", "name": "Caller"}, "What name shall I put it under?"),
    ({"service": "haircut", "day": "friday", "name": "Riya"}, "What time would suit you?"),
    ({"service": "haircut", "time": "11:00"}, "Which day would you like?"),
    ({"service": "haircut"}, "Which day would you like?"),  # one question at a time
])
async def test_one_missing_detail_is_asked_for_at_once(ring, db, given, asks):
    call = ring([["Sure.", Tool("book_appointment", given)], [Tool("book_appointment", FRIDAY)]])
    assert await call.say("I'd like a haircut") == f"Sure. {asks}"
    assert len(call.talk.model.seen) == 1
    await call.say("Friday at eleven for Riya")
    used = next(i for i in call.talk.model.seen[-1] if isinstance(i, engine.Used))
    assert "just been asked" in used.answers[0]


async def test_the_same_question_is_not_asked_twice_in_one_breath(ring):
    call = ring([["Sure. What's your name?", Tool("book_appointment", {"service": "haircut", "day": "friday", "time": "11:00"})]])
    assert await call.say("Haircut on Friday at eleven") == "Sure. What's your name?"


async def test_a_detail_that_needs_thought_still_goes_to_the_ai(ring):
    call = ring([[Tool("book_appointment", BOOK | {"service": "beard trim"})], ["We do haircuts and colours. Which one would you like?"]])
    assert await call.say("A beard trim on Tuesday at eleven, it's Riya") == "We do haircuts and colours. Which one would you like?"


async def test_a_message_without_a_number_asks_for_one(ring, db):
    call = ring([[Tool("take_message", {"name": "Riya", "about": "a colour"})], [Tool("take_message", {"name": "Riya", "about": "a colour", "phone": "nine eight seven six five, four three two one zero"})],
                 ], caller=None)
    assert await call.say("Tell them Riya called about a colour") == "What's the best number to reach you on?"
    assert "the number is 9 8 7 6 5, 4 3 2 1 0. Shall I pass that on?" in await call.say("Nine eight seven six five, four three two one zero")
    call = ring([[Tool("take_message", {"name": "Riya", "about": "a colour", "phone": "9876"})]], caller=None)
    assert await call.say("Riya, 9876") == "Sorry, I didn't get the whole number. Could you say it once more?"


async def test_an_upset_caller_does_not_hear_the_same_sentence_twice(ring):
    call = ring([[Tool("hand_over", {"why": "upset"})]], can_transfer=False)
    first = await call.say("This is the third time I've called, and nobody ever rings me back. It's not good enough.")
    assert first.startswith("I'm sorry about that. I can't put you through right now")
    second = await call.say("I don't want to talk to a machine. Get me the manager.")
    assert second != first and "sorry" in second and "your name" in second and second.count("?") == 1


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


async def test_a_real_look_up_is_never_silent(ring):
    look = [Tool("check_times", {"service": "haircut", "day": "friday"})]
    call = ring([look, ["I have ten or three."], look, ["Half past six is free."], ["Sure.", *look], ["Seven, then."]])
    first, second, third = [await call.say(x) for x in ("What's free on Friday?", "Anything later?", "And after that?")]
    assert first.endswith(" I have ten or three.") and "check" in first.lower() or "look" in first.lower()
    assert first.split(".")[0] != second.split(".")[0]  # not the same words every time
    assert third == "Sure. Seven, then."  # it had already said something


async def test_let_me_check_is_only_said_when_something_is_looked_up(ring):
    call = ring([[Tool("check_times", {"service": "haircut", "day": "monday"})], ["Tuesday is free."], [Tool("book_appointment", {"service": "haircut", "day": "friday", "time": "11:00", "name": "Riya"})]])
    assert (await call.say("Anything on Monday?")) == "We're closed on Mondays. Tuesday is free."
    assert (await call.say("Friday at eleven, Riya")).startswith("That's a haircut")


async def test_the_ai_may_write_figures_but_the_caller_never_hears_them(ring):
    call = ring([["A haircut is ₹400. We open at 10:30 AM."]])
    assert await call.say("How much is a haircut?") == "A haircut is four hundred rupees. We open at half past ten in the morning."
    assert call.talk.transcript[-1][1] == call.heard[-1]


async def test_a_made_up_price_in_lakh_is_still_caught(ring):
    call = ring([["That's two lakh rupees."], ["That's ₹2,00,000."], ["It's one crore rupees."]])
    for _ in range(3):
        assert "don't want to guess" in await call.say("How much is it?")


async def test_a_plain_goodbye_needs_no_ai(ring):  # it cost an AI request and a second of waiting on every call
    call = ring([["We open at ten."]])
    await call.say("When do you open?")
    assert (await call.say("Thanks. Bye.")).endswith("Goodbye.")
    assert kinds(call)[-1] == "HangUp" and call.talk.ended and len(call.talk.model.seen) == 1


async def test_after_a_booking_thats_all_ends_the_call(ring, db):
    call = ring([[Tool("book_appointment", BOOK)]])
    await call.say("A haircut on Friday at eleven, for Riya")
    assert (await call.say("Yes")).endswith("Anything else?")
    assert await call.say("No, that's all, thank you") == "Thank you for calling. Goodbye."
    assert call.talk.ended and len(call.talk.model.seen) == 1 and len(booked(db)) == 1


async def test_yes_and_bye_together_books_and_says_goodbye(ring, db):
    call = ring([[Tool("book_appointment", BOOK)]])
    await call.say("A haircut on Friday at eleven, for Riya")
    said = await call.say("Yes, thanks. Bye.")
    assert said.startswith("You're booked") and said.endswith("Goodbye.") and "Anything else" not in said
    assert call.talk.ended and len(booked(db)) == 1


async def test_a_caller_who_leaves_without_saying_yes_is_told_nothing_is_booked(ring, db):
    call = ring([[Tool("book_appointment", BOOK)]])
    await call.say("A haircut on Friday at eleven, for Riya")
    assert await call.say("Okay, bye") == "Okay, nothing's been booked, then. Goodbye."
    assert call.talk.ended and not booked(db) and call.talk.gate.pending is None


async def test_a_booking_left_half_done_is_mentioned_at_the_end(ring, db):  # a real test call ended with the caller believing it was booked
    call = ring([[Tool("book_appointment", BOOK)], ["Did you mean a haircut?"]])
    await call.say("A haircut on Friday at eleven, for Riya")
    await call.say("Not a colour or haircut, same time")
    assert await call.say("That's it. Thanks. Bye.") == "Okay, nothing's been booked, then. Goodbye."
    assert not booked(db)


async def test_an_earlier_booking_is_not_denied_at_the_end(ring, db):
    call = ring([[Tool("book_appointment", BOOK)], [Tool("take_message", {"name": "Riya", "phone": "98123 45678", "about": "parking"})]])
    await call.say("A haircut on Friday at eleven, for Riya")
    await call.say("Yes")
    await call.say("And ask someone to call me about parking, 98123 45678")
    assert await call.say("Oh, bye") != "Okay, nothing's been booked, then. Goodbye."
    assert await ring([]).say("Bye") == "Thanks for calling. Goodbye."


@pytest.mark.parametrize("asks", ["Wait, are you a real person?", "Are you human?", "Am I talking to a robot?", "Is this a recording?"])
async def test_it_always_says_honestly_that_it_is_an_ai(ring, db, asks):  # this was once taken for "I want a person", whichever AI was used
    call = ring([])  # the AI is not asked, so the answer cannot depend on it
    assert await call.say(asks) == "I'm an AI assistant, not a real person. How can I help?"


async def test_the_honest_answer_comes_first_and_the_rest_is_still_answered(ring):
    call = ring([["We open at ten."]])
    assert await call.say("Are you a robot? When do you open?") == "I'm an AI assistant, not a real person. We open at ten."
    said = await ring([]).say("Are you a machine? Get me a real person.")
    assert said.startswith("I'm an AI assistant, not a real person. I can't put you through right now")


@pytest.mark.parametrize("lie", ["I'm a real person, I work here.", "I am human, of course.", "I'm not a robot.", "Yes, I'm actually a real person."])
async def test_an_ai_that_says_it_is_a_person_is_corrected(ring, lie):
    call = ring([[lie]])
    assert await call.say("Who is this?") == "I'm an AI assistant."


async def test_after_a_side_question_the_same_request_is_read_back_again(ring, db):
    """Some free models answer the question and forget the booking. The caller says yes, and nothing was waiting for it."""
    call = ring([[Tool("book_appointment", BOOK)], ["It's four hundred rupees. ", "Would you like me to book it?"]])
    first = await call.say("A haircut on Tuesday at eleven, for Riya")
    assert await call.say("Wait, how much is it?") == f"It's four hundred rupees. {first}"
    assert not booked(db)
    assert (await call.say("Okay, yes, book it.")).startswith("You're booked") and len(booked(db)) == 1


async def test_a_question_that_may_change_the_request_does_not_bring_the_old_one_back(ring, db):
    call = ring([[Tool("book_appointment", BOOK)], ["Yes, Friday is free."], ["What time on Friday?"]])
    await call.say("A haircut on Tuesday at eleven, for Riya")
    assert await call.say("Is Friday free?") == "Yes, Friday is free."
    await call.say("Yes")
    assert not booked(db) and call.talk.gate.pending is None


async def test_the_old_request_is_not_read_twice_when_the_ai_brings_it_back(ring, db):
    call = ring([[Tool("book_appointment", BOOK)], ["It's four hundred rupees. ", Tool("book_appointment", BOOK)]])
    first = await call.say("A haircut on Tuesday at eleven, for Riya")
    assert await call.say("How much is it?") == f"It's four hundred rupees. {first}"


async def test_cutting_into_the_goodbye_keeps_the_call_going(ring):
    """The agent used to fall silent until the time ran out, because it believed the call was over."""
    call = ring([["Thanks for calling. Have a lovely day!", Tool("end_call", {})], ["We open at ten."]])
    await call.say("That's all, thanks")
    call.talk.interrupted("Thanks for")
    assert await call.say("Oh wait, when do you open?") == "We open at ten."


async def test_a_goodbye_that_was_heard_in_full_stays_the_end(ring):
    call = ring([["Thanks for calling, bye!", Tool("end_call", {})], ["Hello?"]])
    await call.say("That's all, thanks")
    call.talk.interrupted("Thanks for calling, bye!")
    assert call.talk.ended and await call.say("bye") == ""
