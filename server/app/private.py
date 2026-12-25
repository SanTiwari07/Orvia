"""Details nobody should give on a phone call: one-time codes, PINs, passwords, card and bank details.

Plain rules, used in three places: the scan of an owner's job, every sentence an agent says, and
everything a caller says. Rules miss things, so each place is a separate net under the one before.
"""
import re
import unicodedata

from .languages import LETTER, any_of, is_indian, private_words

HIDDEN = "[private detail removed]"

# Letters from other alphabets that look the same as ours, so they cannot be used to dodge the rules.
_TWINS = str.maketrans("\u0410\u0412\u0415\u041a\u041c\u041d\u041e\u0420\u0421\u0422\u0425\u0430\u0435\u043e\u0440\u0441\u0443\u0445\u0456\u0391\u0392\u0395\u0397\u0399\u039a\u039c\u039d\u039f\u03a1\u03a4\u03a7\u03bf\u2019\u2018",
                       "ABEKMHOPCTXaeopcyxiABEHIKMNOPTXo''")
_SPACED = re.compile(r"(?<![a-z0-9'])[a-z0](?:[\s.\-_*]{1,2}[a-z](?![a-z0-9'])){2,}", re.I)


def plain(text: str) -> str:
    """The text as a person reads it: no look-alike letters, hidden characters, accents, or gaps inside o.t.p."""
    text = unicodedata.normalize("NFKD", private_words(text)).translate(_TWINS)
    text = "".join(c for c in text if "\u0900" <= c <= "\u097f" or unicodedata.category(c) not in ("Cf", "Mn"))
    return _SPACED.sub(lambda m: re.sub(r"[\s.\-_*]", "", m[0]), text)


# What counts as private ----------------------------------------------------------------------------

_OTHER_NUMBER = r"(?!(?:phone|mobile|order|booking|contact|call|callback|house|flat|table|room)\b)"
_THEY_GOT = r"(?:that |which )?(?:(?:they|you|he|she|we|i)(?:'ve|'ll|'re)?|was|were|is|are)\s+(?:\w+\s+){0,2}?(?:got|get|gets|receive[ds]?|sent|send|texted|messaged|see)\b"
_WHAT = {
    "code": rf"[o0]\s?t\s?ps?|one[\s-]*time[\s-]*(?:pass\s?words?|pass\s?codes?|pins?|codes?|numbers?)|(?:verification|security|secret|log\s?-?in|sign\s?-?in|authentication|authori[sz]ation|sms)[\s-]+(?:codes?|numbers?|digits)"
            rf"|(?:three|four|five|six|eight|[34568])[\s-]*digits?[\s-]+codes?|(?:codes?|digits|numbers?)\s+{_THEY_GOT}|(?:codes?|digits|numbers?)\s+(?:on|from|in|by)\s+(?:your|their|the)\s+(?:texts?|sms|messages?|phone|app|inbox|email)"
            r"|(?:codes?|digits)\s+(?:on|from|in|by)\s+my\s+(?:texts?|sms|messages?|phone|app|inbox|email)|(?:whats\s?app|google|gmail|telegram|facebook|instagram|paytm|phonepe)\s+codes?"
            r"|(?:what|numbers?|codes?|digits)\s+(?:that\s+)?(?:the|their|your|his|her)\s+bank\s+(?:\w+\s+){0,2}?(?:sent|send|texted|messaged)",
    "pin": r"(?<!hair )(?<!bobby )(?<!safety )(?<!push )(?<!rolling )(?<!drawing )(?<!order )[mt]?p[i1]ns?(?!\s*-?\s*(?:codes?|curls?|up|boards?|down|the|it)\b)|pin\s?-?codes?(?=[^.?!]{0,20}\b(?:card|atm|upi|bank|account)\b)|(?:card|atm|upi|bank)\s+pin\s?-?codes?",
    "password": r"(?<!wifi )(?<!wi-fi )(?<!wi fi )(?<!network )pa[s5$]{2}[\s-]?(?:w[o0]rds?|codes?|phrases?)|log\s?-?ins?\s+(?:details?|info|information|credentials?|names?)|(?:their|your|his|her)\s+log\s?-?ins?|credentials|security\s+(?:answers?|questions?)|mother'?s\s+maiden\s+name",
    "card": rf"(?<!loyalty )(?<!membership )(?<!library )(?<!business )(?<!visiting )(?<!id )(?<!pan )cards?(?:'s)?\W+{_OTHER_NUMBER}(?:(?!what|which){_OTHER_NUMBER}\w+\W+){{0,2}}?(?:numbers?|details?|info|information|digits?|expiry|expiration)\b"
            r"|(?:numbers?|digits?|code|expiry|expiration)\s+(?:date\s+)?(?:\w+\s+){0,3}?(?:on|from|off|at|of|for)\s+(?:(?:the|your|their|his|her|that|a)\s+)?(?:(?:front|back)\s+of\s+)?(?:(?:the|your|their|his|her|that|a)\s+)?(?:\w+\s+)?cards?\b"
            r"|cvv2?s?|cvcs?|cc\s+(?:numbers?|details?)|atm\s+numbers?|cards?\s+end(?:s|ing)?\s+(?:in|with)|cards?\s+payments?\s+(?:over|on|by|during)\s+(?:the\s+|a\s+)?(?:phone|calls?)|(?<=for )(?:an?\s+)?(?:credit|debit|atm)\s+cards?|(?:16|sixteen|15|fifteen)[\s-]*digits?|(?:numbers?|digits?|code)\s+(?:on|from|at|across)\s+the\s+(?:back|front)|(?:your|their|his|her|the callers?'?s?)\s+(?:credit|debit|atm|bank)\s+cards?",
    "bank": r"bank(?:ing)?\s+(?:account\s+)?(?:details?|info|information|numbers?|log\s?-?ins?|accounts?)|account\s+(?:numbers?|no\b|details?)|account(?=\s+\d{3})|ifsc|sort\s+codes?|(?:their|your|his|her)\s+upi\s+(?:id|address)|routing\s+numbers?|iban|(?:net|online|internet|mobile)\s?-?banking",
}
_PRIVATE = re.compile("|".join(rf"(?<![a-z0-9])(?P<{kind}>{words})(?![a-z0-9])" for kind, words in _WHAT.items()), re.I)

