"""Hindi and Marathi next to English: which one a caller speaks, our fixed sentences in each, and how numbers, times and dates are said.

Everything that has to be exactly right on a call is written here by hand. The AI only writes the small talk.
"""
import re
import unicodedata
from datetime import date, time

LANGUAGES = {"en": "English", "hi": "Hindi", "mr": "Marathi"}
LOCALE = {"en": "en-IN", "hi": "hi-IN", "mr": "mr-IN"}
LETTER = "\u0900-\u0963\u0966-\u097f"  # Devanagari without its full stops
WORD = re.compile(rf"[\w'{LETTER}]+")
_INDIAN = re.compile(rf"[{LETTER}]")


def norm(text: str) -> str:
    """One spelling for words that are written in several ways, such as हाँ and हां."""
    text = unicodedata.normalize("NFC", text).replace("\u0901", "\u0902")
    return re.sub("[\u093c\u200c\u200d]", "", text)


def words(text: str) -> list[str]:
    return WORD.findall(norm(text).lower())


def _set(text: str) -> set[str]:
    return set(norm(text).split())


def any_of(*parts: str) -> re.Pattern:
    """Whole words or phrases in Devanagari or our own letters. \\b does not work inside Devanagari."""
    return re.compile(rf"(?<![\w{LETTER}])(?:{norm('|'.join(parts))})(?![\w{LETTER}])", re.I)


# Which language ------------------------------------------------------------------------------------

_HI = _set("हैं हूँ मुझे मुझको चाहिए क्या कब कहाँ कैसे कैसी कैसा मेरा मेरी मेरे आपका आपकी आपके कल परसों शाम सुबह दोपहर रात बजे करना करनी करने करवाना करवानी कटवाने कटवाना कटवानी बात हुआ हुई किया बताइए बताओ बताइये दीजिए दीजिये और लेकिन मगर के लिए को से में का की कितना कितने कितनी आप मैं हम"
           " यह वह ये वो रहा रही रहे था थी थे सकता सकती सकते होगा होगी किसी कोई कुछ अभी बाद पहले वाला वाली बहुत इंसान चाहता चाहती बोल सुनिए भाई हेलो अपना अपनी लेना देना आना जाना")
_MR = _set("आहे आहेत आहात आहेस मला पाहिजे हवं हवे हवी हवा काय कधी कुठे कसं कशी कसे माझं माझे माझी माझा तुमचं तुमचे तुमची तुमचा होय उद्या परवा संध्याकाळी सकाळी दुपारी रात्री वाजता करायचं करायची करायचे कापायचे कापायचं बोलायचं झालं झाली केलं चालेल सांगा द्या आणि पण साठी किती तुम्ही मी"
           " आम्ही ठेवतो ठेवते येईल येतो येते नको नकोय होतं होती शकतो शकते शकता कोणी कोण काही आता नंतर माणसाशी माणूस घ्यायची घ्यायचं हवंय का बोलायला त्या हे ते नाव")
_HI_LATIN = set("mujhe mujhko chahiye kya kab kahan kahaan kaise mera meri mere aapka aapki aapke kal parso shaam subah baje karna karni karwana karwani katwana katwane baat hain hoon bataiye batao kitna kitne kitni aap hum raha rahi lena liye nahi nahin kisi".split())
_MR_LATIN = set("mala majha maza majhi majhe ahe aahe ahet nako pahije havay kiti udya parva sandhyakali sakali vajta karaycha karaychi karaychay bolaycha bolaychay kapayche kapayche tumhi aamhi chalel sanga kadhi kuthe".split())
_EN = set("i i'm i'd my me we you your the a an is are was it it's to for of on at in and or but can could would want need like please what when where how much do does have book tomorrow today name number make change with not this that there from".split())
_EITHER = _set("हाँ हा हो जी ठीक है नहीं नाही अच्छा बरं बरोबर सही ओके ओह हम्म धन्यवाद शुक्रिया नमस्ते नमस्कार बाय आज")


def detect(text: str, now: str, allowed: list[str]) -> str:
    """The language of these words. A name, a "yes" or a stray word never changes the language of the call."""
    said = words(text)
    hindi = sum(w in _HI or w in _HI_LATIN for w in said)
    marathi = sum(w in _MR or w in _MR_LATIN for w in said)
    english = sum(w in _EN for w in said)
    if not hindi and not marathi:
        plain_english = english >= 2 and len(said) >= 3
        return "en" if plain_english and "en" in allowed else now
    if english > hindi + marathi:
        return "en" if "en" in allowed else now
    found = "mr" if marathi > hindi else "hi" if hindi > marathi else now if now != "en" else "hi"
    if found in allowed:
        return found
    other = {"mr": "hi", "hi": "mr"}[found]  # they understand each other better than English
    return other if other in allowed and now != "en" else now


# Names ---------------------------------------------------------------------------------------------

_CONSONANTS = dict(zip("कखगघङचछजझञटठडढणतथदधनपफबभमयरलवशषसहळ", "k kh g gh n ch chh j jh n t th d dh n t th d dh n p ph b bh m y r l v sh sh s h l".split()))
_VOWELS = dict(zip("अआइईउऊऋएऐओऔऑ", "a aa i i u oo ru e ai o au o".split()))
_SIGNS = dict(zip("ािीुूृेैोौॉ", "a i i u oo ru e ai o au o".split()))


def _latin(word: str) -> str:
    out: list[str] = []
    letters = norm(word)
    vowel = lambda s: bool(s) and s[-1].lower() in "aeiou"  # noqa: E731
    for i, c in enumerate(letters):
        after = letters[i + 1: i + 2]
        if c in _CONSONANTS:
            sound = "w" if c == "व" and letters[i - 1: i] == "्" and letters[i - 2: i - 1] in ("श", "स", "ख") else _CONSONANTS[c]
            out.append(sound)
            if after not in _SIGNS and after != "्":
                out.append("A")  # the unwritten a, which is often silent
        elif c in _VOWELS:
            out.append(_VOWELS[c] if c != "आ" or i == 0 else "a")
        elif c in _SIGNS:
            out.append("ee" if c == "ी" and i < len(letters) - 1 and not any(vowel(o) for o in out) else _SIGNS[c])
        elif c == "ं":
            out.append("m" if after and after in "पबभम" or letters[:i] == "ओ" else "n")
        elif c not in "्ः":
            out.append(c)
    next_vowel = lambda i: vowel(out[i]) and (out[i] != "A" or len(out) > i + 2 and not vowel(out[i + 1]) and not vowel(out[i + 2]) and bool(out[i + 2]))  # noqa: E731
    for i in range(len(out) - 1, 0, -1):  # silent at the end, and between a vowel sound and another syllable
        cluster = i >= 2 and not vowel(out[i - 2]) if i >= 2 else True
        if out[i] == "A" and (i == len(out) - 1 and not cluster or 2 < i < len(out) - 2 and vowel(out[i - 2]) and out[i + 1] != "A" and next_vowel(i + 2)):
            out[i] = ""
    return "".join(out).lower()


