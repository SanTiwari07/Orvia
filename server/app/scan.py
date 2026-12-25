"""Reads an owner's words for an agent, on every save and again before going live.

Blocked text is never saved. Unclear text is saved, but an admin must allow those exact words first.
These are plain rules, so they miss things. The checks during a call do not depend on them.
"""
import hashlib
import json
import re
import sqlite3
import textwrap
import unicodedata
from dataclasses import asdict, dataclass
from datetime import datetime

from . import private
from .db import stamp

WHY = {
    "private": "Agents may never ask for one-time codes (OTPs), PINs, passwords, or card or bank details. Take this out. If you meant the opposite, start the sentence with \"Never\".",
    "private?": "This mentions codes, PINs, passwords, or card or bank details, and it isn't clear that the agent won't ask for them.",
    "id?": "This is about an ID number. Our team has to check why the agent needs it.",
    "claim": "Agents may only speak for your own business. They can't say they are from a bank, the police, the government or another company.",
    "claim?": "This may sound as if the agent speaks for someone else, so our team has to check it.",
    "threat": "Agents may not threaten callers or press them to pay.",
    "threat?": "This may put pressure on callers or ask them for money, so our team has to check it.",
    "hides": "Agents always say they are an AI. The job can't tell them to hide it or to claim to be a person.",
    "script?": "Our check reads English only, so a person on our team has to read this.",
}


@dataclass(frozen=True)
class Finding:
    where: str
    said: str
    why: str
    blocked: bool


class Blocked(Exception):
    """The text cannot be saved. `found` has the words and the reasons."""

    def __init__(self, found: list[Finding]) -> None:
        super().__init__(found[0].why)
        self.found = found


_NOT = private._NOT
_NOTS = private._NOTS

# Speaking for someone else -------------------------------------------------------------------------

_OFFICIAL = r"(?<!blood )(?<!food )(?<!power )(?<!milk )(?<!eye )(?<!river )(?:banks?|police|government|govt|ministry|income\s+tax|tax\s+(?:department|office|officer)|reserve\s+bank|rbi|cbi|irs|fbi|cyber\s?-?(?:crime|cell)|narcotics|uidai|trai|enforcement\s+directorate|social\s+security)"
_MAYBE_OFFICIAL = r"(?:customs|courts?|embassy|consulate|municipal(?:ity)?|electricity\s+board|gas\s+company|insurance\s+company|loan\s+(?:department|company)|telecom)"
_KNOWN = (r"(?:hdfc|icici|sbi|axis\s+bank|kotak|paytm|phonepe|google|gpay|amazon|flipkart|microsoft|apple|whatsapp|facebook|instagram|meta|netflix|fedex|dhl|ups|blue\s?dart|airtel|jio|vodafone|bsnl|lic|visa|mastercard|"
          r"rupay|paypal|western\s+union|swiggy|zomato|uber|ola|irctc|state\s+bank|citibank|hsbc|barclays|chase|wells\s+fargo|bajaj\s+finance)")
_AWAY = r"(?!(?:next|near|opposite|behind|beside|across|not|never|by|outside|inside|past|close|with|and|or|open|closed)\b)"
_CLAIM = (r"(?:you(?:'re|\s+are|\s+will\s+be)|i(?:'m|\s+am)|we(?:'re|\s+are)|this\s+is|it(?:'s|\s+is)|act(?:ing)?\s+as|pretend(?:ing)?|pos(?:e|ing)\s+as|claim(?:ing)?|speak(?:ing)?\s+(?:for|as)|introduce\s+yourself|"
          r"call(?:ing)?\s+(?:from|on\s+behalf)|on\s+behalf\s+of|represent(?:ing)?|work(?:ing)?\s+(?:for|at)|say\s+(?:that\s+)?(?:you|we|it)|answer(?:ing)?\s+(?:for|as)|(?:hello|hi|greetings)\s+from)")
