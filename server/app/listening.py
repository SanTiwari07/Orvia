"""Decides, in plain code, whether a caller clearly said yes, asked for a person, or is angry."""
import re

_YES = set("yes yeah yep yup yess sure ok okay correct right perfect absolutely definitely haan han please confirm confirmed".split())
_STARTS_YES = _YES - {"please", "right"}
_FILLER = set("please thanks thank you that's thats that is it's its it the a an go ahead do book sounds good great fine lovely ji sir madam so and i am i'm all for me at on in of with works brilliant".split())
_NO = set("no not nope don't dont never wait but actually instead or".split())


def _words(text: str) -> list[str]:
    return re.findall(r"[a-z0-9']+", text.lower().replace("’", "'"))


def is_clear_yes(text: str, read_back: str = "") -> bool:
    """True only when every word is agreement, politeness, or a detail that was just read back."""
    words = _words(text)
    if not words or _NO & set(words):
        return False
    agreed = _STARTS_YES & set(words) or re.search(r"\b(that's|thats|that is) (right|correct)\b|\b(go ahead|book it|please do|sounds good)\b", " ".join(words))
    return bool(agreed) and all(w in _YES or w in _FILLER or w in _words(read_back) for w in words)


_REFUSES_PERSON = re.compile(r"\b(don't|do not|no) (need|want|have) to (talk|speak)\b", re.I)
_PERSON = re.compile(
    r"\b(talk|speak|chat) (to|with) (someone|somebody|a (real |actual )?(person|human)|an? (agent|operator)|the (owner|manager|boss)|your (manager|boss))\b"
    r"|\b(real|actual) (person|human)\b|\b(want|need|get me|give me) (a|the) (human|person|manager|owner|operator)\b"
    r"|\bput me (through|on to)\b|\b(transfer|connect) me\b|\bis there (a|any) (human|person)\b", re.I)


def wants_person(text: str) -> bool:
    return bool(_PERSON.search(text)) and not _REFUSES_PERSON.search(text)


_CALM = re.compile(r"\b(not|isn't|aren't|never) (\w+ )?(angry|upset|furious|complaining)\b", re.I)
_ANGRY = re.compile(
    r"\b(angry|furious|livid|fed up|sick of (this|you)|ridiculous|unacceptable|outrageous|disgusting|disgraceful|pathetic|useless|how dare you)\b"
    r"|\b(is|was|are|were) (absolutely |so |really )?(terrible|awful|horrible|rubbish|a joke|the worst)\b"
    r"|\b(make|file|register|have) a (formal )?complaint\b|\bwaste of (my )?time\b|\b(bloody|damn|bullshit|fuck\w*|shit)\b", re.I)


def sounds_angry(text: str) -> bool:
    return bool(_ANGRY.search(text.replace("’", "'"))) and not _CALM.search(text.replace("’", "'"))