def in_our_letters(text: str) -> str:
    """Names the listener wrote in Devanagari, in the letters the business uses: आयुष becomes Aayush."""
    known = _HI | _MR | _EITHER
    return re.sub(rf"[{LETTER}]+", lambda m: m[0] if norm(m[0]) in known else _latin(m[0]).capitalize(), text)


def name_in_our_letters(name: str) -> str:
    return re.sub(rf"[{LETTER}]+", lambda m: _latin(m[0]).capitalize(), name)


_LETTER_NAMES = {norm(k): v for k, v in zip("ए बी सी डी ई एफ जी एच आई जे के एल एम एन ओ पी क्यू आर एस टी यू वी डब्ल्यू एक्स वाई ज़ेड वाय झेड एफ़".split(), "abcdefghijklmnopqrstuvwxyzyzf")}
_ONE_LETTER = rf"(?:[a-z]|{'|'.join(sorted(_LETTER_NAMES, key=len, reverse=True))})(?![\w'{LETTER}])"
_SPELLING = re.compile(rf"(?<![\w'{LETTER}])(?:(?:double|triple|डबल|ट्रिपल)\s+)?{_ONE_LETTER}(?:\s+(?:for|as in|फॉर)\s+[\w{LETTER}]+)?(?:[\s,.\-]+(?:and\s+)?(?:(?:double|triple|डबल|ट्रिपल)\s+)?{_ONE_LETTER}(?:\s+(?:for|as in|फॉर)\s+[\w{LETTER}]+)?)+", re.I)
_SPELLED_PIECE = re.compile(rf"(?:(double|triple|डबल|ट्रिपल)\s+)?({_ONE_LETTER})(?:\s+(?:for|as in|फॉर)\s+[\w{LETTER}]+)?", re.I)
_NOT_NAMES = set("otp cvv cvc upi pan atm sms usa ifsc iban".split())


def _word(run: str) -> str:
    out = ""
    for times, letter in _SPELLED_PIECE.findall(run):
        out += _LETTER_NAMES.get(letter, letter).lower() * {"": 1, "double": 2, "डबल": 2}.get(times.lower(), 3)
    return out.capitalize() if len(out) >= 3 and re.search("[aeiouy]", out) and out not in _NOT_NAMES else ""


def _run(m: re.Match) -> tuple[str, str]:
    """The letters, and an "a" after the only comma that belongs to what comes next: "a a y u s h, a haircut"."""
    end = re.search(r"[,.]\s*[ai]$", m[0], re.I)
    return (m[0][: end.start()], m[0][end.start():]) if end and len(re.findall("[,.]", m[0])) == 1 else (m[0], "")


def join_letters(text: str) -> str:
    """"A a y u s h" becomes "Aayush"."""
    clean = norm(text)
    joined = _SPELLING.sub(lambda m: _word(_run(m)[0]) + _run(m)[1] if _word(_run(m)[0]) else m[0], clean)
    return joined if joined != clean else text


def spelled(text: str) -> str:
    """The word the caller spelled out, or nothing."""
    return next(filter(None, (_word(_run(m)[0]) for m in _SPELLING.finditer(norm(text)))), "")


# Numbers, times, dates and money -------------------------------------------------------------------

_N = {
    "hi": ("शून्य एक दो तीन चार पाँच छह सात आठ नौ दस ग्यारह बारह तेरह चौदह पंद्रह सोलह सत्रह अठारह उन्नीस बीस इक्कीस बाईस तेईस चौबीस पच्चीस छब्बीस सत्ताईस अट्ठाईस उनतीस तीस इकतीस बत्तीस तैंतीस चौंतीस पैंतीस छत्तीस सैंतीस अड़तीस उनतालीस चालीस"
           " इकतालीस बयालीस तैंतालीस चौवालीस पैंतालीस छियालीस सैंतालीस अड़तालीस उनचास पचास इक्यावन बावन तिरपन चौवन पचपन छप्पन सत्तावन अट्ठावन उनसठ साठ इकसठ बासठ तिरसठ चौंसठ पैंसठ छियासठ सड़सठ अड़सठ उनहत्तर सत्तर इकहत्तर बहत्तर तिहत्तर चौहत्तर पचहत्तर"
           " छिहत्तर सतहत्तर अठहत्तर उन्यासी अस्सी इक्यासी बयासी तिरासी चौरासी पचासी छियासी सत्तासी अट्ठासी नवासी नब्बे इक्यानवे बानवे तिरानवे चौरानवे पचानवे छियानवे सत्तानवे अट्ठानवे निन्यानवे").split(),
    "mr": ("शून्य एक दोन तीन चार पाच सहा सात आठ नऊ दहा अकरा बारा तेरा चौदा पंधरा सोळा सतरा अठरा एकोणीस वीस एकवीस बावीस तेवीस चोवीस पंचवीस सव्वीस सत्तावीस अठ्ठावीस एकोणतीस तीस एकतीस बत्तीस तेहेतीस चौतीस पस्तीस छत्तीस सदतीस अडतीस एकोणचाळीस चाळीस"
           " एक्केचाळीस बेचाळीस त्रेचाळीस चव्वेचाळीस पंचेचाळीस सेहेचाळीस सत्तेचाळीस अठ्ठेचाळीस एकोणपन्नास पन्नास एक्कावन्न बावन्न त्रेपन्न चोपन्न पंचावन्न छप्पन्न सत्तावन्न अठ्ठावन्न एकोणसाठ साठ एकसष्ट बासष्ट त्रेसष्ट चौसष्ट पासष्ट सहासष्ट सदुसष्ट अडुसष्ट एकोणसत्तर"
           " सत्तर एक्काहत्तर बाहत्तर त्र्याहत्तर चौऱ्याहत्तर पंच्याहत्तर शहात्तर सत्त्याहत्तर अठ्ठ्याहत्तर एकोणऐंशी ऐंशी एक्क्याऐंशी ब्याऐंशी त्र्याऐंशी चौऱ्याऐंशी पंच्याऐंशी शहाऐंशी सत्त्याऐंशी अठ्ठ्याऐंशी एकोणनव्वद नव्वद एक्क्याण्णव ब्याण्णव त्र्याण्णव चौऱ्याण्णव"
           " पंच्याण्णव शहाण्णव सत्त्याण्णव अठ्ठ्याण्णव नव्व्याण्णव").split(),
}
VALUE = {norm(w): i for lang in ("mr", "hi") for i, w in enumerate(_N[lang])} | {norm(w): v for w, v in {"छः": 6, "छे": 6, "छ": 6, "ज़ीरो": 0, "झिरो": 0, "झीरो": 0, "शुन्य": 0, "पंधरा": 15, "वन": 1, "टू": 2, "थ्री": 3, "फोर": 4, "फाइव": 5, "फाईव्ह": 5, "सिक्स": 6, "सेवन": 7, "सेव्हन": 7, "एट": 8, "नाइन": 9, "नाईन": 9}.items()}
_BIG = {"hi": ((10**7, "करोड़"), (10**5, "लाख"), (1000, "हज़ार")), "mr": ((10**7, "कोटी"), (10**5, "लाख"), (1000, "हजार"))}
_DAYS = {"hi": "सोमवार मंगलवार बुधवार गुरुवार शुक्रवार शनिवार रविवार".split(), "mr": "सोमवारी मंगळवारी बुधवारी गुरुवारी शुक्रवारी शनिवारी रविवारी".split()}
_MONTHS = {"hi": "जनवरी फ़रवरी मार्च अप्रैल मई जून जुलाई अगस्त सितंबर अक्टूबर नवंबर दिसंबर".split(), "mr": "जानेवारी फेब्रुवारी मार्च एप्रिल मे जून जुलै ऑगस्ट सप्टेंबर ऑक्टोबर नोव्हेंबर डिसेंबर".split()}
_MONEY = {"INR": "रुपये", "USD": "डॉलर", "GBP": "पाउंड", "EUR": "यूरो"}


