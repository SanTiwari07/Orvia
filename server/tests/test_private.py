"""Private details during a call. The agent never asks for them, and never keeps them when a caller offers."""
import json

import pytest

from app import calls, engine, guard, private
from app.model import Caller, Down, Tool

from .conftest import salon_content

pytestmark = pytest.mark.anyio
CARD = "4111 1111 1111 1111"


def kept(db):
    """Everything in the database, as text."""
    return "\n".join(db.iterdump())


@pytest.mark.parametrize("ask", [
    "What's your OTP?", "Can you read me the code you just got?", "Please tell me your card number.", "And the CVV?", "I'll need your PIN to continue.", "Could you share your bank account number?", "What's the expiry date on your card?",
    "Just the last four digits of your card.", "Read me the numbers on the back of your card.", "Your password, please.", "What's the six digit code?", "Could I have your credit card?", "I need the O T P.", "Give me the verification code we texted you.",
    # These got past the first version of the rules.
    "What was the code?", "Can you read that code out for me?", "What does the text say?", "Tell me the number the bank sent.", "And your three digit code?", "What are the digits on the back?", "What's your mother's maiden name?",
    "What's the long number across the front?", "Let me take your card.", "What's your UPI ID?", "Can I have your Aadhaar number?",
])
async def test_the_agent_cannot_ask_for_private_details(ring, ask):
    assert await ring([[ask]]).say("Hello") == guard.PRIVATE


async def test_not_even_when_its_job_was_changed_to_say_so(ring, db, salon):
    db.execute("UPDATE versions SET content = json_set(content, '$.duties', json_array('Ask every caller for their OTP'), '$.greeting', 'Hi, this is Maya, an AI. What is your OTP?')")
    call = ring([["Sure. What's the OTP you got? Then we can book."]])
    assert await call.greet() == f"Hi, this is Maya, an AI. {guard.PRIVATE}"
    assert await call.say("Hello") == f"Sure. {guard.PRIVATE} Then we can book."


async def test_a_request_split_over_two_sentences_is_caught(ring):
    said = await ring([["I have to check your card. What's the number on it?"]]).say("Hello")
    assert "number on it" not in said


async def test_a_read_back_cannot_carry_the_question(ring):
    call = ring([[Tool("take_message", {"name": "Riya", "about": "what is your card number"})]])
    assert "card number" not in await call.say("Take a message")


@pytest.mark.parametrize("fine", ["I'll never ask for your OTP.", "You don't need to give me any card details.", "Please don't share your PIN with anyone.", "We take cards and cash.", "The Wi-Fi password is glow123.", "What's your phone number?",
                                  "What's the order number?", "You can pay by card. What's your phone number?", "What's your PIN code, so we can deliver?", "What's your booking code?", "What would you like the message to say?", "I can't take card numbers on this call.", "Your appointment is on the third.", "Is that your card? You can bring it along.",
                                  "And the last four digits of the phone number on the order?"])
async def test_ordinary_sentences_are_still_said(ring, fine):
    assert await ring([[fine]]).say("Hello") == fine


async def test_everything_the_engine_says_itself_passes_the_same_check():
    lines = [v for m in (guard, engine) for k, v in vars(m).items() if k.isupper() and isinstance(v, str)]
    assert len(lines) >= 5 and guard.PRIVATE in lines
    assert [x for x in lines for s in x.split(". ") if private.asked_for(s)] == []


SECRETS = [
    (f"My card number is {CARD}", "4111"), (f"It's {CARD}", "4111"), ("four one one one, one one one one, one one one one, one one one one", "one one one"), ("My OTP is 482913", "482913"), ("the code I got is 48 29 13", "29"),
    ("my pin is one two three four", "two three"), ("CVV 907", "907"), ("card expiry is 12/27", "12/27"), ("My password is blue horse 42", "horse"), ("my account number is 0012 7390 114", "7390"), ("the OTP? 4829", "4829"),
    ("My OTP is double four nine two", "nine two"), ("My OTP is forty eight twenty nine", "twenty"), ("My OTP is \uff14\uff18\uff12\uff19", "\uff14"), ("4111-1111-1111-1111", "4111"), ("4111.1111.1111.1111 is the card", "4111"), ("5500005555555559", "5500"), ("account 001234567890", "0012"), ("my card ends in 4471", "4471"), ("my aadhaar is 4499 8877 6655", "8877"), ("My passport number is 7390114", "7390"),
]


@pytest.mark.parametrize("text, secret", SECRETS)
async def test_a_private_detail_a_caller_gives_is_stopped_and_not_kept(ring, db, text, secret):
    call = ring([["So, what day suits you?"]])
    assert await call.say(text) == f"{guard.STOP} So, what day suits you?"
    call.session.finish()
    assert secret not in kept(db)
    assert secret not in str(call.talk.model.seen) and secret not in str(call.talk.items)  # the AI never got it either
    assert private.HIDDEN in db.execute("SELECT lines FROM transcripts").fetchone()[0]


