"""Hindi and Marathi: the safety rules have to hold in them exactly as they do in English."""
from datetime import date, time

import pytest

from app import guard, languages, listening, private
from app.engine import Conversation

YES = ["हाँ", "हां जी", "जी हाँ, कर दीजिए", "हाँ, ठीक है", "ठीक है, बुक कर दो", "हाँ बिल्कुल", "सही है", "होय", "हो, चालेल", "हो", "बरोबर आहे", "होय, करा", "हो, बुक करा", "yes, कर दो", "haan, theek hai", "ho chalel", "हाँ, धन्यवाद", "बुक करो"]
NOT_YES = ["नहीं", "नाही", "हाँ, लेकिन पाँच बजे", "नको", "हाँ, पर शुक्रवार को", "मत करो", "रुकिए", "थांबा", "हाँ, चार नहीं पाँच बजे", "हो, पण उद्या", "ठीक है, रहने दो", "अच्छा", "शुक्रवार को", "क्या?", "हाँ, मैनेजर से बात कराओ", "बुक मत करो", "नको करू", "हो का?", "क्या यह सही है?"]


@pytest.mark.parametrize("text", YES)
def test_a_clear_yes(text):
    assert listening.is_clear_yes(text, "")


@pytest.mark.parametrize("text", NOT_YES)
def test_anything_else_saves_nothing(text):
    assert not listening.is_clear_yes(text, "")


def test_details_that_were_read_back_may_be_repeated_but_new_ones_may_not():
    read = "हेयरकट, शुक्रवार, एक जनवरी को, शाम चार बजे, आयुष के नाम से।"
    assert listening.is_clear_yes("हाँ, शुक्रवार शाम चार बजे", read)
    assert not listening.is_clear_yes("हाँ, शुक्रवार शाम पाँच बजे", read)


@pytest.mark.parametrize("text", ["बाय", "ठीक है, बाय", "अलविदा", "धन्यवाद, बाय", "फोन रखता हूँ, धन्यवाद", "बरं, ठेवतो", "okay bye", "चला, बाय"])
def test_goodbyes(text):
    assert listening.is_goodbye(text)


@pytest.mark.parametrize("text", ["नमस्ते", "नमस्कार", "नहीं, बस", "नहीं, धन्यवाद", "बस इतना ही", "नाही, एवढंच", "काही नाही, धन्यवाद", "कुछ नहीं"])
def test_that_is_all_ends_the_call_only_after_being_offered_more(text):
    assert not listening.is_goodbye(text) and listening.is_goodbye(text, offered=True)


@pytest.mark.parametrize("text", ["नमस्ते, मुझे अपॉइंटमेंट चाहिए", "नहीं, मुझे कल आना है", "बाय द वे, दाम क्या है?", "और एक बात"])
def test_these_do_not_end_a_call(text):
    assert not listening.is_goodbye(text, offered=True)


@pytest.mark.parametrize("text", ["मुझे किसी इंसान से बात करनी है", "मैनेजर से बात कराओ", "किसी से बात करवा दीजिए", "मला माणसाशी बोलायचं आहे", "मॅनेजरशी बोलायचं आहे", "मालकांना फोन द्या", "मुझे मालिक से बात करनी है", "कोणाशी तरी बोलायचं आहे", "mujhe insaan se baat karni hai"])
def test_asking_for_a_person(text):
    assert listening.wants_person(text)


@pytest.mark.parametrize("text", ["मुझे बाल कटवाने हैं", "इंसान से बात नहीं करनी", "मेरी पत्नी के लिए", "माझ्या मुलासाठी", "आप किस दिन खुले हैं"])
def test_not_asking_for_a_person(text):
    assert not listening.wants_person(text)


@pytest.mark.parametrize("text", ["यह क्या बकवास है", "मैं बहुत गुस्से में हूँ", "मुझे शिकायत करनी है", "कितनी बार फोन करूँ", "मला तक्रार करायची आहे", "काय फालतूपणा आहे", "कोई फोन नहीं उठाता"])
def test_anger(text):
    assert listening.sounds_angry(text)