def say_number(n: int, lang: str) -> str:
    if n < 100:
        return _N[lang][n]
    if n < 1000:
        hundreds, rest = divmod(n, 100)
        first = f"{_N['hi'][hundreds]} सौ" if lang == "hi" else "शंभर" if n == 100 else f"{_N['mr'][hundreds]}शे"
        return first + (f" {_N[lang][rest]}" if rest else "")
    size, word = next((s, w) for s, w in _BIG[lang] if n >= s)
    many, rest = divmod(n, size)
    return f"{say_number(many, lang)} {word}" + (f" {say_number(rest, lang)}" if rest else "")


def _part(hour: int, lang: str) -> str:
    names = {"hi": ("सुबह", "दोपहर", "शाम", "रात"), "mr": ("सकाळी", "दुपारी", "संध्याकाळी", "रात्री")}[lang]
    return names[0 if 4 <= hour < 12 else 1 if 12 <= hour < 16 else 2 if 16 <= hour < 20 else 3]


def clock(at: time, lang: str) -> str:
    """The time without the word for "at": साढ़े पाँच, or साडेपाच."""
    hour, name = at.hour % 12 or 12, lambda h: _N[lang][h % 12 or 12]  # noqa: E731
    if at.minute == 0:
        return name(hour)
    if at.minute == 30:
        special = {"hi": {1: "डेढ़", 2: "ढाई"}, "mr": {1: "दीड", 2: "अडीच"}}[lang]
        return special.get(hour) or (f"साढ़े {name(hour)}" if lang == "hi" else f"साडे{name(hour)}")
    if at.minute == 15:
        return f"सवा {name(hour)}" if hour != 1 or lang == "mr" else "सवा एक"
    if at.minute == 45:
        return f"पौने {name(hour + 1)}" if lang == "hi" else f"पावणे{name(hour + 1)}"
    return ""


def say_time(at: time, lang: str, part: bool = True) -> str:
    first = f"{_part(at.hour, lang)} " if part else ""
    if short := clock(at, lang):
        return f"{first}{short} {'बजे' if lang == 'hi' else 'वाजता'}"
    hour, minutes = _N[lang][at.hour % 12 or 12], _N[lang][at.minute]
    return f"{first}{hour} बजकर {minutes} मिनट पर" if lang == "hi" else f"{first}{hour} वाजून {minutes} मिनिटांनी"


def say_date(day: date, today: date, lang: str, full: bool = False) -> str:
    away = (day - today).days
    if not full and away in (0, 1):
        return ("आज", "कल" if lang == "hi" else "उद्या")[away]
    if not full and 1 < away < 7:
        return _DAYS[lang][day.weekday()] + (" को" if lang == "hi" else "")
    return f"{_DAYS[lang][day.weekday()]}, {say_number(day.day, lang)} {_MONTHS[lang][day.month - 1]}{' को' if lang == 'hi' else 'ला'}"


def say_money(amount: int, currency: str, lang: str) -> str:
    return f"{say_number(amount, lang)} {_MONEY[currency]}"


def say_digits(digits: str, lang: str) -> str:
    return " ".join(_N[lang][int(d)] for d in digits)


_DIAL = re.compile(r"(?<![\w:.,])([01]?\d|2[0-3])[:.]([0-5]\d)(?![\w:])(?:\s*(?:बजे|वाजता))?")
_PHONE = re.compile(r"(?<![\w,.])(?:\+?91[ -]?)?(\d{5})[ -]?(\d{5})(?!\w)")
_FIGURES = re.compile(r"(₹|\brs\.?\s?)?\s?(?<![\w.])(\d{1,3}(?:,\d{2,3})+|\d{1,9})(?![\w:]|[.,]\d)", re.I)


