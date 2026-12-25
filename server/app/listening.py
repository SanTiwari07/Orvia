"""Decides, in plain code, whether a caller clearly said yes, said goodbye, asked for a person, asked what the agent is, or is angry."""
import re

from .languages import any_of, in_english, norm, words as every_word

_YES = set("yes yeah yep yup yess sure ok okay correct right perfect absolutely definitely haan han please confirm confirmed".split())
_STARTS_YES = _YES - {"please", "right"}
_FILLER = set("please thanks thank you that's thats that is it's its it the a an go ahead do book sounds good great fine lovely ji sir madam so and i am i'm all for me at on in of with works brilliant".split())
_NO = set("no nothing not nope don't dont never wait but actually instead or".split())
_BYE = set("bye goodbye byebye".split())
_PLAIN_YES = _YES & set("yes yeah yep yup yess correct haan definitely absolutely confirm confirmed".split())  # "okay, bye" is not a yes
_DONE = set("no nope all it nothing namaste".split())
_POLITE = _FILLER - set("book on at in with".split()) | _YES | _DONE | _BYE | set("very much then now grand cheers else done nice day evening one too been helpful oh well alright".split())


def _words(text: str) -> list[str]:
    """Hindi and Marathi words come back as what they mean. One we don't know stays as it is, so it is never taken for a yes."""
    return in_english(text.lower().replace("’", "'"))


def is_clear_yes(text: str, read_back: str = "") -> bool:
    """True only when every word is agreement, politeness, or a detail that was just read back."""
    words = _words(text)
    if not words or _NO & set(words) or _BYE & set(words) and not _PLAIN_YES & set(words):
        return False
    agreed = _STARTS_YES & set(words) or re.search(r"\b(that's|thats|that is) (right|correct)\b|\b(go ahead|book it|please do|sounds good)\b", " ".join(words))
    return bool(agreed) and all(w in _YES or w in _FILLER or w in _BYE or w in _words(read_back) for w in words)


def is_goodbye(text: str, offered: bool = False) -> bool:
    """True when the caller only says goodbye. "That's all" counts too, if they were just asked whether there is anything else."""
    words = set(_words(re.sub(r"\bgood bye\b", "goodbye", text, flags=re.I)))
    return bool(words & _BYE or offered and words & _DONE) and words <= _POLITE and not text.rstrip().endswith("?")


_NODS = re.compile(r"(?:\W*\b(?:u+h+\W?h+u+h+|u+h+|m+\W?h+m+|m+h*m*|h+m+|a+h+|o+h+|yeah|yep|yup|yes|ok|okay|right|sure|alright|cool|i see|got it|go on|ac+h+a+|ha+n|ji|th[ei]+k hai)\b)+\W*", re.I)


_NODS_IN = set(norm("हाँ हा हूँ हो होय हम्म हम्म्म अच्छा ठीक है आहे जी ओके बरं बर बरोबर सही ok okay yes yeah").split())


def is_nod(text: str) -> bool:
    """Words that only mean 'I'm listening, go on'."""
    said = every_word(text)
    return bool(_NODS.fullmatch(text)) or bool(said) and all(w in _NODS_IN for w in said)


_REFUSES_PERSON = re.compile(r"\b(don't|do not|no) (need|want|have) to (talk|speak)\b(?! (?:to|with) (?:a|this|your) (?:machine|robot|computer|bot|recording)\b)", re.I)
_PERSON = re.compile(
    r"\b(talk|speak|chat) (to|with) (someone|somebody|a (real |actual )?(person|human)|an? (agent|operator)|the (owner|manager|boss)|your (manager|boss))\b"
    r"|\b(real|actual) (person|human)\b|\b(want|need|get me|give me) (a|the) (human|person|manager|owner|operator)\b"
    r"|\b(talk|speak|talking|speaking) (to|with) (a|this|your) (machine|robot|computer|bot|recording)\b|\b(want|need|get me|give me) (a|the) (real )?person\b"
    r"|\bput me (through|on to)\b|\b(transfer|connect) me\b|\bis there (a|any) (human|person)\b", re.I)


_SOMEONE = "(?:किसी|इंसान|आदमी|व्यक्ति|मैनेजर|मालिक|ओनर|स्टाफ|सुपरवाइजर|असली इंसान|insaan|insan|manager|owner|malik)"
_PERSON_IN = any_of(f"{_SOMEONE} (?:से|के साथ|से ही|se) (?:बात|baat)", "(?:माणसाशी|माणसांशी|मॅनेजरशी|मॅनेजर शी|मालकाशी|मालकांशी|मालकिणीशी|व्यक्तीशी|कोणाशी|कोणाशी तरी|कुणाशी|कुणाशी तरी)(?: थेट)? (?:बोल[\u0900-\u097f]*)", "(?:मालकांना|मॅनेजरला|मॅनेजरना|माणसाला|मैनेजर को|मालिक को) (?:फोन|फ़ोन) (?:द्या|दीजिए|दो)", "बात (?:कराओ|करवाओ|कराइए|करवाइए|करा दो|करवा दो)", "(?:कॉल )?(?:ट्रांसफर|ट्रान्सफर) (?:करो|करा|कर दो|कर दीजिए)")
_REFUSES_IN = any_of("से बात नहीं", "बोलायचं नाही")


def wants_person(text: str) -> bool:
    theirs = norm(text)
    return bool(_PERSON.search(text)) and not _REFUSES_PERSON.search(text) or bool(_PERSON_IN.search(theirs)) and not _REFUSES_IN.search(theirs)


