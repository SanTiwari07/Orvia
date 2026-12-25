"""Checks every sentence the AI wants to say, before it is spoken. The AI is not trusted to be honest."""
import re

from . import languages, private
from .languages import any_of
from .spoken import _ONES, _TENS

NOTHING_BOOKED = "Nothing is booked yet."
AN_AI = "I'm an AI assistant."
CANNOT = "I can't do that on this call, but I can take a message."
NOT_SENT = "I haven't passed anything on yet."
NO_PRICE = "I don't have a price for that, and I don't want to guess. I can take a message if that helps."
PRIVATE = "I don't need any codes, PINs, passwords, or card or bank details on this call, so please keep them to yourself."
STOP = "Please don't share that with me. I don't need any codes, PINs, passwords, or card or bank details. I haven't kept that."
_WARNS_IN = re.compile(r"(?:कोड|पिन|ओटीपी|OTP|पासवर्ड|कार्ड|बैंक|बँक|यह|हे|इसे)[^.।!?]*(?:ज़रूरत नहीं|जरूरत नहीं|मत बताइए|मत दीजिए|न बताएँ|न बताएं|पास ही रख|गरज नाही|सांगू नका|देऊ नका|जवळच ठेवा)", re.I)
_WARNS = re.compile(r"\b(?:don't|do not|never|can't|cannot|no need to|shouldn't|avoid)\b[^.!?]*\b(?:share|sharing|give|giving|read|say|tell|send|take|need|ask for|accept|keep)\b[^.!?]*\b(?:cards?|bank|codes?|pins?|otps?|passwords?|details|numbers?|that)\b", re.I)

_WHO = r"\b(?:you're|you are|you've been|that's|that is|it's|it is|i've|i have|we've|we have|booking is|appointment is|order is)\s+(?:\w+\s+){0,2}?"
_BOOKED = re.compile(_WHO + r"(?:booked|reserved|scheduled|rescheduled|confirmed|moved|all set)\b|\bsee you (?:on|at|then|tomorrow)\b", re.I)
_UNDONE = re.compile(_WHO + r"(?:cancelled|canceled|refunded)\b", re.I)
_SENT = re.compile(r"\b(?:i've|i have|we've)\s+(?:\w+\s+){0,1}?(?:passed|sent|logged|recorded|noted|raised|opened)\b", re.I)
_HUMAN = re.compile(r"\b(?:i'm|i am)\s+(?:(?:actually|really|definitely|indeed|just|very much)\s+)*(?:an?\s+)?(?:(?:real|actual|live)\s+)*(?:human|person)\b"
                    r"|\b(?:i'm|i am)\s+(?:not|definitely not)\s+(?:an?\s+)?(?:(?:real|actual)\s+)?(?:ai|robot|bot|machine|computer|automated|recording)\b", re.I)
_CONDITION = re.compile(r"\b(?:once|when|if|until|before|not|isn't|unless)\b[^,.;]*$", re.I)
_TRANSFER = re.compile(r"\b(?:i'll|i will|let me|i'm going to|i am going to|i'm|i can)\s+(?:\w+\s+){0,2}?(?:(?:transfer|transferring|connect|connecting)\s+(?:you|your call)|(?:put|putting)\s+(?:you|your call)\s+(?:through|on to))\b", re.I)

_TOTAL = re.compile(r"\b(?:total|together|altogether|in all|both|for (?:the )?(?:two|three|four|five|\d)\b)", re.I)

_VALUES = {w: i for i, w in enumerate(_ONES)} | {w: i * 10 for i, w in enumerate(_TENS) if w != "-"}
_LARGE = {"thousand": 1000, "lakh": 100_000, "million": 10**6, "crore": 10**7}
_NUMBER_WORD = "|".join([*_VALUES, "hundred", "thousand", "lakh", "crore", "million"])
_AMOUNT = re.compile(rf"(?:₹|\brs\.?|\binr|\$|£|€)\s*(\d[\d,]*)|\b(\d[\d,]*)\s*(?:rupees?|dollars?|pounds?|euros?|bucks)\b|\b((?:a[\s-]+)?(?:{_NUMBER_WORD})[\s-]+(?:(?:{_NUMBER_WORD}|and|a)[\s-]+){{0,14}})(?:rupees?|dollars?|pounds?|euros?|bucks)\b", re.I)