def aloud(text: str, today: date, lang: str) -> str:
    """Figures the AI wrote, in words."""
    if not re.search(r"\d", text):
        return text

    def day(m: re.Match) -> str:
        try:
            return say_date(date(*map(int, m.groups())), today, lang, full=True)
        except ValueError:
            return m[0]

    def figures(m: re.Match) -> str:
        said = say_number(int(m[2].replace(",", "")), lang)
        return f"{' ' if m[0][0].isspace() else ''}{said}{' ' + _MONEY['INR'] if m[1] else ''}"

    text = re.sub(r"(?<![\w-])(\d{4})-(\d\d)-(\d\d)(?![\w-])", day, text)
    text = _PHONE.sub(lambda m: f"{say_digits(m[1], lang)}, {say_digits(m[2], lang)}", text)
    text = _DIAL.sub(lambda m: say_time(time(int(m[1]), int(m[2])), lang, part=int(m[1]) > 12), text)
    return _FIGURES.sub(figures, text)


_SHORT = {norm(w): v for w, v in {"साढ़े": 0.5, "साडे": 0.5, "सवा": 0.25, "सव्वा": 0.25, "पौने": -0.25, "पावणे": -0.25}.items()}
_WHOLE = {norm(w): v for w, v in {"डेढ़": 1.5, "दीड": 1.5, "ढाई": 2.5, "अडीच": 2.5}.items()}
_TIMES = {norm(w): v for w, v in {"हज़ार": 1000, "लाख": 100_000, "करोड़": 10**7, "कोटी": 10**7}.items()}


def amounts(text: str) -> set[int]:
    """Every sum of money that is said in Hindi or Marathi."""
    found: set[int] = set()
    clean = re.sub(r"(?<=\d),(?=\d)", "", norm(text).lower())
    found |= {int(n) for n in re.findall(r"₹\s?(\d{1,12})(?!\d)", clean)}
    total = hundreds = small = extra = 0.0
    any_yet = False
    for w in re.findall(rf"[\w{LETTER}]+", clean):
        hundred = re.fullmatch(rf"([{LETTER}]+)शे", w)
        if w in _SHORT:
            extra, any_yet = _SHORT[w], True
        elif w in _WHOLE:
            small, any_yet = _WHOLE[w], True
        elif w in VALUE or w.isdecimal() and len(w) <= 12:
            small, extra, any_yet = (VALUE[w] if w in VALUE else int(w)) + extra, 0, True
        elif w == "सौ":
            hundreds, small, extra, any_yet = (small or 1 + extra) * 100, 0, 0, True
        elif w == "शंभर":
            hundreds, any_yet = 100, True
        elif hundred and (hundred[1] in VALUE or hundred[1] in _WHOLE):
            hundreds, small, any_yet = (VALUE.get(hundred[1]) or _WHOLE[hundred[1]]) * 100, 0, True
        elif w in _TIMES:
            total, hundreds, small, extra, any_yet = total + (hundreds + small or 1 + extra) * _TIMES[w], 0, 0, 0, True
        else:
            if any_yet and re.match("रुप|रू|डॉलर|rupee|rs", w):
                found.add(round(total + hundreds + small))
            total = hundreds = small = extra = 0.0
            any_yet = False
    return found - {0}


# Private details, for the rules in private.py. Only these words and numbers are turned into English --------

_PRIVATE_WORDS = [(any_of(theirs), ours) for theirs, ours in (
    ("(?:पिन|पोस्टल|कूपन|डिस्काउंट|ऑफर|ऑफ़र|प्रोमो|ड्रेस|बार)\\s?कोड", "pincode"), ("ओ\\s?टी\\s?पी|वन टाइम पासवर्ड|कोड|कोडचा|कोडची|ओटीपीचा", "otp"), ("सी\\s?वी\\s?वी|सीव्हीव्ही", "cvv"), ("पिन|पिनचा", "pin"), ("पासवर्ड|पासवर्डचा", "password"), ("(?:आधार|आधारचा)(?: कार्ड)?", "aadhaar number"), ("पैन कार्ड|पॅन कार्ड", "pan card"),
    ("(?:कार्ड|कार्डाचा|कार्डचा)(?: (?:का|चा|पर लिखा|वरचा))? (?:नंबर|नम्बर|क्रमांक|डिटेल|डिटेल्स)", "card number"), ("कार्ड|कार्डाचा|कार्डचा", "card"), ("एक्सपायरी", "card expiry date"), ("(?:बैंक|बँक|बँकेचा|बँकेचे)(?: का| की| के)? (?:खाता|खाते|अकाउंट|डिटेल|डिटेल्स|जानकारी|माहिती)(?: नंबर)?", "bank account"),
    ("(?:खाता|खाते|अकाउंट) (?:नंबर|क्रमांक)", "account number"), ("डबल", "double"), ("ट्रिपल", "triple"))]


def private_words(text: str) -> str:
    if not _INDIAN.search(text):
        return text
    text = norm(text)
    for pattern, ours in _PRIVATE_WORDS:
        text = pattern.sub(ours, text)
    return re.sub(rf"[{LETTER}]+", lambda m: str(VALUE[m[0]]) if m[0] in VALUE else m[0], text)


def is_indian(text: str) -> bool:
    return bool(_INDIAN.search(text))


# What a short answer means, for the rules in listening.py. Any word that is not here counts as unknown, and an unknown word is never a yes

_PHRASES = [(any_of(theirs), ours) for theirs, ours in (
    ("कर (?:दो|दीजिए|दीजिये|दें|दे|दीजिएगा)|कर लीजिए|कर लो|करो|करें|करा|करून (?:टाका|द्या|टाक)|कर देना|कीजिए|करिए|करूया|kar do|kar dijiye|karo|kara", "go ahead"),
    ("(?:धन्यवाद|शुक्रिया|थैंक यू|थँक यू|आभारी आहे)[,.।]? ?(?:जी )?(?:नमस्ते|नमस्कार)", "thanks bye"),
    ("(?:फ़ोन|फोन) (?:रखता|रखती|ठेवतो|ठेवते)(?: (?:हूँ|आहे))?|रखता हूँ|रखती हूँ|ठेवतो|ठेवते|अलविदा|बाय बाय|बाय", "bye"), ("ठीक है|ठीक आहे|theek hai|thik hai|thik aahe", "okay"),
    ("इतना ही(?: (?:था|है|चाहिए था))?|इतकंच|इतकेच|एवढंच|एवढेच|बस", "nothing"), ("कुछ नहीं|काही नाही|और कुछ नहीं|अजून काही नाही|kuch nahi|kahi nahi", "nothing no"), ("थैंक यू|थॅंक यू|थँक यू|थैंक्स|धन्यवाद|शुक्रिया|आभारी आहे|आभार|dhanyavaad|dhanyawad|shukriya", "thanks"))]