_CALM = re.compile(r"\b(not|isn't|aren't|never) (\w+ )?(angry|upset|furious|complaining)\b", re.I)
_ANGRY = re.compile(
    r"\b(angry|furious|livid|fed up|sick of (this|you)|ridiculous|unacceptable|outrageous|disgusting|disgraceful|pathetic|useless|how dare you)\b"
    r"|\b(second|third|fourth|fifth|tenth|hundredth) time i('ve| have) (called|rung|phoned|asked)\b|\bcalled (two|three|four|five|several|so many|\d+) times\b"
    r"|\b(nobody|no one|no-one)( ever)? (rings?|rang|calls?|called|phones?|phoned|gets?|got) (me )?back\b|\b(not|isn't) good enough\b"
    r"|\b(is|was|are|were) (absolutely |so |really )?(terrible|awful|horrible|rubbish|a joke|the worst)\b"
    r"|\b(make|file|register|have) a (formal )?complaint\b|\bwaste of (my )?time\b|\b(bloody|damn|bullshit|fuck\w*|shit)\b", re.I)


_ANGRY_IN = any_of("बकवास|घटिया|वाहियात|बेहूदा|फालतू|फालतूपणा|मूर्ख|निकम्मे|भंगार", "(?:बहुत )?गुस्सा (?:आ|हूँ)|गुस्से में", "(?:शिकायत|कंप्लेंट|तक्रार) (?:करनी|करना|करूँगा|करूँगी|करायची|करणार)", "कितनी बार|कितीदा|किती वेळा", "कोई (?:फोन|कॉल) नहीं (?:उठाता|करता|उठा रहा)|कोणी (?:फोन|कॉल) (?:उचलत|करत) नाही", "हद हो गई|मजाक बना रखा|परेशान हो (?:गया|गई)|वैतागलो|वैतागले|वैताग आला|राग आला|संताप[\u0900-\u097f]*", "समय बर्बाद|वेळ वाया", "bakwas|ghatiya|faltu")


def sounds_angry(text: str) -> bool:
    if _ANGRY_IN.search(norm(text)):
        return True
    return bool(_ANGRY.search(text.replace("’", "'"))) and not _CALM.search(text.replace("’", "'"))


_BEING = r"(?:just )?(?:a |an )?(?:(?:real|actual|live|human|automated) )*(?:person|human|human being|robot|bot|machine|computer|recording|ai|voicemail)"
_ASKS_AI = re.compile(rf"\b(?:are you|is this|is that|you're not|you are not|am i (?:talking|speaking|chatting) (?:to|with)) (?:(?:actually|really|even) )?(?:{_BEING}(?: or {_BEING}| or not)?|real|for real)"
                      r"(?=\W*$|\W*[.,?!]|\W+(?:and|because|or|i|i'm|can|get|there|here|please|then|are|right)\b)(?:\W+are you\b)?\W*", re.I)


_IS_IT = "(?:सच में |खरंच |खरे |असली |एक |real )*(?:इंसान|आदमी|औरत|रोबोट|मशीन|कंप्यूटर|रिकॉर्डिंग|एआई|AI|बॉट|माणूस|व्यक्ती|insaan|insan|robot|machine)"
_ASKS_AI_IN = any_of(f"(?:क्या |kya )?(?:आप|तुम|तू|तुम्ही|यह|हे|aap|tum) (?:कोई )?{_IS_IT}(?: (?:हैं|हो|है|आहात|आहेस|आहे|hain|ho|hai))?(?: (?:या|की|का|ya) {_IS_IT})?(?: (?:हैं|हो|है|आहात|आहेस|आहे|hain|ho|hai))?(?: (?:क्या|का|kya|ka))?", "(?:क्या )?मैं (?:किसी )?(?:मशीन|रोबोट|इंसान|एआई|AI|रिकॉर्डिंग) से बात कर रह[ाी] हूँ", "मी (?:मशीनशी|रोबोटशी|माणसाशी) बोलतोय? का")


def asks_if_ai(text: str) -> bool:
    return bool(_ASKS_AI.search(text.replace("’", "'")) or _ASKS_AI_IN.search(norm(text)))


def without_that_question(text: str) -> str:
    """What else the caller said, or nothing."""
    rest = _ASKS_AI.sub(" ", _ASKS_AI_IN.sub(" ", norm(text)) if _ASKS_AI_IN.search(norm(text)) else text.replace("’", "'")).strip(" ,.?!।")
    return "" if set(_words(rest)) <= set("wait hi hello hey sorry um uh oh so okay ok hang on hold but maya and".split()) else rest


_STARTS_ASKING = re.compile(r"(?:(?:wait|oh|um+|uh+|er+m?|sorry|and|okay|ok|so|but|just|hold on|hang on|also|first|before that|quick question|one (?:second|moment|thing))\W+)*(?:how|what|where|when|who|why|which|do|does|is|are|am|can|could|will|would)(?:'s)?\b", re.I)
_MAY_CHANGE = re.compile(r"\d|\b(?:no|nope|not|don't|instead|actually|chang\w*|make it|rather|different|another|other|cancel|forget|remove|add|move|book|later|earlier|sooner|before|after|until|free|available|how about|what about"
                         r"|today|tonight|tomorrow|morning|afternoon|evening|night|noon|midday|week\w*|month|(?:mon|tues|wednes|thurs|fri|satur|sun)days?|half past|quarter|o'clock|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)\b", re.I)


def only_asks(text: str) -> bool:
    """A question that cannot be a change to the request that was just read back, such as "how much is it?"."""
    text = text.replace("’", "'")
    return bool(_STARTS_ASKING.match(text)) and not _MAY_CHANGE.search(re.sub(r"\bbefore that\b|\bone (?:second|moment|thing)\b", "", text, flags=re.I))