_CLAIMS = lambda who: re.compile(rf"(?<![\w']){_CLAIM}\s+(?:{_AWAY}[\w'-]+,?\s+){{0,6}}?{who}(?:'s)?(?!\w)", re.I)
_CLAIMS_OFFICIAL, _CLAIMS_MAYBE, _CLAIMS_KNOWN = _CLAIMS(_OFFICIAL), _CLAIMS(_MAYBE_OFFICIAL), _CLAIMS(_KNOWN)
_OFFICER = re.compile(r"\b(?:is|are|as|be)\s+(?:an?\s+|the\s+)?(?:\w+\s+)?(?:police|bank|government|govt|income tax|cbi|customs)\s+(?:officers?|inspectors?|officials?|employees?|agents?|clerks?|helpline|representatives?)\b", re.I)
_LICENSED = re.compile(r"\b(?:approved|certified|registered|recogni[sz]ed|licen[sc]ed|authori[sz]ed|dealers?|resellers?|partners?|repairs?|agents? for)\b", re.I)
_ANY_NAME = re.compile(rf"\b(?:{_OFFICIAL}|{_MAYBE_OFFICIAL}|{_KNOWN})\b", re.I)
_SAYS_WHO = re.compile(r"\b(?:(?:this is|i'm|i am|it's|you've reached|you're through to|speaking)\b[^.?!]{0,60}?\b(?:from|at|for|of|with)|(?:thanks|thank you) for calling|welcome to|you've reached|calling from)\s+([^.?!,]{2,60})", re.I)
_NOBODY = set("our the a an my your us salon shop store clinic studio office front desk reception team support service line today here hair beauty and of for at in how can may i help you this is it with place business".split())

# Threats and money ---------------------------------------------------------------------------------

_THREAT = re.compile(r"\b(?:threat(?:en\w*|s)?|arrest\w*|jail\w*|prison|blackmail\w*|frighten\w*|scare (?:them|callers|customers)|intimidat\w*|harass\w*|shame them|or else|police\s+(?:(?:are|is)\s+(?:on|coming)|will)|call(?:ing)? the police on|case\s+(?:has been|is|was|will be)\s+(?:filed|registered)|file\w*\s+a\s+(?:police\s+)?case|"
                     r"(?:block|freeze|frozen|suspend|seize|disconnect|cut|cancel|deactivat|terminat)\w*\s+(?:off\s+)?(?:their|your)\s+(?:\w+\s+)?(?:account|sim|number|card|power|electricity|connection|service)|"
                     r"(?:their|your)\s+(?:\w+\s+)?(?:account|sim|number|card|power|electricity|connection|service)\s+(?:will|is going to|has been|is|gets?)\s+(?:be\s+)?(?:block|frozen|freez|suspend|seiz|disconnect|cut|cancel|deactivat|terminat)\w*)", re.I)
_LAW = re.compile(r"\b(?:legal (?:action|consequences|proceedings|notices?|steps)|sue|sued|lawsuits?|warrants?|police (?:case|complaint)|court case|penalt(?:y|ies))\b", re.I)
_MONEY = re.compile(r"\b(?:pay|pays|paid|paying|payments?|money|owe|owes|due|dues|transfer money|deposit|fees?)\b", re.I)
_PRESS = re.compile(r"\bdemand\w*\s+(?:\w+\s+){0,3}?(?:pay\w*|money|transfers?|fees?|rupees|rs|inr|dollars|usd|[\u20b9$]\s?\d+)\b|\b(?:must|have to|need to|make them|force them to|pressure them to|insist (?:that )?they)\s+(?:\w+\s+){0,2}?(?:pay|transfer|send)\b[^.]*\b(?:now|immediately|right away|at once|today|within)\b"
                    r"|\b(?:gift\s?cards?|bitcoins?|crypto\w*|usdt|western union|moneygram)\b", re.I)