_MEANS = {norm(k): v for ours, theirs in {
    "yes": "हाँ हा होय हो बिल्कुल बिलकुल जरूर नक्की येस हाँजी ho hoy bilkul", "correct": "सही बरोबर करेक्ट sahi barobar", "okay": "ठीक ओके चलेगा चालेल चलेल पक्का chalega chalel", "ji": "जी सर मैडम मॅडम भाई भैया प्लीज कृपया", "book": "बुक बुकिंग",
    "is": "है आहे हैं hai aahe ahe", "that": "यह ये वह वो हे ते yeh ye", "good": "अच्छा बढ़िया छान बरं बर चला चलो मस्त achha accha", "no": "नहीं ना नाही नको नकोय नाहीये मत नका न nahi nahin nako naahi", "wait": "रुको रुकिए रुकिये थांबा थांब", "but": "लेकिन मगर पर पण lekin magar pan", "namaste": "नमस्ते नमस्कार namaste namaskar"}.items() for k in theirs.split()
          for v in [ours]}


def in_english(text: str) -> list[str]:
    """Only for deciding what a short answer means."""
    text = norm(text)
    for pattern, ours in _PHRASES:
        text = pattern.sub(ours, text)
    return [_MEANS.get(w, w) for w in words(text)]


# Hindi and Marathi words for a day or a time, for code that reads English ------------------------------

_AS_ENGLISH = {norm(k): v for k, v in {
    "आज": "today", "कल": "tomorrow", "उद्या": "tomorrow", "परसों": "day after tomorrow", "परवा": "day after tomorrow", "aaj": "today", "kal": "tomorrow", "udya": "tomorrow", "parso": "day after tomorrow", "parson": "day after tomorrow", "parva": "day after tomorrow",
    "सोम": "monday", "मंगल": "tuesday", "मंगळ": "tuesday", "बुध": "wednesday", "गुरु": "thursday", "गुरू": "thursday", "शुक्र": "friday", "शनि": "saturday", "रवि": "sunday", "इत": "sunday",
    "som": "monday", "mangal": "tuesday", "budh": "wednesday", "guru": "thursday", "shukra": "friday", "shani": "saturday", "ravi": "sunday", "it": "sunday"}.items()}
_WEEKDAY = re.compile(rf"^({'|'.join(k for k, v in _AS_ENGLISH.items() if v.endswith('day') and v not in ('today',) and ' ' not in v)})(?:वार|वारी|वारला|var|vaar|war|waar|wari|vari)$")
_MONTH_NAMES = {norm(name): english for lang in ("hi", "mr") for name, english in zip(_MONTHS[lang], "january february march april may june july august september october november december".split())}
_NOT_NEEDED = _set("को के की का ला ची चा रोज दिन दिवशी तारीख तारखेला इस येत्या अगले पुढच्या")


def day_in_english(said: str) -> str:
    out = []
    for w in re.findall(rf"[\w{LETTER}-]+", norm(said).lower()):
        week = _WEEKDAY.match(w)
        out.append(_AS_ENGLISH[week[1]] if week else _AS_ENGLISH[w] if w in ("आज", "aaj", "kal", "udya", "parso", "parson", "parva", *map(norm, ("कल", "उद्या", "परसों", "परवा"))) else _MONTH_NAMES.get(w) or (str(VALUE[w]) if w in VALUE else "" if w in _NOT_NEEDED else w))
    return " ".join(filter(None, out)) if _INDIAN.search(said) or any(w in _AS_ENGLISH or _WEEKDAY.match(w) for w in said.lower().split()) else said


_PARTS = ((any_of("सुबह", "सवेरे", "सकाळी", "सकाळ"), "am"), (any_of("दोपहर", "दुपारी", "दुपार", "शाम", "संध्याकाळी", "सायंकाळी", "रात", "रात्री"), "pm"))


def time_in_english(said: str) -> str:
    """"शाम साढ़े पाँच बजे" becomes "5:30 pm". Anything unclear comes back unchanged, so the caller is asked."""
    if not _INDIAN.search(said):
        return said
    text = re.sub(norm("साडे|साढे"), norm("साढे "), re.sub(norm("पावणे|पौणे"), norm("पौने "), norm(said)))
    found = [VALUE[w] for w in words(text) if w in VALUE] + [int(d) for d in re.findall(r"\d+", text)]
    late = next((p for pattern, p in _PARTS if pattern.search(text)), "")
    fixed = {norm(k): v for k, v in {"डेढ़": (1, 30), "दीड": (1, 30), "ढाई": (2, 30), "अडीच": (2, 30)}.items()}
    if special := next((v for w, v in fixed.items() if w in words(text)), None):
        hour, minute = special
    elif len(found) in (1, 2) and 1 <= found[0] <= 12:
        hour, minute = found[0], found[1] if len(found) == 2 else 0
        if norm("साढे") in words(text):
            minute = 30
        elif norm("सवा") in words(text):
            minute = 15
        elif norm("पौने") in words(text):
            hour, minute = hour - 1 or 12, 45
    else:
        return said
    if not late or minute > 59:
        return said
    return f"{hour}:{minute:02} {'am' if late == 'pm' and hour == 12 and any_of('रात', 'रात्री').search(text) else late}"


# Our own sentences ---------------------------------------------------------------------------------