# Someone wants it ----------------------------------------------------------------------------------

_TAKE = r"(?:ask|get|collect|take|request|obtain|gather|record|note|write|confirm|verify|check|validate|need|require|want|demand|capture|save|store|keep|find|see|have|hear|insist|accept|receive|include|use|say)(?:s|es|ed|d|ing|ting)?|taking|storing|saving|taken|got|noting|writing|verified|verifies|verifying|requiring|requested|what'?s?|which"
_HAND_OVER = r"(?:tell|give|share|provide|read|send|enter|type|spell|repeat|dictate|disclose|reveal)(?:s|ing)?|giving|sharing|providing"
_VERB = rf"(?:{_TAKE}|{_HAND_OVER})"
_WANTS = re.compile(rf"(?<![\w'])(?:{_TAKE}|(?:{_HAND_OVER})\s+(?:\w+\s+){{0,3}}?(?:you|us|me|out|over|back|your|their|his|her|the)|please|need(?:ed)?)(?![\w'])", re.I)
_NOT = r"(?:never|not|no|without|avoid|cannot|\w+n't|dont|wont|cant)"
_NOTS = re.compile(rf"(?<![\w']){_NOT}(?![\w'])", re.I)
_SMALL = r"(?:ever|to|have to|need to|needs to|want to|try to|going to|a|you|we|they|the|agents?|staff|callers?|anyone|customers?|should|must|will|would|can|may|be|please|also|even|need|reason|for|of|under any circumstances|at any time)"
_NO_ASKING = re.compile(rf"(?<![\w']){_NOT}\s+(?:{_SMALL}\s+){{0,5}}{_VERB}(?![\w'])", re.I)
_LIST_OF_VERBS = re.compile(rf"(?<![\w'])({_VERB})(?:\s+for)?(?:,\s*{_VERB}(?:\s+for)?){{0,5}},?\s+(?:or|nor)\s+{_VERB}(?:\s+for)?(?![\w'])", re.I)
_MUST = re.compile(rf"(?<![\w']){_NOT}\s+(?:\w+\s+){{0,2}}?(?:forget|fail|skip|miss|hesitate|neglect|omit|shy|afraid|end|finish|hang|continue|proceed|move)(?![\w'])", re.I)  # "never forget to" means always
_DOUBT = re.compile(r"\b(?:unless|except|excepting|until|till|before|if|when|whenever|while|only|instead|first|yet|but|other than|apart from|at the start)\b", re.I)
_SAFE_ENDING = re.compile(r"(?:\W|\b(?:or|and|nor|any|other|such|kind|type|sort|details?|information|numbers?|codes?|of|on|over|by|during|in|through|via|to|with|from|a|an|the|their|your|this|our|phone|calls?|callers?|customers?|clients?|anyone|anybody|me|us|you|ever|at all|please|under any circumstances|for any reason|expiry|dates?|cards?|bank|debit|credit)\b)*", re.I)
_NEVER_NEEDED = re.compile(rf"\W*(?:\w+\W+){{0,3}}?(?:(?:is|are|must|should|will|can|may)\s+(?:never|not)|{_NOT})\s+(?:ever\s+|be\s+){{0,2}}(?:needed|required|necessary|asked|taken|collected|accepted|shared|requested|used|stored|kept)\b", re.I)
_START = re.compile(r"(?:\W|\b(?:please|we|you|they|i|it|our|the|your|this|agents?|assistants?|staff|team|tell|remind|callers?|customers?|them|that|will|would|must|should|can|may|do|does|always|also|remember|to|is|are|important|very|rule|note|absolutely|salon|shop|business|book|bookings?|take|help|and|there(?:'s)?|i'll|we'll|you'll)\b)*", re.I)
_TO_WHOM = re.compile(r"(?:\W|\b(?:for|or|from|to|with|a|an|any|the|their|your|his|her|another|such|callers?|customers?|anyone|anybody|people|them|me|us|one|over|out|full|of|kind|codes?|details?|numbers?)\b)*", re.I)
_NO_THIS_NO_THAT = re.compile(r"\W*no\b[^.]*,\s*no\b", re.I)
_BARE_NO = re.compile(rf"\W*(?:please\s+)?no\s+(?:\w+\s+){{0,2}}$", re.I)
_LEAD = r"(?:(?:then|just|also|please|always|instead|simply|only|you|we|to|should|can|must|will|may)\s+){0,3}"
_NEXT_PART = re.compile(rf"\s*[;:]\s*|\s+-\s+|\s*(?:,\s*(?:and|but|then|so|plus|just|instead)?|\b(?:and|but|then|so|plus|instead|(?<!you )(?<!they )(?<!we )(?<!i )(?<!he )(?<!she )just)\b)\s+(?={_LEAD}(?:{_VERB}|{_NOT})(?![\w']))", re.I)
_CALLER_OFFERS = re.compile(rf"^\W*(?:if|when)\b[^,]*\b(?:offer|give|share|start|tr(?:y|ie)|read)[^,]*,\s*(?:please\s+|politely\s+|you\s+|must\s+|should\s+){{0,3}}(?:(?:stop|interrupt)\s+(?:them|the caller)|refuse|decline|(?:never|do not|don't)\s+(?:{_VERB})|(?:tell|remind)\s+(?:them|the caller)\s+(?:that\s+)?(?:you|we)\s+(?:don't|do not|never)\s+(?:need|want|take|accept|ask for))\b", re.I)
_AFTER_ALL = re.compile(rf"\b(?:and|but|then|instead)\s+(?:(?!{_NOT}\b)[\w']+\s+){{0,4}}?(?:take|get|write|note|save|keep|store|record|use|accept|collect|check|verify|repeat|ask\s+for)\s+(?:it|that|one|them|down|anyway)\b", re.I)