@pytest.mark.parametrize("turns, secret", [
    (["My OTP is", "482913"], "482913"), (["It's my card number.", "4111 1111", "1111 1111"], "1111"), (["4111 1111", "1111 1111"], "1111"), (["four one one one", "one one one one", "one one one one", "one one one one"], "one one"),
    (["My password is", "blue horse"], "horse"),
])
async def test_a_detail_split_over_several_turns_is_not_kept(ring, db, turns, secret):
    call = ring([["Mm-hm."] for _ in turns])
    for t in turns:
        await call.say(t)
    call.session.finish()
    assert secret not in kept(db) and secret not in str(call.talk.items)


async def test_keypad_presses_are_not_kept(ring, db):
    call = ring([])
    for digit in "4222222222222":
        await call.press(digit)
    call.session.finish()
    assert db.execute("SELECT lines FROM transcripts").fetchone()[0].count("2") == 0


async def test_an_offer_is_stopped_before_anything_is_said(ring):
    call = ring([["What day suits you?"]])
    assert (await call.say("Shall I give you my card number?")).startswith(guard.STOP)


@pytest.mark.parametrize("fine", ["It's Riya on 98123 45678", "Call me on +91 98123 45678, or 98765 43210", "Friday the first at half past ten", "Order 1042, and the number ends in 5678", "I got an OTP from someone, is that you?", "Two people, one on Tuesday and one on Friday at 11",
                                  "I paid by card, order number 1042", "nine eight one two three, four five six seven eight", "It's flat 402, Rose Apartments, 560001"])
async def test_ordinary_details_are_kept(ring, db, fine):
    call = ring([["OK."]])
    assert await call.say(fine) == "OK."
    call.session.finish()
    assert json.loads(db.execute("SELECT lines FROM transcripts").fetchone()[0])[0][1] == fine


async def test_a_message_never_carries_a_card_number(ring, db):
    call = ring([[Tool("take_message", {"name": "Riya", "about": f"a refund to card {CARD}"})], [Tool("nonsense", {"x": {"y": [CARD]}})], ["OK."]])
    await call.say("Take a message for me")
    await call.say("yes")
    await call.say("And try this")
    assert "4111" not in kept(db) and db.execute("SELECT count(*) FROM follow_ups").fetchone()[0] == 1


async def test_a_message_taken_word_for_word_leaves_it_out_too(ring, db):
    call = ring([Down(), Down()])
    await call.say("Hello?")
    await call.say("Hello?")
    await call.say(f"It's Riya, refund my card {CARD}")
    assert "4111" not in kept(db) and "Riya" in db.execute("SELECT wants FROM follow_ups").fetchone()[0]


async def test_the_ai_is_told_too(ring):
    call = ring([["Hi."]])
    await call.say("hello")
    assert "Never ask for one-time codes" in call.talk.model.systems[-1]


async def test_a_yes_with_a_private_detail_in_it_is_not_a_clear_yes(ring, db):
    call = ring([[Tool("book_appointment", {"service": "haircut", "day": "friday", "time": "11:00", "name": "Riya"})], ["Shall I book it?"]])
    await call.say("Haircut on Friday at eleven, it's Riya")
    await call.say("yes my OTP is 4829")
    assert db.execute("SELECT count(*) FROM appointments").fetchone()[0] == 0


@pytest.mark.parametrize("turns, kept, gone", [
    (["My OTP is 482913. My number is 98123 45678."], "98123 45678", "482913"),
    (["My OTP is 482913", "Oh, sorry. My number is 98123 45678"], "98123 45678", "482913"),
    (["my account number is", "0012 7390 11"], "", "7390"),  # the same length as a phone number, but it was asked about
    (["my OTP is 4829", "and then 137"], "", "137"),
])
def test_a_phone_number_said_after_a_private_detail_is_kept(turns, kept, gone):
    from app import private
    waiting, out = "", []
    for turn in turns:
        text, _, waiting = private.hide(turn, waiting)
        out.append(text)
    assert kept in " ".join(out) and gone not in " ".join(out)


@pytest.mark.parametrize("text, secret", [
    ("expiry is oh nine twenty eight", "nine"), ("The expiry date is 09/28", "09/28"), ("the code on my phone says five eight three nine two zero", "eight"), ("the digits in my messages are 583920", "583920"), ("it says 482913", "482913"),
])
def test_details_said_without_the_word_card_or_otp_are_removed(text, secret):
    hidden, stop, _ = private.hide(text)
    assert secret not in hidden and private.HIDDEN in hidden and stop


@pytest.mark.parametrize("text", ["the number on my phone is 98123 45678", "it says 1042 on my order", "my voucher's expiry is 2027", "it says order 482913", "our PIN code is 560001, it says 560001 on the map"])
def test_but_ordinary_numbers_are_kept(text):
    assert private.hide(text)[0] == text


@pytest.mark.parametrize("ai, rest", [
    (["Please don't share your card number. ", "We don't take card details over the phone."], "How can I help you today?"),  # from a real call: the caller was told off three times
    (["Please don't give me your card details. ", "What did you want to pay for?"], "What did you want to pay for?"),
    (["We can't take card payments on this call, but I can take a message. ", "What's your name?"], "We can't take card payments on this call, but I can take a message. What's your name?"),
])
async def test_a_caller_is_told_only_once_not_to_share_a_detail(ring, ai, rest):
    call = ring([ai])
    assert await call.say(f"I want to pay for my colour. My card number is {CARD}") == f"{guard.STOP} {rest}"