PHRASES: dict[str, tuple[str, str]] = {
    # The call
    "Let me check.": ("एक मिनट, देखती हूँ।", "एक मिनिट, बघते."),
    "One moment, I'll have a look.": ("ज़रा रुकिए, अभी देखती हूँ।", "जरा थांबा, आत्ता बघते."),
    "Let me look.": ("देखती हूँ।", "बघते."),
    "I'm an AI assistant, not a real person.": ("मैं एक AI असिस्टेंट हूँ, इंसान नहीं।", "मी एक AI असिस्टंट आहे, माणूस नाही."),
    "Sorry, could you say that again?": ("माफ़ कीजिए, फिर से कहेंगे?", "माफ करा, पुन्हा सांगाल का?"),
    "I can take a message and pass it on. What's your name, and what's it about?": ("मैं आपका संदेश ले सकती हूँ। आपका नाम क्या है, और बात किस बारे में है?", "मी तुमचा निरोप घेऊ शकते. तुमचं नाव काय, आणि कशाबद्दल आहे?"),
    "Sorry, we got cut off. {read_back} {question}": ("माफ़ कीजिए, लाइन कट गई थी। {read_back} {question}", "माफ करा, लाइन कट झाली होती. {read_back} {question}"),
    "Sorry, we got cut off for a moment. What were you saying?": ("माफ़ कीजिए, लाइन कट गई थी। आप क्या कह रहे थे?", "माफ करा, लाइन कट झाली होती. तुम्ही काय म्हणत होता?"),
    "Sorry, I didn't catch that. Could you say it again?": ("माफ़ कीजिए, ठीक से सुनाई नहीं दिया। फिर से कहेंगे?", "माफ करा, नीट ऐकू आलं नाही. पुन्हा सांगाल का?"),
    "Are you still there?": ("क्या आप लाइन पर हैं?", "तुम्ही लाइनवर आहात का?"),
    "I'll let you go now, but call back any time. Goodbye.": ("अभी फ़ोन रखती हूँ, आप कभी भी फिर कॉल कर सकते हैं। नमस्ते।", "आता फोन ठेवते, तुम्ही केव्हाही पुन्हा कॉल करू शकता. नमस्कार."),
    "Sorry, nobody could pick up. {offer}": ("माफ़ कीजिए, अभी किसी ने फ़ोन नहीं उठाया। {offer}", "माफ करा, आत्ता कोणी फोन उचलला नाही. {offer}"),
    "Sorry, {name} didn't pick up. {offer}": ("माफ़ कीजिए, {name} ने फ़ोन नहीं उठाया। {offer}", "माफ करा, {name} यांनी फोन उचलला नाही. {offer}"),
    "We have about half a minute left on this call. If there's more to sort out, tell me your name and I'll pass on a message.": ("इस कॉल में लगभग आधा मिनट बचा है। कुछ और हो, तो अपना नाम बताइए, मैं संदेश पहुँचा दूँगी।", "या कॉलमध्ये साधारण अर्धा मिनिट उरला आहे. अजून काही असेल, तर तुमचं नाव सांगा, मी निरोप देईन."),
    "I have to end the call here. Thanks for calling. Goodbye.": ("मुझे कॉल यहीं ख़त्म करनी होगी। कॉल करने के लिए धन्यवाद। नमस्ते।", "मला कॉल इथेच संपवावा लागेल. कॉल केल्याबद्दल धन्यवाद. नमस्कार."),
    "I have to end the call here. Goodbye.": ("मुझे कॉल यहीं ख़त्म करनी होगी। नमस्ते।", "मला कॉल इथेच संपवावा लागेल. नमस्कार."),
    "How can I help you today?": ("बताइए, मैं कैसे मदद करूँ?", "सांगा, मी कशी मदत करू?"),
    "How can I help?": ("मैं कैसे मदद करूँ?", "मी कशी मदत करू?"),
    "Thank you. I've passed that on. Goodbye.": ("धन्यवाद। मैंने आपकी बात आगे पहुँचा दी है। नमस्ते।", "धन्यवाद. मी तुमचा निरोप पुढे दिला आहे. नमस्कार."),
    "Sorry, I want to get this right. {read_back} Say yes if that's correct, or press 1 on your keypad.": ("माफ़ कीजिए, मैं पक्का करना चाहती हूँ। {read_back} सही हो तो हाँ कहिए, या कीपैड पर एक दबाइए।", "माफ करा, मला खात्री करायची आहे. {read_back} बरोबर असेल तर हो म्हणा, किंवा कीपॅडवर एक दाबा."),
    "Thank you for calling. Goodbye.": ("कॉल करने के लिए धन्यवाद। नमस्ते।", "कॉल केल्याबद्दल धन्यवाद. नमस्कार."),
    "Thanks for calling. Goodbye.": ("कॉल करने के लिए शुक्रिया। नमस्ते।", "कॉल केल्याबद्दल आभारी आहे. नमस्कार."),
    "Okay, I haven't saved that last part, then. Goodbye.": ("ठीक है, आख़िरी वाली बात सेव नहीं की है। नमस्ते।", "ठीक आहे, शेवटचं सेव्ह केलेलं नाही. नमस्कार."),
    "Okay, nothing's been booked, then. Goodbye.": ("ठीक है, कुछ भी बुक नहीं हुआ है। नमस्ते।", "ठीक आहे, काहीही बुक झालेलं नाही. नमस्कार."),
    "Okay, nothing's been changed, then. Goodbye.": ("ठीक है, कुछ भी बदला नहीं गया है। नमस्ते।", "ठीक आहे, काहीही बदललेलं नाही. नमस्कार."),
    "Okay, I haven't passed anything on, then. Goodbye.": ("ठीक है, कोई संदेश नहीं भेजा है। नमस्ते।", "ठीक आहे, कोणताही निरोप दिलेला नाही. नमस्कार."),
    "{said} Goodbye.": ("{said} नमस्ते।", "{said} नमस्कार."),
    "{said} Anything else?": ("{said} और कुछ?", "{said} अजून काही?"),
    "Of course.": ("ज़रूर।", "नक्की."),
    "I'm sorry about that.": ("इसके लिए माफ़ी चाहती हूँ।", "याबद्दल मला माफ करा."),
    "{first} I'll put you through now.": ("{first} मैं अभी आपकी बात करवाती हूँ।", "{first} मी आत्ता तुमचा कॉल जोडून देते."),
    "{first} I'll put you through to {name} now.": ("{first} मैं अभी {name} से आपकी बात करवाती हूँ।", "{first} मी आत्ता तुमचा कॉल {name} यांना जोडून देते."),
    "I hear you, and I'm sorry there's nobody I can put on right now. Tell me your name and what it's about, and I'll pass it on. What's your name?": ("मैं समझती हूँ, पर अभी कोई बात करने के लिए उपलब्ध नहीं है। अपना नाम और बात बताइए, मैं पहुँचा दूँगी। आपका नाम क्या है?", "मला समजतं, पण आत्ता बोलायला कोणी उपलब्ध नाही. तुमचं नाव आणि काम सांगा, मी निरोप देईन. तुमचं नाव काय?"),
    "I can't put you through right now, but {offer}": ("अभी बात नहीं करवा सकती, पर {offer}", "आत्ता कॉल जोडून देऊ शकत नाही, पण {offer}"),
    "Sorry, could you say that once more?": ("माफ़ कीजिए, एक बार और कहेंगे?", "माफ करा, अजून एकदा सांगाल का?"),
    "Sorry, I'm having trouble on my side.": ("माफ़ कीजिए, मेरी तरफ़ कुछ दिक्कत है।", "माफ करा, माझ्याकडे काहीतरी अडचण आहे."),
    "Sorry, I'm having trouble on my side. Tell me your name, your number and what you need, and I'll pass it on word for word.": ("माफ़ कीजिए, मेरी तरफ़ कुछ दिक्कत है। अपना नाम, फ़ोन नंबर और काम बताइए, मैं वैसे का वैसा पहुँचा दूँगी।", "माफ करा, माझ्याकडे काहीतरी अडचण आहे. तुमचं नाव, फोन नंबर आणि काम सांगा, मी जसंच्या तसं पोहोचवेन."),
    "I'm having trouble with that one, but {offer}": ("इसमें कुछ दिक्कत आ रही है, पर {offer}", "यात काहीतरी अडचण येते आहे, पण {offer}"),
    # What the agent may never say, and what it says instead
    "Nothing is booked yet.": ("अभी कुछ बुक नहीं हुआ है।", "अजून काही बुक झालेलं नाही."),
    "I'm an AI assistant.": ("मैं एक AI असिस्टेंट हूँ।", "मी एक AI असिस्टंट आहे."),
    "I can't do that on this call, but I can take a message.": ("यह मैं इस कॉल पर नहीं कर सकती, पर संदेश ले सकती हूँ।", "हे मी या कॉलवर करू शकत नाही, पण निरोप घेऊ शकते."),
    "I haven't passed anything on yet.": ("मैंने अभी कोई संदेश नहीं भेजा है।", "मी अजून कोणताही निरोप दिलेला नाही."),
    "I don't have a price for that, and I don't want to guess. I can take a message if that helps.": ("इसका दाम मेरे पास नहीं है, और मैं अंदाज़ा नहीं लगाना चाहती। चाहें तो संदेश ले सकती हूँ।", "याची किंमत माझ्याकडे नाही, आणि मला अंदाज सांगायचा नाही. हवं तर मी निरोप घेते."),
    "I don't need any codes, PINs, passwords, or card or bank details on this call, so please keep them to yourself.": ("इस कॉल पर मुझे किसी कोड, पिन, पासवर्ड, कार्ड या बैंक की जानकारी की ज़रूरत नहीं है, इसे अपने पास ही रखिए।", "या कॉलवर मला कोणताही कोड, पिन, पासवर्ड, कार्ड किंवा बँकेची माहिती नको आहे, ती तुमच्याकडेच ठेवा."),
    "Please don't share that with me. I don't need any codes, PINs, passwords, or card or bank details. I haven't kept that.": ("कृपया यह मुझे मत बताइए। मुझे किसी कोड, पिन, पासवर्ड, कार्ड या बैंक की जानकारी की ज़रूरत नहीं है। मैंने इसे नहीं रखा है।", "कृपया हे मला सांगू नका. मला कोणताही कोड, पिन, पासवर्ड, कार्ड किंवा बँकेची माहिती नको आहे. मी ते ठेवलेलं नाही."),
    # The gate
    "I can't find an order with those details. Could you check the order number, and the last four digits of the phone number on it?": ("इस जानकारी से कोई ऑर्डर नहीं मिला। ऑर्डर नंबर और उस पर दिए फ़ोन नंबर के आख़िरी चार अंक देखकर बताएँगे?", "या माहितीने कोणतीही ऑर्डर सापडली नाही. ऑर्डर नंबर आणि त्यावरच्या फोन नंबरचे शेवटचे चार अंक पाहून सांगाल का?"),
    "Sorry, I couldn't save that just now, so nothing is confirmed. Shall I try again, or take a message?": ("माफ़ कीजिए, अभी सेव नहीं हो पाया, इसलिए कुछ पक्का नहीं हुआ है। फिर से कोशिश करूँ, या संदेश ले लूँ?", "माफ करा, आत्ता सेव्ह झालं नाही, त्यामुळे काही नक्की झालेलं नाही. पुन्हा प्रयत्न करू, की निरोप घेऊ?"),
    "I've already passed that on.": ("यह मैं पहले ही पहुँचा चुकी हूँ।", "हा निरोप मी आधीच दिला आहे."),
    # Questions
    "Which day would you like?": ("किस दिन के लिए चाहिए?", "कोणत्या दिवशी हवं आहे?"),
    "What time would suit you?": ("कितने बजे ठीक रहेगा?", "किती वाजता चालेल?"),
    "What name shall I put it under?": ("किस नाम से लिखूँ?", "कोणत्या नावाने लिहू?"),
    "What's the best number to reach you on?": ("आपसे किस नंबर पर बात हो सकती है?", "तुमच्याशी कोणत्या नंबरवर संपर्क करता येईल?"),
    "And what's it about?": ("और बात किस बारे में है?", "आणि कशाबद्दल आहे?"),
    "And what went wrong?": ("और दिक्कत क्या हुई?", "आणि काय अडचण आली?"),
    "What's the order number?": ("ऑर्डर नंबर क्या है?", "ऑर्डर नंबर काय आहे?"),
    "And the last four digits of the phone number on the order?": ("और ऑर्डर पर दिए फ़ोन नंबर के आख़िरी चार अंक?", "आणि ऑर्डरवरच्या फोन नंबरचे शेवटचे चार अंक?"),
    "Sorry, I didn't get the whole number. Could you say it once more?": ("माफ़ कीजिए, पूरा नंबर नहीं मिला। एक बार और बताएँगे?", "माफ करा, पूर्ण नंबर मिळाला नाही. अजून एकदा सांगाल का?"),
    "Sorry, which day was that?": ("माफ़ कीजिए, कौन सा दिन?", "माफ करा, कोणता दिवस?"),
    "Could you spell your name for me?": ("अपने नाम की स्पेलिंग बताएँगे?", "तुमच्या नावाचं स्पेलिंग सांगाल का?"),
    "Is that right?": ("क्या यह सही है?", "हे बरोबर आहे का?"),
    "Shall I book it?": ("बुक कर दूँ?", "बुक करू का?"),
    "Shall I change it?": ("बदल दूँ?", "बदलू का?"),
    "Shall I send that to the team?": ("टीम को भेज दूँ?", "टीमला पाठवू का?"),
    "Shall I pass that on?": ("यह संदेश पहुँचा दूँ?", "हा निरोप देऊ का?"),
    # Appointments
    "I can only book up to three months ahead.": ("मैं सिर्फ़ अगले तीन महीने तक की बुकिंग कर सकती हूँ।", "मी फक्त पुढच्या तीन महिन्यांपर्यंत बुकिंग करू शकते."),
    "We're closed on {day}s.": ("{day} को हम बंद रहते हैं।", "{day} आम्ही बंद असतो."),
    "There's nothing left today.": ("आज कोई समय ख़ाली नहीं है।", "आज एकही वेळ रिकामी नाही."),
    "{When} is fully booked.": ("{when} पूरा दिन भरा हुआ है।", "{when} पूर्ण दिवस भरला आहे."),
    "I have {times} instead. Would {those} work?": ("उसकी जगह {times} ख़ाली है। चलेगा?", "त्याऐवजी {times} रिकामी आहे. चालेल का?"),
    "I can't see another time soon. Shall I take a message instead?": ("आसपास कोई और समय नहीं दिख रहा। संदेश ले लूँ?", "जवळपास दुसरी वेळ दिसत नाही. निरोप घेऊ का?"),
    "The nearest I have is {when}, at {times}. Would {those} work?": ("सबसे पास का समय {when} {times} है। चलेगा?", "सगळ्यात जवळची वेळ {when} {times} आहे. चालेल का?"),
    "Sorry, {time} {on} has just gone.": ("माफ़ कीजिए, {on} {time} का समय अभी-अभी चला गया।", "माफ करा, {on} {time} ची वेळ आत्ताच गेली."),
    "{Time} {on} is taken.": ("{on} {time} का समय बुक है।", "{on} {time} ची वेळ बुक आहे."),
    "That time has already passed.": ("वह समय निकल चुका है।", "ती वेळ निघून गेली आहे."),
    "We're not open at {time} {on}.": ("{on} {time} हम खुले नहीं होते।", "{on} {time} आम्ही सुरू नसतो."),
    "I can't fit that in at {time}.": ("{time} इतना समय नहीं मिल पाएगा।", "{time} तेवढा वेळ मिळणार नाही."),
    "It's already {when}.": ("वह पहले से {when} है।", "ती आधीच {when} आहे."),
}