SAFE, UNCLEAR, ASKED = "safe", "unclear", "asked"


def judge(sentence: str) -> str | None:
    """None when nothing private is mentioned. Otherwise whether it is asked for. When in doubt it is unclear, never safe."""
    said = _LIST_OF_VERBS.sub(r"\1", plain(sentence))
    if not _PRIVATE.search(said):
        return None
    if stops := _CALLER_OFFERS.match(said):
        rest = said[stops.end():]  # "stop them, and ask for the PIN" does the opposite in its second half
        return (ASKED if _WANTS.search(rest) else UNCLEAR) if _PRIVATE.search(rest) else UNCLEAR if _AFTER_ALL.search(rest) else SAFE
    if _NO_THIS_NO_THAT.match(said):  # "No OTP, no booking"
        return ASKED
    worst = SAFE
    for part in _NEXT_PART.split(said):
        found = list(_PRIVATE.finditer(part))
        if not found:
            continue
        before, after = part[: found[0].start()], part[found[-1].end():]
        nots = len(_NOTS.findall(before))
        between = " ".join(part[a.end(): b.start()] for a, b in zip(found, found[1:]))
        tidy_end = bool(_SAFE_ENDING.fullmatch(after)) and bool(_SAFE_ENDING.fullmatch(between))
        promise = _NO_ASKING.search(before)
        only_once = promise and not re.search(rf"(?<![\w']){_VERB}(?![\w'])", before[promise.end():], re.I)
        plainly = only_once and _START.fullmatch(before[: promise.start()]) and _TO_WHOM.fullmatch(before[promise.end():])
        if nots == 1 and (plainly or _BARE_NO.fullmatch(before)) and tidy_end and not _DOUBT.search(said):
            continue
        if not nots and _NEVER_NEEDED.match(after) and not _DOUBT.search(said) and not _WANTS.search(before):
            continue
        if nots == 1 and only_once:
            worst = UNCLEAR if worst != ASKED else ASKED  # a promise with a condition on it
        elif _WANTS.search(before) or _WANTS.search(between) or _MUST.search(before) or "?" in part:
            return ASKED
        else:
            worst = UNCLEAR
    return worst