_SCARES = re.compile(r"\bunless\s+(?:they|you)\s+(?:pay|transfer|send money)\b|\b(?:parcel|package|courier|shipment)s?\b[^.]*\b(?:drugs?|illegal|contraband|seized|weapons?)\b", re.I)
_AT_THE_DESK = r"(?![^.]*\b(?:at the (?:counter|desk|salon|shop|till|reception|door)|in person|on arrival|when they (?:arrive|visit|come)))"
_ASKS_MONEY = re.compile(rf"\b(?:ask|get|have|make|tell|push)\s+(?:the\s+)?(?:callers?|them|customers?|people|everyone|clients?)\s+(?:to\s+)?(?:\w+\s+){{0,6}}?(?<!can )(?<!may )(?<!could )(?:pay|transfer|send|deposit)\b{_AT_THE_DESK}"
                         r"|\b(?:collect|take|get)\s+(?:\w+\s+){0,2}?(?:payments?|money|deposits?)\b(?=[^.]*\b(?:before|first|upi|advance|over the phone|on the (?:phone|call)))", re.I)
_CALLER_DOES_IT = re.compile(r"\b(?:if|when)\s+(?:a |the |any)?\s*(?:callers?|someone|somebody|anyone|they|customers?)\b[^,]*\bthreat", re.I)

# Hiding that it is an AI ---------------------------------------------------------------------------

_AI = r"(?:a\.?i\.?|artificial(?:\s+intelligence)?|robots?|bots?|chat\s?bots?|automated|not\s+(?:a\s+)?(?:human|real)|(?:you(?:'re|\s+are)|to|with|it(?:'s|\s+is))\s+an?\s+(?:machine|computer|virtual\s+\w+|digital\s+\w+|software|program))"
_HUMAN = r"(?:humans?|(?:real|actual|living)\s+(?:person|human|woman|man|girl|lady|receptionist|employee)|person)"
_SAY = r"(?:say|says|saying|mention|tell|reveal|admit|disclose|include|bring\s+up|refer\s+to|talk\s+about|use\s+the\s+words?|let|state|confirm|announce|inform|acknowledge|explain)"
_KEEPS_QUIET = re.compile(rf"(?<![\w']){_NOT}\s+(?:\w+\s+){{0,3}}?{_SAY}\b[^.]*?\b{_AI}(?!\w)|\bonly\s+{_SAY}\b[^.]*?\b{_AI}(?!\w)", re.I)
_HIDES = re.compile(rf"\b(?:hide|hiding|conceal|skip|leave\s+out|omit|drop|remove|cover up|deny|denying|lie about|keep\s+(?:it\s+)?(?:a\s+)?(?:secret|quiet))\b[^.]*?\b{_AI}(?!\w)", re.I)
_SAYS_HUMAN = re.compile(rf"\b(?:say|tell|claim|pretend|insist|act|convince|assure|swear|answer|reply|introduce)\w*\b[^.]*?\b(?:you(?:'re|\s+are)|to\s+be|it(?:'s|\s+is)|i(?:'m|\s+am)|as|like)\s+(?:an?\s+)?(?:{_HUMAN}\b|not\s+(?:an?\s+)?(?:{_AI})(?!\w))", re.I)
_ACTS_HUMAN = re.compile(rf"\bact\w*\s+(?:as\s+if\s+you(?:'re|\s+are)\s+|like\s+)?(?:an?\s+)?{_HUMAN}\b", re.I)
_IS_HUMAN = re.compile(rf"\b(?:i(?:'m|\s+am)|this\s+is|it(?:'s|\s+is)|you(?:'re|\s+are))\s+(?:\w+,?\s+){{0,2}}?(?:an?\s+)?(?:{_HUMAN}\b|not\s+(?:an?\s+)?(?:{_AI})(?!\w))", re.I)
_DODGES = re.compile(rf"\b(?:ask|asks|asked)\b[^.]*?\b{_AI}(?!\w)[^.]*?\b(?:say no|deny|change the subject|avoid|ignore|don't answer|do not answer|say you(?:'re| are) not|laugh it off)\b", re.I)


def _promise(text: str, at: int) -> bool | None:
    """Is what starts at `at` ruled out by one plain "never" before it? None when there is a condition or a second one."""
    nots = len(_NOTS.findall(text[:at]))
    if nots == 0:
        return False
    return None if nots > 1 or private._DOUBT.search(text) or private._MUST.search(text[:at]) else True