PHRASES |= {
    # What is read back, and what was saved
    "book": ("{service}, {date}, {time}, {name} के नाम से।", "{service}, {date}, {time}, {name} यांच्या नावाने."),
    "booked": ("बुक हो गया: {service}, {when}, {name} के नाम से।", "बुक झालं: {service}, {when}, {name} यांच्या नावाने."),
    "move": ("आपका {service} {old} से बदलकर {date}, {time} करना है।", "तुमचं {service} {old} वरून बदलून {date}, {time} करायचं आहे."),
    "moved": ("बदल गया: आपका {service} अब {when} है।", "बदललं: तुमचं {service} आता {when} आहे."),
    "ticket": ("{name} की तरफ़ से टीम के लिए लिखती हूँ: {issue}।", "{name} यांच्याकडून टीमसाठी लिहिते: {issue}."),
    "ticket for order": ("{name} की तरफ़ से, ऑर्डर {order} के बारे में लिखती हूँ: {issue}।", "{name} यांच्याकडून, ऑर्डर {order} बद्दल लिहिते: {issue}."),
    "ticket sent": ("टीम को भेज दिया है।", "टीमला पाठवलं आहे."),
    "message": ("{name} का संदेश, {about} के बारे में, और नंबर है {phone}।", "{name} यांचा निरोप, {about} याबद्दल, आणि नंबर आहे {phone}."),
    "message sent": ("धन्यवाद, {name}। मैंने आपका संदेश पहुँचा दिया है।", "धन्यवाद, {name}. मी तुमचा निरोप दिला आहे."),
    "already": ("यह पहले ही हो चुका है।", "हे आधीच झालं आहे."),
}
OR = {"hi": "या", "mr": "किंवा"}