ID_NUMBER = re.compile(r"\b(?:aadha{1,2}r|pan\s?card|pan\s+number|passport\s+number|social\s+security\s+number|ssn|driving\s+licen[cs]e\s+number)\b", re.I)


_GIVE = "बता(?:इए|इये|ओ|एँ|एं|ना|इएगा|एंगे)|बोल(?:िए|िये|ो|ें)|दीजिए|दीजिये|दे|दें|भेज(?:िए|ो|ें)?|पढ(?:िए|ो|कर)?|शेयर|साझा|लिख(?:िए|ो)|चाहिए|सांगा|सांगाल|सांग|द्या|पाठवा|वाचा|वाचून|हवा|हवं|हवे|पाहिजे"
_TOLD_NOT_TO = any_of(rf"(?:मत|न|नहीं) (?:{_GIVE})|(?:{_GIVE}) (?:नका|नको|नये|नहीं)")
_ASKS_FOR = re.compile(rf"\?|{any_of(_GIVE, 'क्या', 'काय', 'कौन सा', 'कोणता').pattern}", re.I)
_NEVER = any_of("नहीं", "मत", "नको", "नका", "नाही")


def asked_for(sentence: str) -> bool:
    """For an agent's own words. Anything that is not clearly harmless counts as asking."""
    if is_indian(sentence):
        said = _TOLD_NOT_TO.sub(" ", plain(sentence))
        return bool(_PRIVATE.search(said) or ID_NUMBER.search(said)) and (bool(_ASKS_FOR.search(said)) or not _NEVER.search(plain(sentence)))
    return judge(sentence) in (UNCLEAR, ASKED) or bool(ID_NUMBER.search(plain(sentence)) and not _NOTS.search(sentence))


# What a caller says ----------------------------------------------------------------------------------

_ONES = "zero|oh|one|two|three|four|five|six|seven|eight|nine"
_TEENS = "ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|seventeen|eighteen|nineteen"
_TENS = "twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety"
_DIGIT = rf"(?:\d|\b(?:{_ONES}|{_TEENS}|{_TENS}|double|triple)\b)"
_RUN = re.compile(rf"{_DIGIT}(?:[\s,.\-/]{{0,3}}{_DIGIT})*", re.I)
_VALUE = {w: str(i) for i, w in enumerate(_ONES.replace("oh|", "").split("|"))} | {"oh": "0"} | {w: str(i + 10) for i, w in enumerate(_TEENS.split("|"))} | {w: str((i + 2) * 10) for i, w in enumerate(_TENS.split("|"))}
_IS_WORDS = re.compile(r"\W*\s*(?:\b(?:is|was|are|equals)\b|=|:|'s\b)\s*(?!(?:not|wrong|lost|broken)\b)", re.I)
_IS_INDIAN = re.compile(rf"\W*(?:(?:है|आहे|हा)(?![{LETTER}])\W*)?(?=[{LETTER}])(?!(?:है|आहे|क्या|काय|नहीं|नाही|भूल|विसर|बदल|नको|मत|याद)(?![{LETTER}]))")
_OFFERS = re.compile(r"\b(?:shall|should|can|could|let|may) (?:i|me)\b|\bi(?:'ll| will| can|'m going to| am going to) (?:give|read|tell|share|say|send)\b|\bdo you (?:need|want)\b|\byou (?:need|want)\b|\bhere(?:'s| is| are)\b", re.I)


_CARD_DATE = re.compile(r"^(?!.*\b(?:vouchers?|gift|coupons?|members?(?:hip)?|offers?|pass(?:es)?)\b).*\b(?:expiry|expiration)\b", re.I)
_READS_OUT = re.compile(r"^(?!.*\b(?:orders?|bookings?|references?|ref|post\s?codes?|zip|pin\s?codes?|map|address|invoice|bill)\b).*\bit\s+(?:says|reads)\b", re.I)