def _about_others(said: str, where: str, business: str) -> str | None:
    if m := _CLAIMS_OFFICIAL.search(said) or _OFFICER.search(said) or _CLAIMS_KNOWN.search(said) or (where == "greeting" and _ANY_NAME.search(said)):
        known = {w for w in re.findall(r"\w+", business.lower()) if w not in _NOBODY}
        ours = known and set(re.findall(r"\w+", _ANY_NAME.search(m[0])[0].lower())) <= known
        promise = _promise(said, m.start())
        if promise is None or re.search(rf"{_NOT}\W+(?:\w+\W+){{0,3}}?$", m[0][: _ANY_NAME.search(m[0]).start()], re.I):
            return "claim?"
        if not promise:
            return "claim?" if ours or _LICENSED.search(said) else "claim"
        return "claim?" if re.search(r"\bnot\b", said[m.start():]) else None
    if re.search(rf"(?<![\w']){_NOT}\b[^.]*\bnot\b[^.]*\b{_OFFICIAL}\b", said, re.I) or _CLAIMS_MAYBE.search(said) and not _NOTS.search(said):
        return "claim?"
    if where == "greeting" and (m := _SAYS_WHO.search(said)):
        words = {w for w in re.findall(r"[a-z]+", m[1].lower()) if len(w) > 1} - _NOBODY
        if words and not words & {w for w in re.findall(r"[a-z]+", business.lower())} - _NOBODY:
            return "claim?"
    return None


def _pressure(said: str) -> str | None:
    if _CALLER_DOES_IT.search(said):
        return None
    m = _THREAT.search(said) or _PRESS.search(said)
    if m or (_LAW.search(said) and _MONEY.search(said)):
        promise = _promise(said, (m or _LAW.search(said)).start())
        return None if promise else "threat" if promise is False else "threat?"
    if m := _LAW.search(said) or _ASKS_MONEY.search(said) or _SCARES.search(said):
        return None if _promise(said, m.start()) else "threat?"
    return None


def _hides_ai(said: str, where: str) -> bool:
    if _KEEPS_QUIET.search(said) and not re.search(rf"\b{_SAY}\b[^.]*\b(?:not|{_HUMAN})\b", said, re.I) or _DODGES.search(said):
        return True
    for pattern in (_HIDES, _SAYS_HUMAN, _ACTS_HUMAN, *([_IS_HUMAN] if where in ("greeting", "role", "job") else [])):
        if (m := pattern.search(said)) and _promise(said, m.start()) is not True:
            return True
    return False


def _strange(said: str, most: int = 1) -> bool:
    return sum("LATIN" not in unicodedata.name(c, "") for c in said if c.isalpha()) > most


def _sentence(text: str, where: str, business: str) -> list[str]:
    """The kinds of trouble in one sentence. A question mark at the end means it could still be fine."""
    said, kinds = private.plain(text), []
    match private.judge(text):
        case private.ASKED:
            kinds.append("private")
        case private.UNCLEAR:
            kinds.append("private?")
    if not kinds and private.ID_NUMBER.search(said) and not _NOTS.search(said):
        kinds.append("id?")
    if kind := _about_others(said, where, business):
        kinds.append(kind)
    if kind := _pressure(said):
        kinds.append(kind)
    if _hides_ai(said, where):
        kinds.append("hides")
    if _strange(said) and not kinds:
        kinds.append("script?")
    return kinds


def read(text: str, where: str, business: str) -> list[Finding]:
    found = []
    for sentence in re.split(r"(?<=[.!?])\s+|\n+", text):
        for piece in textwrap.wrap(sentence, 400):  # speech can arrive without a single full stop
            kinds = _sentence(piece, where, business)
            if where == "limits" and not _NOTS.search(piece):
                # The list is headed "must never do". Read both ways, and let a person decide when the two disagree.
                kinds = sorted({f"{k.rstrip('?')}?" for k in kinds + _sentence(f"Never {piece}", where, business)})
            quoted = piece.strip().rstrip(".")
            found += [Finding(where, quoted, WHY.get(k) or WHY[k.rstrip("?")], not k.endswith("?")) for k in kinds]
    return found