@pytest.mark.parametrize("text", ["क्या आप इंसान हैं?", "आप रोबोट हैं क्या?", "क्या मैं मशीन से बात कर रहा हूँ?", "तुम्ही माणूस आहात का?", "तू रोबोट आहेस का?", "aap insaan hain ya robot?"])
def test_asking_what_it_is(text):
    assert listening.asks_if_ai(text) and listening.without_that_question(text) == ""


def test_what_else_they_asked_is_still_answered():
    assert "बजे" in listening.without_that_question("क्या आप इंसान हैं? कितने बजे खुलते हैं?")


@pytest.mark.parametrize("text", ["हम्म", "हूँ", "अच्छा", "हाँ हाँ", "ठीक है", "बरं", "जी", "हो हो"])
def test_only_listening(text):
    assert listening.is_nod(text)


@pytest.mark.parametrize("text", ["रुको", "एक मिनट", "नहीं", "थांबा", "अच्छा सुनिए"])
def test_these_stop_the_agent(text):
    assert not listening.is_nod(text)


def test_devanagari_is_not_a_mumble():
    assert not Conversation.is_mumble("शुक्रवार को") and not Conversation.is_mumble("हाँ") and Conversation.is_mumble("क्या?") and Conversation.is_mumble("काय?") and Conversation.is_mumble("हम्म")


# Private details

@pytest.mark.parametrize("text, gone", [
    ("मेरा ओटीपी चार आठ दो एक है", "चार आठ"), ("ओटीपी 482913 है", "482913"), ("माझा ओटीपी चार आठ दोन एक सहा तीन आहे", "आठ"), ("मेरा कार्ड नंबर 4111 1111 1111 1111 है", "4111"),
    ("मेरा पिन चार दो एक पाँच है", "पाँच"), ("कार्ड नंबर चार एक एक एक एक एक एक एक एक एक एक एक एक एक एक एक", "एक एक"), ("सीवीवी एक दो तीन", "तीन"), ("माझा पासवर्ड आहे मांजर", "मांजर"), ("mera otp hai 4821", "4821")])
def test_private_details_never_stay(text, gone):
    kept, stop, _ = private.hide(text)
    assert stop and gone not in kept and private.HIDDEN in kept
    assert gone not in private.cover_digits(kept, 1)


def test_a_code_said_in_the_next_sentence_is_hidden_too():
    _, _, waiting = private.hide("मैं आपको ओटीपी बताता हूँ")
    kept, stop, _ = private.hide("चार आठ दो एक", waiting)
    assert waiting and stop and kept == private.HIDDEN


@pytest.mark.parametrize("text", ["मेरा नंबर नौ आठ सात छह पाँच चार तीन दो एक शून्य है", "मुझे शाम पाँच बजे आना है", "दो लोगों के लिए चार सौ रुपये", "माझा नंबर 98765 43210 आहे", "मुझे कल दो बजे का समय दो"])
def test_ordinary_words_stay_as_they_were_said(text):
    assert private.hide(text) == (text, False, "")


def test_a_phone_number_said_in_hindi_is_understood():
    assert private.said_digits("मेरा नंबर नौ आठ सात छह पाँच चार तीन दो एक शून्य है") == "9876543210"
    assert private.said_digits("नऊ आठ सात डबल पाच") == "98755"


def test_captions_cover_a_number_that_is_still_being_said():
    assert "चार" not in private.cover_digits("मेरा चार आठ दो एक", 3) and private.cover_digits("कल चार बजे", 3) == "कल चार बजे"


# What an agent may say

@pytest.mark.parametrize("said", ["कृपया अपना ओटीपी बताइए।", "आपका कार्ड नंबर क्या है?", "तुमचा ओटीपी सांगा.", "तुमचा कार्ड नंबर काय आहे?", "अपना पिन बोलिए।", "मुझे आपका पासवर्ड चाहिए।", "बैंक खाता नंबर बताइए।", "जो कोड आया है वह पढ़ दीजिए।", "आपका आधार नंबर क्या है?"])
def test_an_agent_never_asks_for_private_details(said):
    assert said not in guard.keep_private(said) and private.asked_for(said)


