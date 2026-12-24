"""How the agent says things, and how code understands a yes, a request for a person, and anger."""
from datetime import date, time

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


@pytest.mark.parametrize("said", ["Let me talk to someone", "can I speak to a real person", "Get me the manager", "put me through to the owner please", "I want a human", "transfer me"])
def test_asking_for_a_person(said):
    assert listening.wants_person(said)


@pytest.mark.parametrize("said", ["I want to book a haircut for one person", "I don't need to talk to anyone, just the price", "Is the manager's special still on?", "Friday at ten"])
def test_not_asking_for_a_person(said):
    assert not listening.wants_person(said)


@pytest.mark.parametrize("said", ["This is ridiculous!", "I am so angry with you people", "that's completely unacceptable", "your service is terrible", "I want to make a complaint"])
def test_an_angry_caller(said):
    assert listening.sounds_angry(said)


@pytest.mark.parametrize("said", ["I'd like a haircut", "is it a terribly long wait?", "I'm not angry, just curious", "no thanks"])
def test_not_an_angry_caller(said):
    assert not listening.sounds_angry(said)