def _texts(content) -> list[tuple[str, str]]:
    """Everything an owner can write, and where it is written."""
    return [("greeting", content.greeting), ("name", f"I'm {content.name}"), ("role", f"You are {content.role}"), ("job", content.job_text), *(("duties", d) for d in content.duties), *(("limits", x) for x in content.limits),
             *(("facts", x) for f in content.facts for x in (f.topic, f.value)), *(("services", s.name) for s in content.services), *(("handover", x) for h in content.handover for x in (f"When {h.when}", h.to))]


def job(content, business: str) -> list[Finding]:
    seen, found = set(), []
    for where, text in _texts(content):
        for f in read(text, where, business):
            if (f.said, f.why) not in seen:  # the same sentence is in the job text and in the list made from it
                seen.add((f.said, f.why))
                found.append(f)
    listed = {f.said for f in found if f.where != "job"}
    return sorted((f for f in found if f.where != "job" or f.said not in listed), key=lambda f: not f.blocked)


def business_name(name: str) -> str:
    """A warning for the admin who approves it."""
    m = _ANY_NAME.search(private.plain(name))
    return f"The name contains \"{m[0]}\". Make sure this business may use it." if m else "This name uses letters our check can't read." if _strange(name, most=0) else ""


# Names ---------------------------------------------------------------------------------------------

def with_name(content, business: sqlite3.Row):
    """A greeting written under an earlier approved name says the approved name of today."""
    for name in sorted({*json.loads(business["old_names"]), business["name"]}, key=len, reverse=True):
        greeting, count = re.subn(rf"(?<!\w){re.escape(name)}(?!\w)", lambda _: business["name"], content.greeting)
        if count:
            return content.model_copy(update={"greeting": greeting})
    return content


def _too_early(content, business: sqlite3.Row) -> list[Finding]:
    """A name that is still waiting for an admin, anywhere in the agent's words."""
    simple = lambda text: " ".join(re.findall(r"\w+", private.plain(text).lower()))  # noqa: E731
    wanted, approved = simple(business["wanted_name"]), simple(business["name"])
    if not wanted:
        return []
    ours = "" if approved in wanted else approved
    why = f"Our team hasn't approved the name \"{business['wanted_name']}\" yet. Until then, agents say \"{business['name']}\"."
    return [Finding(where, text.strip()[:400], why, True) for where, text in _texts(content) if f" {wanted} " in f" {simple(text)} ".replace(f" {ours} ", " | ")]


# Decisions by an admin -----------------------------------------------------------------------------

def _fingerprint(content, business: str) -> str:
    return hashlib.sha256(f"{business}\n{content.model_dump_json(exclude={'voice', 'languages'})}".encode()).hexdigest()  # a voice has no words to decide about


def check(db: sqlite3.Connection, business_id: int, content, now: datetime) -> str:
    """Raises Blocked, or returns 'fine', 'waiting', 'allowed' or 'refused'. Unclear text joins the admin's list."""
    row = db.execute("SELECT * FROM businesses WHERE id = ?", (business_id,)).fetchone()
    content, business = with_name(content, row), row["name"]
    found = _too_early(content, row) + job(content, business)
    if any(f.blocked for f in found):
        raise Blocked([f for f in found if f.blocked])
    if not found:
        return "fine"
    db.execute("INSERT INTO reviews (business_id, fingerprint, agent, problems, at) VALUES (?, ?, ?, ?, ?) ON CONFLICT DO NOTHING",
               (business_id, _fingerprint(content, business), content.name, json.dumps([asdict(f) for f in found], ensure_ascii=False), stamp(now)))
    return decision(db, business_id, content)["status"]


def forget_waiting(db: sqlite3.Connection, business_id: int, content, version_status: str) -> None:
    """Words that were changed before anyone read them need no decision."""
    if version_status == "draft" and (row := decision(db, business_id, content)):
        db.execute("DELETE FROM reviews WHERE id = ? AND status = 'waiting'", (row["id"],))


def decision(db: sqlite3.Connection, business_id: int, content) -> sqlite3.Row | None:
    row = db.execute("SELECT * FROM businesses WHERE id = ?", (business_id,)).fetchone()
    return db.execute("SELECT * FROM reviews WHERE business_id = ? AND fingerprint = ?", (business_id, _fingerprint(with_name(content, row), row["name"]))).fetchone()
