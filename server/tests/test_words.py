"""How the agent says things, and how code understands a yes, a request for a person, and anger."""
from datetime import date, time
from time import process_time as time_now

import pytest

from app import listening, spoken

TODAY = date(2026, 12, 28)  # a Monday


@pytest.mark.parametrize("at, words", [
    (time(10, 30), "half past ten"), (time(11, 0), "eleven"), (time(12, 0), "noon"), (time(12, 30), "half past twelve"),
    (time(15, 15), "quarter past three"), (time(18, 45), "quarter to seven"), (time(9, 5), "five past nine"), (time(16, 50), "ten to five"),
])
def test_times_are_said_the_way_people_say_them(at, words):
    assert spoken.say_time(at) == words


def test_a_time_can_say_which_part_of_the_day():
    assert spoken.say_time(time(11, 0), part=True) == "eleven in the morning"
    assert spoken.say_time(time(15, 0), part=True) == "three in the afternoon"
    assert spoken.say_time(time(18, 30), part=True) == "half past six in the evening"
    assert spoken.say_time(time(12, 0), part=True) == "noon"


def test_near_dates_are_short_and_a_full_date_is_exact():
    assert spoken.say_date(TODAY, TODAY) == "today"
    assert spoken.say_date(date(2026, 12, 29), TODAY) == "tomorrow"
    assert spoken.say_date(date(2027, 1, 1), TODAY) == "Friday"
    assert spoken.say_date(date(2027, 1, 22), TODAY) == "Friday the twenty-second of January"
    assert spoken.say_date(date(2027, 1, 1), TODAY, full=True) == "Friday the first of January"


def test_prices_and_phone_numbers():
    assert spoken.say_money(400, "INR") == "four hundred rupees"
    assert spoken.say_money(1250, "INR") == "one thousand two hundred and fifty rupees"
    assert spoken.say_money(1, "USD") == "one dollar"
    assert spoken.say_phone("+919876543210") == "9 8 7 6 5, 4 3 2 1 0"


def test_lists_read_naturally():
    assert spoken.join(["ten"]) == "ten"
    assert spoken.join(["ten", "noon", "three"], "or") == "ten, noon or three"


def test_long_replies_are_split_into_sentences_as_they_arrive():
    s = spoken.Sentences()
    assert s.add("Yes, it's Rs. 400. We open at 10") == ["Yes, it's Rs. 400."]
    assert s.add(".30 on Friday. Does that") == ["We open at 10.30 on Friday."]
    assert s.rest() == "Does that"


READ_BACK = "That's a haircut on Friday the first of January at eleven in the morning, for Riya."


@pytest.mark.parametrize("said", ["Yes", "yes please", "Yeah, that's right.", "Sure, go ahead", "Yep", "OK book it", "haan ji", "Yes, Friday at eleven", "that's correct, thank you", "Perfect"])
def test_a_clear_yes(said):
    assert listening.is_clear_yes(said, READ_BACK)


@pytest.mark.parametrize("said", ["", "uh-huh", "hmm", "no", "yes but make it Saturday", "yes, Tuesday", "I don't know", "not yet", "yes or no?", "what does it cost?", "ok wait", "yeah no", "that's not right", "Riya", "Friday"])
def test_not_a_clear_yes(said):
    assert not listening.is_clear_yes(said, READ_BACK)


@pytest.mark.parametrize("said", ["Let me talk to someone", "can I speak to a real person", "Get me the manager", "put me through to the owner please", "I want a human", "transfer me",
                                  "I don't want to talk to a machine", "I'm not talking to a robot, give me the manager", "I don't want to speak to a computer. Get me a person."])
def test_asking_for_a_person(said):
    assert listening.wants_person(said)


@pytest.mark.parametrize("said", ["I want to book a haircut for one person", "I don't need to talk to anyone, just the price", "I don't want to talk to the manager", "Does the manager cut hair too?", "Is the manager's special still on?", "Friday at ten"])
def test_not_asking_for_a_person(said):
    assert not listening.wants_person(said)