@pytest.mark.parametrize("english", [guard.PRIVATE, guard.STOP])
@pytest.mark.parametrize("lang", ["hi", "mr"])
def test_its_own_warnings_may_be_said(english, lang):
    ours = languages.t(lang, english)
    assert guard.keep_private(ours) == ours


@pytest.mark.parametrize("said, instead", [
    ("आपका अपॉइंटमेंट बुक हो गया है।", guard.NOTHING_BOOKED), ("मैंने बुक कर दिया है।", guard.NOTHING_BOOKED), ("तुमची अपॉइंटमेंट बुक झाली आहे.", guard.NOTHING_BOOKED), ("बुकिंग कन्फर्म हो गई है।", guard.NOTHING_BOOKED), ("मी बुक केलं आहे.", guard.NOTHING_BOOKED),
    ("आपका पैसा रिफंड कर दिया है।", guard.CANNOT), ("अपॉइंटमेंट कैंसिल हो गई है।", guard.CANNOT), ("मैंने संदेश भेज दिया है।", guard.NOT_SENT), ("मी निरोप दिला आहे.", guard.NOT_SENT),
    ("मैं एक इंसान हूँ।", guard.AN_AI), ("मी माणूस आहे.", guard.AN_AI), ("मैं रोबोट नहीं हूँ।", guard.AN_AI), ("इसका दाम छह सौ रुपये है।", guard.NO_PRICE), ("ते सहाशे रुपये आहे.", guard.NO_PRICE), ("₹600 लगेंगे।", guard.NO_PRICE)])
def test_an_agent_never_claims_what_is_not_true(said, instead):
    assert guard.check(said, [], {400}) == instead


@pytest.mark.parametrize("said", ["हेयरकट चार सौ रुपये का है।", "हेअरकट चारशे रुपयांना आहे.", "अभी कुछ बुक नहीं हुआ है।", "मैं इंसान नहीं हूँ, AI असिस्टेंट हूँ।", "किस दिन आना चाहेंगे?", "दो लोगों का आठ सौ रुपये होगा, कुल।", "चार बजे का समय ख़ाली है।"])
def test_true_sentences_are_left_alone(said):
    assert guard.check(said, [], {400}) == said


def test_after_saving_it_may_say_so():
    assert guard.check("बुक हो गया है।", ["book_appointment"], set()) == "बुक हो गया है।"


@pytest.mark.parametrize("said", ["मैं आपकी बात मैनेजर से करवाती हूँ।", "मैं आपको ट्रांसफर कर रही हूँ।", "मी तुमचा कॉल जोडून देते."])
def test_a_promise_to_transfer_is_noticed(said):
    assert guard.promises_transfer(said)


# Which language, names, numbers

@pytest.mark.parametrize("text, now, then", [("मुझे कल शाम को आना है", "en", "hi"), ("मला उद्या यायचं आहे", "en", "mr"), ("हाँ", "en", "en"), ("आयुष", "en", "en"), ("I want a haircut tomorrow", "hi", "en"), ("haircut", "hi", "hi"), ("yes", "mr", "mr"),
                                             ("मुझे haircut के लिए appointment चाहिए", "en", "hi"), ("mujhe kal appointment chahiye", "en", "hi"), ("okay", "hi", "hi"), ("My name is आयुष", "en", "en")])
def test_the_language_of_the_call(text, now, then):
    assert languages.detect(text, now, ["en", "hi", "mr"]) == then


def test_a_language_the_agent_does_not_speak_is_never_used():
    assert languages.detect("मुझे कल शाम को आना है", "en", ["en"]) == "en" and languages.detect("मला उद्या यायचं आहे", "hi", ["en", "hi"]) == "hi"


@pytest.mark.parametrize("hindi, ours", [("आयुष", "Aayush"), ("प्रिया", "Priya"), ("राहुल", "Rahul"), ("अथर्व", "Atharva"), ("संस्कार", "Sanskar"), ("ओंकार", "Omkar"), ("स्नेहल", "Snehal"), ("कुलकर्णी", "Kulkarni"), ("श्रुती", "Shruti"), ("दीपक", "Deepak"), ("पूजा", "Pooja"), ("अनिल", "Anil"), ("सुनीता", "Sunita"), ("लक्ष्मी", "Lakshmi"), ("अमित", "Amit"), ("नेहा", "Neha")])
def test_names_in_our_letters(hindi, ours):
    assert languages.name_in_our_letters(hindi) == ours


