"""The voices callers hear on real calls. voices.json is the only list, taken from Twilio's Conversation Relay docs."""
import json
from dataclasses import dataclass
from functools import cache
from pathlib import Path


@dataclass(frozen=True)
class RelayVoice:
    id: str
    name: str
    style: str
    accent: str
    sex: str
    provider: str
    voice: str
    language: str
    backup: dict


@cache
def _file() -> dict:
    return json.loads(Path(__file__).with_name("voices.json").read_text())


@cache
def every() -> tuple[RelayVoice, ...]:
    return tuple(RelayVoice(**v) for v in _file()["voices"])


def find(voice_id: str, currency: str) -> RelayVoice:
    """The chosen voice, or the usual one for this business."""
    usual = _file()["usual"]
    by_id = {v.id: v for v in every()}
    return by_id.get(voice_id) or by_id[usual.get(currency, usual["other"])]


def temporary() -> str:
    return _file()["temporary"]["name"]