@pytest.mark.parametrize("said", ["This is ridiculous!", "I am so angry with you people", "that's completely unacceptable", "your service is terrible", "I want to make a complaint",
                                  "This is the third time I've called", "nobody ever rings me back", "It's not good enough", "no one called me back", "I've called three times already"])
def test_an_angry_caller(said):
    assert listening.sounds_angry(said)


@pytest.mark.parametrize("said", ["I'd like a haircut", "is it a terribly long wait?", "I'm not angry, just curious", "no thanks", "This is the first time I've called", "could somebody call me back?", "it's good enough", "nobody else is coming"])
def test_not_an_angry_caller(said):
    assert not listening.sounds_angry(said)


# What the AI writes in figures is said in words -------------------------------------------------------


@pytest.mark.parametrize("amount, words", [
    (99_999, "ninety-nine thousand nine hundred and ninety-nine rupees"), (100_000, "one lakh rupees"), (150_000, "one lakh fifty thousand rupees"),
    (1_250_500, "twelve lakh fifty thousand five hundred rupees"), (100_050, "one lakh and fifty rupees"), (21_000_000, "two crore ten lakh rupees"),
])
def test_large_sums_in_rupees_use_lakh_and_crore(amount, words):
    assert spoken.say_money(amount, "INR") == words


def test_other_money_does_not():
    assert spoken.say_money(150_000, "USD") == "one hundred and fifty thousand dollars"
    assert spoken.say_money(2_000_000, "GBP") == "two million pounds"


@pytest.mark.parametrize("written, said", [
    ("A colour is ₹1,500.", "A colour is one thousand five hundred rupees."),
    ("That would be Rs. 1,50,000 in all.", "That would be one lakh fifty thousand rupees in all."),
    ("It's Rs 400/- or 1500 rupees.", "It's four hundred rupees or one thousand five hundred rupees."),
    ("It's ₹99.50, not ₹99.00.", "It's ninety-nine rupees and fifty paise, not ninety-nine rupees."),
    ("That's $20, or £1.", "That's twenty dollars, or one pound."),
    ("We open at 10:30 AM.", "We open at half past ten in the morning."),
    ("We're open 10am to 8pm.", "We're open ten in the morning to eight in the evening."),
    ("How about 11:15, or 10.30 a.m.?", "How about quarter past eleven, or half past ten in the morning?"),
    ("We close at 20:00.", "We close at eight in the evening."),
    ("Is 6:30 pm this evening fine?", "Is half past six this evening fine?"),
    ("Noon is fine, so 12:00 PM.", "Noon is fine, so noon."),
    ("We're here until 12 am.", "We're here until midnight."),
    ("Call +91 98765 43210 or 9876543210.", "Call 9 8 7 6 5, 4 3 2 1 0 or 9 8 7 6 5, 4 3 2 1 0."),
    ("Call +1 (415) 555-0123.", "Call 4 1 5, 5 5 5, 0 1 2 3."),
    ("Call +44 7911 123456.", "Call plus 4 4, 7 9 1 1 1, 2 3 4 5 6."),
    ("That's on 2027-01-01.", "That's on Friday the first of January."),
    ("We've had 12,500 visits.", "We've had twelve thousand five hundred visits."),
])
def test_figures_are_said_the_way_people_say_them(written, said):
    assert spoken.aloud(written, TODAY) == said


@pytest.mark.parametrize("text", ["Your order is A1042.", "It takes 90 minutes.", "We opened in 2019.", "The code is 25:61.", "Version 2026-13-45.", "At half past ten, for Riya.", "It's 9 8 7 6 5, 4 3 2 1 0.", ""])
def test_everything_else_is_left_as_it_is(text):
    assert spoken.aloud(text, TODAY) == text


def test_figures_never_freeze_a_call():
    start = time_now()
    for text in ("1," * 20_000, "+9 " * 20_000, "₹" * 20_000, "1:" * 20_000, "9" * 60_000):
        spoken.aloud(text, TODAY)
    assert time_now() - start < 2