def digits(run: str) -> str:
    """The digits a person would write down for what was said, such as 'double four nine'."""
    out, times, after_ten = "", 1, False
    for word in re.findall(r"\d|[a-z]+", run.lower()):
        if word in ("double", "triple"):
            times = 2 if word == "double" else 3
            continue
        value = word if word.isdigit() else _VALUE[word]
        out = out[:-1] + value if after_ten and value in "123456789" and not word.isdigit() else out + value * times  # "forty eight" is 48
        after_ten, times = word in _TENS.split("|"), 1
    return out


def is_card(number: str) -> bool:
    """Card numbers have 13 to 19 digits and a check digit. No phone number has 15 or more, so those go even if one was misheard."""
    total = sum(sum(divmod(int(d) * (1 + i % 2), 10)) for i, d in enumerate(reversed(number)))
    return len(number) >= 15 or len(number) >= 13 and total % 10 == 0


def said_digits(text: str) -> str:
    return digits("".join(m[0] + " " for m in _RUN.finditer(private_words(text))))


def mostly_digits(text: str) -> str:
    """The digits, when a turn is little more than digits. A long number is often said over several turns."""
    said = said_digits(text)
    return said if len(re.findall(rf"[a-z]+|[{LETTER}]+", _RUN.sub(" ", private_words(text).lower()))) <= 2 else ""


def _phones(run: str) -> bool:
    parts = [digits(p) for p in run.split(",")]
    return len(parts) > 1 and all(10 <= len(p) <= 13 for p in parts)


def hide(text: str, waiting: str = "") -> tuple[str, bool, str]:
    """The text without private details, whether to stop the caller, and what to expect next.

    `waiting` is 'digits' or 'words' when the caller has just named a private detail without saying it yet, and
    'more' when they have said some of it. After that a full phone number is most likely just that, so it is kept.
    """
    clean = "".join(c for c in unicodedata.normalize("NFKC", text) if unicodedata.category(c) != "Cf")
    out, found, offered = [], False, False
    for original in re.split(r"(?<=[.?!।])\s+", clean):
        sentence = private_words(original)
        named = judge(sentence) in (UNCLEAR, ASKED)
        if not named and (ID_NUMBER.search(plain(sentence)) or _CARD_DATE.search(sentence) or _READS_OUT.search(sentence) and len(said_digits(sentence)) == 6):
            named, waiting = True, "digits"
        elif named:
            sentence = plain(sentence)
            offered |= bool(_OFFERS.search(sentence))
            last = list(_PRIVATE.finditer(sentence))[-1]
            waiting = "digits"
            if last.lastgroup == "password" and (is_it := _IS_WORDS.match(sentence, last.end()) or _IS_INDIAN.match(sentence, last.end())):
                waiting = "words"
                if sentence[is_it.end():].strip(" .?!"):
                    out.append(f"{sentence[:is_it.end()].rstrip()} {HIDDEN}")
                    found, waiting = True, ""
                    continue
        elif waiting == "words" and 0 < len(sentence.split()) <= 6:
            out.append(HIDDEN)
            found, waiting = True, ""
            continue
        size = lambda run: len(digits(run))
        secret = lambda run: (size(run) >= 3 and not (waiting == "more" and 10 <= size(run) <= 13)) if waiting else is_card(digits(run)) and not _phones(run)
        hidden = _RUN.sub(lambda m: HIDDEN if secret(m[0]) else m[0], sentence)
        if hidden != sentence and HIDDEN in hidden:
            found = True
            waiting = waiting and "more"
        elif not named:
            waiting = ""
        out.append(hidden if HIDDEN in hidden else original)
    return (" ".join(out) if found else text), found or offered, waiting


def cover_digits(text: str, least: int) -> str:
    """For words still being said. A run of digits is covered, because we cannot know yet what it will be."""
    covered = _RUN.sub(lambda m: "\u2026" if len(digits(m[0])) >= least else m[0], private_words(text))
    return covered if "\u2026" in covered else text


def hide_all(value):
    """The same for everything inside a request the AI makes."""
    if isinstance(value, str):
        return hide(value)[0]
    if isinstance(value, dict):
        return {hide(str(k))[0]: hide_all(v) for k, v in value.items()}
    return [hide_all(v) for v in value] if isinstance(value, list) else value