def _value(words: str) -> int:
    total = part = 0
    for w in re.findall(r"[a-z]+", words.lower()):
        if w == "a":
            part = part or 1
        elif w == "hundred":
            part = (part or 1) * 100
        elif w in _LARGE:
            total, part = total + (part or 1) * _LARGE[w], 0
        else:
            part += _VALUES.get(w, 0)
    return total + part


def amounts(text: str) -> set[int]:
    """Every sum of money in the text, in figures or in words."""
    if languages.is_indian(text):
        return languages.amounts(text) | {int((a or b).replace(",", "")) for a, b, _ in _AMOUNT.findall(text) if a or b} - {0}
    found = {int((a or b).replace(",", "")) if a or b else _value(c) for a, b, c in _AMOUNT.findall(text)}
    return found - {0}


# The same claims in Hindi and Marathi
_DID = "(?:गया|गई|गयी|गए|चुका|चुकी|चुके)"
_BOOKED_IN = any_of(f"(?:बुक|बुकिंग|पक्का|पक्की|कन्फर्म|कन्फ़र्म|तय|नक्की|अपॉइंटमेंट)(?: कन्फर्म| बुक| पक्की)? (?:हो {_DID}|लग गई|कर (?:दिया|दी|ली|लिया|चुकी)|(?:झाल|केल)[{languages.LETTER}]*)", "(?:समय|वेळ|अपॉइंटमेंट) (?:बदल|हलव)(?: दिया| दी| गई| गया|ला|ली|लं)[{}]*".format(languages.LETTER))
_UNDONE_IN = any_of(f"(?:कैंसिल|कॅन्सल|रद्द|रिफंड|रिफ़ंड|वापस|परत) (?:हो {_DID}|कर (?:दिया|दी|दिए)|(?:झाल|केल)[{languages.LETTER}]*)")
_SENT_IN = any_of(f"(?:संदेश|मैसेज|मेसेज|निरोप|शिकायत|तक्रार|बात|टीम को|टीमला)(?: आगे| पुढे| टीम को| टीमला)? (?:भेज (?:दिया|दी)|भेजा है|(?:पहुँचा|पहुंचा) (?:दिया|दी)|दे (?:दिया|दी)|दर्ज कर (?:दी|ली)|नोट कर (?:लिया|ली)|दिला|दिली|पाठवला|पाठवली|पोहोचवला|नोंदवली|नोंदवला)")
_HUMAN_IN = re.compile("|".join((any_of("(?:मैं|मी)(?: (?:एक|तो|सच में|खरंच|खरी|खरा|असली))* (?:इंसान|आदमी|औरत|व्यक्ति|व्यक्ती|माणूस|बाई) (?:हूँ|ही हूँ|आहे|च आहे)").pattern, any_of("(?:मैं|मी)(?: (?:एक|कोई|कोणी))* (?:AI|एआई|रोबोट|मशीन|कंप्यूटर|बॉट)(?: असिस्टेंट| असिस्टंट)? (?:नहीं|नाही|नाहीये)").pattern)), re.I)
_TRANSFER_IN = any_of("(?:बात|कॉल) (?:[{0}]+ ){{0,3}}?(?:करवा|करा|जोड)(?:ती|ता| देती| देता| रही| रहा|ऊन देते|ून देते|ून देतो)[{0}]*".format(languages.LETTER), "(?:ट्रांसफर|ट्रान्सफर|कनेक्ट|फॉरवर्ड) (?:कर (?:रही|रहा|देती|देता)|करती|करता|करते|करतो)", "जोडून (?:देते|देतो)")
_TOTAL_IN = any_of("कुल", "मिलाकर", "दोनों", "एकूण", "मिळून", "दोघांचे", "दोघांसाठी", "लोगों", "जणांसाठी")