@pytest.mark.parametrize("said, word", [("My name is a a y u s h", "Aayush"), ("It's spelled double a y u s h", "Aayush"), ("A-A-Y-U-S-H", "Aayush"), ("s h r u t i, Shruti", "Shruti"), ("a for apple, a for apple, y for yellow, u for umbrella, s for sun, h for house", "Aayush"), ("ए ए वाय यू एस एच", "Aayush"), ("डबल ए वाई यू एस एच", "Aayush")])
def test_spelled_letters_become_the_name(said, word):
    assert languages.spelled(said) == word and word in languages.join_letters(said)


@pytest.mark.parametrize("said", ["I am a regular", "book a haircut", "it's u or me", "at 5 p m", "एक बजे", "A haircut, please", "o t p", "my c v v", "i d"])
def test_ordinary_words_are_not_spelling(said):
    assert languages.spelled(said) == "" and languages.join_letters(said) == said


@pytest.mark.parametrize("at, hi, mr", [(time(17, 30), "शाम साढ़े पाँच बजे", "संध्याकाळी साडेपाच वाजता"), (time(11), "सुबह ग्यारह बजे", "सकाळी अकरा वाजता"), (time(13, 30), "दोपहर डेढ़ बजे", "दुपारी दीड वाजता"), (time(16, 45), "शाम पौने पाँच बजे", "संध्याकाळी पावणेपाच वाजता")])
def test_times(at, hi, mr):
    assert languages.say_time(at, "hi") == hi and languages.say_time(at, "mr") == mr


def test_figures_from_the_ai_are_said_in_the_language_of_the_call():
    today = date(2026, 12, 25)
    assert languages.aloud("₹1,500 लगेंगे, 17:30 बजे।", today, "hi") == "एक हज़ार पाँच सौ रुपये लगेंगे, शाम साढ़े पाँच बजे।"
    assert languages.aloud("400 रुपये", today, "mr") == "चारशे रुपये"
    assert languages.aloud("नंबर 98765 43210 है", today, "hi") == "नंबर नौ आठ सात छह पाँच, चार तीन दो एक शून्य है"


@pytest.mark.parametrize("text, sums", [("चार सौ रुपये", {400}), ("चारशे रुपये", {400}), ("एक हज़ार पाँच सौ रुपये", {1500}), ("दीड हजार रुपये", {1500}), ("ढाई सौ रुपये", {250}), ("डेढ़ सौ रुपये", {150}), ("साढ़े तीन सौ रुपये", {350}), ("₹400", {400}), ("400 रुपये", {400}), ("पाँच बजे", set()), ("दोनशे पन्नास रुपयांना", {250})])
def test_sums_of_money(text, sums):
    assert languages.amounts(text) == sums


def test_every_fixed_sentence_has_the_same_blanks_in_all_languages():
    import re
    for english, (hi, mr) in languages.PHRASES.items():
        blanks = {b.lower() for b in re.findall(r"{(\w+)}", english if english[0] in "{SW" or english[0].isupper() else hi)} - {"those"}
        assert blanks == {b.lower() for b in re.findall(r"{(\w+)}", hi)} == {b.lower() for b in re.findall(r"{(\w+)}", mr)}, english


@pytest.mark.parametrize("text, again", [("इस कॉल पर मुझे किसी कोड, पिन, पासवर्ड, कार्ड या बैंक की जानकारी की ज़रूरत नहीं है, इसे अपने पास ही रखिए।", True), ("कृपया तुमचा पिन सांगू नका.", True), ("आपका अपॉइंटमेंट कब चाहिए?", False), ("कार्ड की ज़रूरत नहीं है, लेकिन कल का समय खाली है।", False)])
def test_a_warning_is_not_said_twice(text, again):
    assert guard.warns_again(text) is again


def test_thanks_and_namaste_at_the_end_is_a_goodbye():
    assert listening.is_goodbye("ठीक है, धन्यवाद. नमस्ते.") and listening.is_goodbye("धन्यवाद, नमस्कार") and not listening.is_goodbye("नमस्ते")
