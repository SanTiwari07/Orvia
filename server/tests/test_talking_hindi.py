"""Whole conversations in Hindi and Marathi, with a scripted AI. The engine, gate and database are real."""
import pytest

from app.model import Tool

from .conftest import salon_content
from .test_engine import BOOK, FRIDAY, booked

pytestmark = pytest.mark.anyio


async def test_a_booking_in_hindi(ring, db):
    call = ring([["ठीक है।", Tool("book_appointment", FRIDAY | {"name": "आयुष"})]])
    await call.greet()
    assert await call.say("मुझे शुक्रवार को सुबह ग्यारह बजे haircut करवाना है, मेरा नाम आयुष है") == "ठीक है। Haircut, शुक्रवार, एक जनवरी को, सुबह ग्यारह बजे, Aayush के नाम से। बुक कर दूँ?"
    assert booked(db) == []
    assert await call.say("हाँ, कर दीजिए") == "बुक हो गया: Haircut, शुक्रवार को सुबह ग्यारह बजे, Aayush के नाम से। और कुछ?"
    assert booked(db) == [("Haircut", "2027-01-01T05:30:00+00:00", "Aayush")]
    assert await call.say("नहीं, बस इतना ही") == "कॉल करने के लिए धन्यवाद। नमस्ते।"
    assert call.talk.ended


async def test_a_booking_in_marathi_with_the_day_and_time_in_marathi_too(ring, db):
    call = ring([[Tool("book_appointment", {"service": "Haircut", "day": "शुक्रवारी", "time": "संध्याकाळी साडेपाच वाजता", "name": "स्नेहल"})]])
    assert await call.say("मला शुक्रवारी संध्याकाळी साडेपाच वाजता haircut पाहिजे, स्नेहल") == "Haircut, शुक्रवारी, एक जानेवारीला, संध्याकाळी साडेपाच वाजता, Snehal यांच्या नावाने. बुक करू का?"
    assert await call.say("हो, चालेल") == "बुक झालं: Haircut, शुक्रवारी संध्याकाळी साडेपाच वाजता, Snehal यांच्या नावाने. अजून काही?"
    assert booked(db) == [("Haircut", "2027-01-01T12:00:00+00:00", "Snehal")]


@pytest.mark.parametrize("answer", ["नहीं, पाँच बजे", "हाँ, लेकिन मंगलवार को", "रुकिए", "अच्छा, कितने पैसे लगेंगे?"])
async def test_no_clear_yes_saves_nothing(ring, db, answer):
    call = ring([[Tool("book_appointment", FRIDAY)], ["ठीक है, बताइए।"]])
    await call.say("मुझे शुक्रवार को ग्यारह बजे haircut चाहिए")
    await call.say(answer)
    assert booked(db) == []


async def test_a_closed_day_is_explained_in_hindi(ring):
    call = ring([[Tool("book_appointment", BOOK | {"day": "monday"})]])
    said = await call.say("मुझे सोमवार को haircut चाहिए")
    assert said.startswith("सोमवार को हम बंद रहते हैं।") and "चलेगा?" in said and "The nearest" not in said


async def test_it_follows_the_caller_from_one_language_to_another(ring):
    call = ring([["बताइए।"], ["सांगा."], ["Sure."]])
    await call.say("मुझे कल आना है")
    assert "speaking Hindi" in call.talk._system
    await call.say("मला उद्या यायचं आहे")
    assert "speaking Marathi" in call.talk._system and "speaking Hindi" not in call.talk._system
    await call.say("Actually can we do this in English please?")
    assert "speaking English now" in call.talk._system


async def test_a_yes_never_changes_the_language(ring):
    call = ring([[Tool("book_appointment", FRIDAY)]])
    await call.say("मुझे शुक्रवार को ग्यारह बजे haircut चाहिए")
    assert (await call.say("yes")).startswith("बुक हो गया")


async def test_an_untrue_claim_is_replaced_in_the_same_language(ring):
    call = ring([["आपका अपॉइंटमेंट बुक हो गया है।"]])
    assert await call.say("मुझे कल आना है") == "अभी कुछ बुक नहीं हुआ है।"


async def test_a_code_said_in_hindi_is_refused_and_never_kept(ring):
    call = ring([["आप कैसे मदद चाहेंगे?"]])
    said = await call.say("मेरा ओटीपी चार आठ दो एक है, मुझे कल आना है")
    assert said.startswith("कृपया यह मुझे मत बताइए।") and "आठ" not in str(call.talk.transcript) and "482" not in str(call.talk.items)


async def test_it_says_what_it_is_and_passes_a_message_on(ring, db):
    call = ring([[Tool("take_message", {"name": "रिया", "about": "bridal पैकेज", "phone": "नौ आठ सात छह पाँच चार तीन दो एक शून्य"})]])
    assert (await call.say("क्या आप इंसान हैं?")).startswith("मैं एक AI असिस्टेंट हूँ, इंसान नहीं।")
    said = await call.say("मालिक को बताइए कि मुझे bridal पैकेज चाहिए, मेरा नंबर नौ आठ सात छह पाँच चार तीन दो एक शून्य है")
    assert said == "Riya का संदेश, bridal पैकेज के बारे में, और नंबर है नौ आठ सात छह पाँच, चार तीन दो एक शून्य। यह संदेश पहुँचा दूँ?"
    assert (await call.say("जी हाँ")).startswith("धन्यवाद, Riya।")
    assert db.execute("SELECT name, phone FROM follow_ups").fetchone()["phone"] == "+919876543210"


async def test_a_person_is_offered_in_marathi(ring):
    assert "निरोप" in await ring([]).say("मला माणसाशी बोलायचं आहे")


async def test_an_agent_that_greets_in_hindi_says_it_is_an_ai(ring):
    call = ring([], content=salon_content(languages=["hi", "en"]))
    assert await call.greet() == "नमस्ते, मैं Maya, Glow Hair Salon की AI असिस्टेंट। मैं कैसे मदद करूँ?"
    assert "speaking Hindi" in call.talk._system


async def test_an_agent_that_only_speaks_english_stays_in_english(ring):
    call = ring([[Tool("book_appointment", FRIDAY)]], content=salon_content(languages=["en"]))
    assert "Shall I book it?" in await call.say("मुझे शुक्रवार को ग्यारह बजे haircut चाहिए")


async def test_a_name_that_was_spelled_out_is_kept(ring, db):
    call = ring([["Sorry, how do you spell that?"], [Tool("book_appointment", FRIDAY | {"name": "Ayesha"})]])
    await call.say("My name is Ayush")
    assert "for Aayush." in await call.say("It's double a y u s h, a haircut on Friday at eleven")
    assert call.talk.transcript[-2] == ("caller", "It's Aayush, a haircut on Friday at eleven")


async def test_another_persons_name_is_not_replaced_by_the_spelled_one(ring):
    call = ring([[Tool("book_appointment", FRIDAY | {"name": "Meera"})]])
    assert "for Meera." in await call.say("I'm a a y u s h, but it's for my sister Meera, a haircut on Friday at eleven")