def weekday(day: date, lang: str) -> str:
    return _DAYS[lang][day.weekday()]


def t(lang: str, english: str, **values: object) -> str:
    """One of our own sentences in the language of the call."""
    template = english if lang == "en" else PHRASES[english][("hi", "mr").index(lang)]
    return template.format(**values) if values else template


def greeting(name: str, business: str, lang: str) -> str:
    return {"hi": f"नमस्ते, मैं {name}, {business} की AI असिस्टेंट। मैं कैसे मदद करूँ?", "mr": f"नमस्कार, मी {name}, {business} ची AI असिस्टंट. मी कशी मदत करू?"}[lang]


HOW_TO_TALK = {
    "en": """

# The caller is speaking English now
- Answer in English, whatever was spoken before.""",
    "hi": """

# The caller is speaking Hindi
- Answer in Hindi, in Devanagari, the way people really talk on the phone. Keep everyday English words such as appointment, booking, haircut and time. Use "आप". Speak as a woman if you need a verb ending.
- Write every number, time and price in Hindi words, such as "चार सौ रुपये" or "शाम साढ़े पाँच बजे". Never write figures.
- If they mix Hindi and English, do the same.
- Tools still need days in English, such as "friday", "tomorrow" or "2027-01-15", times such as "17:30", and services exactly as listed. "कल" means tomorrow here. Give names and messages as the caller said them.""",
    "mr": """

# The caller is speaking Marathi
- Answer in Marathi, in Devanagari, the way people really talk on the phone. Keep everyday English words such as appointment, booking, haircut and time. Use "तुम्ही". Speak as a woman if you need a verb ending. Never slip into Hindi.
- Write every number, time and price in Marathi words, such as "चारशे रुपये" or "संध्याकाळी साडेपाच वाजता". Never write figures.
- If they mix Marathi and English, do the same.
- Tools still need days in English, such as "friday", "tomorrow" or "2027-01-15", times such as "17:30", and services exactly as listed. Give names and messages as the caller said them.""",
}