def _claims(pattern: re.Pattern, sentence: str) -> bool:
    m = pattern.search(sentence)
    return bool(m) and not _CONDITION.search(sentence[: m.start()])


def warns_again(sentence: str) -> bool:
    """Only says once more what STOP has just said."""
    return bool(_WARNS.search(sentence.replace("’", "'")) or _WARNS_IN.search(sentence) and not re.search("लेकिन|पण ", sentence)) and not sentence.rstrip().endswith("?") and not re.search(r"\bbut\b", sentence, re.I)


def promises_transfer(sentence: str) -> bool:
    return bool(_TRANSFER_IN.search(languages.norm(sentence))) and not re.search("[?]|सकत|शकत", sentence) or _claims(_TRANSFER, sentence)


def check(sentence: str, saved: list[str], prices: set[int]) -> str:
    """The sentence itself when it is true, otherwise what to say instead."""
    said = sentence.replace("’", "'")
    theirs = languages.norm(sentence) if languages.is_indian(sentence) else ""
    if _HUMAN.search(said) or _HUMAN_IN.search(theirs):
        return AN_AI
    if _claims(_UNDONE, said) or _UNDONE_IN.search(theirs):
        return CANNOT
    if (_claims(_BOOKED, said) or _BOOKED_IN.search(theirs)) and not {"book_appointment", "change_appointment"} & set(saved):
        return NOTHING_BOOKED
    if (_claims(_SENT, said) or _SENT_IN.search(theirs)) and not {"take_message", "open_ticket"} & set(saved):
        return NOT_SENT
    known = set(prices)
    if _TOTAL.search(said) or _TOTAL_IN.search(theirs):  # "that's eight hundred rupees for two"
        known |= {p * n for p in prices for n in range(2, 11)} | {a + b for a in prices for b in prices}
    if amounts(said) - known:
        return NO_PRICE
    return sentence


_ABOUT_MONEY = re.compile(r"\b(?:cards?|bank|account|otp|pin|password|sms|text message)\b", re.I)
_THE_REST = re.compile(r"\b(?:what|which|read|tell|give|say|share|can|could|may|need)\b[^.?!]{0,300}\b(?:numbers?|digits|codes?|expiry|says)\b", re.I)
_IN_A_CALL = re.compile(r"\b(?:what|which|read|tell|give|say|need|have|can|could)\b[^.?!]{0,300}\b(?:that|the|this|your) code\b|\bwhat\b[^.?!]{0,300}\b(?:text|sms)\b[^.?!]{0,300}\bsays?\b|\b(?:take|have|get|need) your card\b(?! with)", re.I)
_ANOTHER_NUMBER = re.compile(r"\b(?:phone|mobile|order|booking|contact|call|flat|house|postal|zip|pin) ?(?:numbers?|codes?)\b", re.I)


def keep_private(text: str, before: str = "", refusal: str = PRIVATE) -> str:
    """Everything an agent says goes through this, whatever its job says. A sentence asking for a private detail is replaced."""
    out = []
    for sentence in re.split(r"(?<=[.?!।])\s+", text):
        previous = re.split(r"(?<=[.?!।])\s+", " ".join([before, *out]).strip())[-1]
        carries_on = _ABOUT_MONEY.search(previous) and _THE_REST.search(sentence) and not _ANOTHER_NUMBER.search(sentence) and previous not in PRIVATE and previous not in STOP
        if not private.asked_for(sentence) and not carries_on and not _IN_A_CALL.search(private.plain(sentence)):
            out.append(sentence)
        elif refusal not in " ".join([before, *out]):
            out.append(refusal)
    return " ".join(out).replace(private.HIDDEN, "a private detail")