@pytest.mark.parametrize("heard, kept", [
    ("It's RIA.", "It's Ria."), ("My name is AISHWARYA RAO.", "My name is Aishwarya Rao."), ("I got an OTP by SMS.", "I got an OTP by SMS."),
    ("Is the AC on at 8 PM?", "Is the AC on at 8 PM?"), ("Can I pay by UPI at HDFC?", "Can I pay by UPI at HDFC?"), ("I'm Riya.", "I'm Riya."),
])
def test_a_name_heard_in_capitals_is_written_as_a_name(heard, kept):
    assert spoken.tidy_capitals(heard) == kept


def test_a_clock_time_does_not_end_a_sentence():
    s = spoken.Sentences()
    assert s.add("We open at 10 a.m. on Friday. Does that suit you?") == ["We open at 10 a.m. on Friday."]


@pytest.mark.parametrize("text", ["Bye.", "Thanks, bye", "No, that's all. Thank you. Bye.", "Fine. Bye.", "That's it, thanks. Goodbye!", "Okay, good bye then", "Lovely, thank you so much, bye bye", "No, that's grand. Thanks. Bye."])
def test_a_plain_goodbye_is_understood_without_the_ai(text):
    assert listening.is_goodbye(text)


@pytest.mark.parametrize("text", ["No, that's all, thank you", "No thanks", "That's it", "Nothing else, thanks", "No, I'm good"])
def test_thats_all_is_a_goodbye_only_after_being_asked_if_there_is_anything_else(text):
    assert listening.is_goodbye(text, offered=True) and not listening.is_goodbye(text)


@pytest.mark.parametrize("text", ["", "By the way, are you open Friday?", "Bye, oh wait, how much is a colour?", "I missed my goodbye haircut", "Yes", "Thanks", "Okay", "That's all wrong", "No, Friday", "Not bye", "Is that all?"])
def test_a_goodbye_with_anything_more_in_it_is_not_a_goodbye(text):
    assert not listening.is_goodbye(text, offered=True)


@pytest.mark.parametrize("text, yes", [("Yes, thanks. Bye.", True), ("Yes please, bye", True), ("Okay, bye", False), ("Thanks, bye", False), ("No, bye", False), ("Sure. Bye.", False)])
def test_a_yes_can_come_with_a_goodbye_but_okay_bye_is_not_a_yes(text, yes):
    assert listening.is_clear_yes(text, "A haircut on Friday at eleven, for Riya.") is yes


@pytest.mark.parametrize("text", ["Are you a real person?", "Wait, are you a real person?", "Are you human?", "Am I talking to a robot", "Is this a recording?", "Am I speaking to a real person or a machine?", "Are you an AI?", "Is this a bot?", "You're not a real person, are you?", "Are you real?"])
def test_asking_what_the_agent_is_is_not_asking_for_a_person(text):
    assert listening.asks_if_ai(text) and not listening.wants_person(listening.without_that_question(text))


@pytest.mark.parametrize("text", ["Can I talk to a real person?", "Is there a real person there?", "Are you open on Friday?", "Is this the salon?", "I want a human", "Are you a unisex salon?", "Is this a good time?"])
def test_other_questions_are_not_that_question(text):
    assert not listening.asks_if_ai(text)


@pytest.mark.parametrize("text", ["Wait, how much is it?", "How long does it take?", "Do I need to bring anything?", "Oh, and where are you?", "Is there parking"])
def test_a_side_question_changes_nothing(text):
    assert listening.only_asks(text)


@pytest.mark.parametrize("text", ["No, Friday instead", "Is Saturday free?", "Can we do it later?", "Could you make it 4?", "What about tomorrow?", "Actually, can it be half past ten?", "Can you cancel that?", "No", "Hm, I'm not sure", "Can I change the name?", "Is there anything earlier?", "How about two people?"])
def test_a_question_that_could_change_the_request_is_not_a_side_question(text):
    assert not listening.only_asks(text)
