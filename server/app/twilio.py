"""Setting up Twilio, and checking it. Nothing here can buy a number, upgrade the account or spend money,
except two short calls: an admin's test call, and an owner's call that checks a number. Both need a clear yes.

Addresses and field names come from Twilio's documentation, read on 25 December 2026.
"""
import base64
import hashlib
import hmac
import json
import secrets
import sqlite3
from dataclasses import dataclass, field
from datetime import datetime

import httpx2

from . import history, numbers
from .settings import Settings

ACCOUNTS = "https://api.twilio.com/2010-04-01/Accounts"
BY_HAND = (
    "Accept the AI features addendum: Twilio Console > Voice > Settings > Privacy & Security. Conversation Relay does not work without it.",
    "Have a US number with voice: Console > Phone Numbers > Buy a number. A local one costs $1.15 a month, taken from your credit. This program never buys one.",
    "On a trial account, verify each phone you want to call: Console > Phone Numbers > Verified Caller IDs.",
    "For calls from the browser, make an API key: Console > Account > API keys, of the kind Standard. Put its two parts in .env as TWILIO_API_KEY and TWILIO_API_SECRET.",
)
TEST_CALL_SECONDS = 120


class TwilioProblem(Exception):
    """The text says what to do, and never contains a key."""


@dataclass
class Number:
    sid: str
    number: str
    answers_here: bool


@dataclass
class Report:
    account: str = ""
    balance: str = ""
    numbers: list[Number] = field(default_factory=list)
    india: bool | None = None
    india_price: str = ""
    missing: list[str] = field(default_factory=list)


class Twilio:
    def __init__(self, settings: Settings, transport: httpx2.AsyncBaseTransport | None = None) -> None:
        self.settings = settings
        sid = settings.twilio_account_sid
        self.base = f"{ACCOUNTS}/{sid}"
        self.http = httpx2.AsyncClient(auth=(sid, settings.twilio_auth_token.get_secret_value()), transport=transport, timeout=15)

    async def __aenter__(self) -> "Twilio":
        return self

    async def __aexit__(self, *_) -> None:
        await self.http.aclose()

    async def _ask(self, method: str, url: str, **form) -> dict:
        try:
            answer = await self.http.request(method, url, data=form or None)
        except httpx2.HTTPError:
            raise TwilioProblem("Twilio did not answer. Check this computer's internet connection.") from None
        if answer.status_code == 401:
            raise TwilioProblem("Twilio refused the keys. Copy the Account SID and Auth Token again from the first page of the Twilio Console.")
        if answer.status_code >= 400:
            try:
                why = str(answer.json().get("message", ""))[:200]
            except ValueError:
                why = ""
            raise TwilioProblem(f"Twilio said no ({answer.status_code}). {why}".strip())
        return answer.json()

    async def account(self) -> tuple[str, str]:
        """Its status and kind. The rest of the answer holds the auth token, so it goes no further than here."""
        a = await self._ask("GET", f"{self.base}.json")
        return str(a.get("status", "")), str(a.get("type", ""))

    async def balance(self) -> str:
        b = await self._ask("GET", f"{self.base}/Balance.json")
        return f"{b['balance']} {b['currency']}" if b.get("balance") and b.get("currency") else ""

    async def numbers(self) -> list[Number]:
        found = (await self._ask("GET", f"{self.base}/IncomingPhoneNumbers.json")).get("incoming_phone_numbers", [])
        return [Number(n["sid"], n["phone_number"], n.get("voice_url") == f"{self.settings.phone_url}/twilio/voice" and bool(self.settings.phone_url)) for n in found if (n.get("capabilities") or {}).get("voice")]

    async def india(self) -> bool:
        return bool((await self._ask("GET", "https://voice.twilio.com/v1/DialingPermissions/Countries/IN")).get("low_risk_numbers_enabled"))

    async def india_price(self) -> str:
        """Today's price for a minute to an Indian mobile."""
        p = await self._ask("GET", "https://pricing.twilio.com/v2/Voice/Countries/IN")
        mobile = [x for x in p.get("outbound_prefix_prices", []) if "mobile" in str(x.get("friendly_name", "")).lower()]
        highest = max((float(x["current_price"]) for x in mobile if x.get("current_price")), default=0)
        return f"{highest:.4f} {p.get('price_unit', 'USD').upper()} a minute" if highest else ""

    async def answer_here(self, number: Number) -> None:
        """Calls to this number come to us, and we hear when each one ends."""
        await self._ask("POST", f"{self.base}/IncomingPhoneNumbers/{number.sid}.json", VoiceUrl=f"{self.settings.phone_url}/twilio/voice", VoiceMethod="POST", StatusCallback=f"{self.settings.phone_url}/twilio/status", StatusCallbackMethod="POST")
        number.answers_here = True

    async def browser_app(self) -> str:
        """The app that calls from the browser go through. Made once, then found again and pointed here."""
        name = f"{self.settings.brand} browser calls"
        where = {"VoiceUrl": f"{self.settings.phone_url}/twilio/voice", "VoiceMethod": "POST", "StatusCallback": f"{self.settings.phone_url}/twilio/status", "StatusCallbackMethod": "POST"}
        known = next((a for a in (await self._ask("GET", f"{self.base}/Applications.json")).get("applications", []) if a.get("friendly_name") == name), None)
        if known:
            if known.get("voice_url") != where["VoiceUrl"]:
                await self._ask("POST", f"{self.base}/Applications/{known['sid']}.json", **where)
            return known["sid"]
        return (await self._ask("POST", f"{self.base}/Applications.json", FriendlyName=name, **where))["sid"]

    async def report(self) -> Report:
        r = Report()
        status, kind = await self.account()
        r.account = f"{kind} account, {status}"
        if status != "active":
            r.missing.append("The account is not active. Sign in to the Twilio Console to see why.")
        for name, ask in (("balance", self.balance), ("numbers", self.numbers), ("india", self.india), ("india_price", self.india_price)):
            try:
                setattr(r, name, await ask())
            except TwilioProblem as e:
                r.missing.append(f"Could not read this part: {name.replace('_', ' ')}. {e}")
        if not self.settings.phone_url:
            r.missing.append("Twilio cannot reach this computer yet. Set TWILIO_URL in .env to the https address of your secure tunnel.")
        if not r.numbers:
            r.missing.append("There is no number with voice on this account.")
        if r.india is False:
            r.missing.append("Calls to India are switched off, so callers can't be put through to an Indian phone. Allow India at Console > Voice > Settings > Geo permissions.")
        return r

    async def call_me(self, ours: str, to: str) -> str:
        """Twilio rings this phone, and the live agent talks when it is picked up. This uses credit."""
        made = await self._ask("POST", f"{self.base}/Calls.json", To=to, From=ours, Url=f"{self.settings.phone_url}/twilio/voice", Method="POST", StatusCallback=f"{self.settings.phone_url}/twilio/status", StatusCallbackMethod="POST", TimeLimit=str(TEST_CALL_SECONDS))
        return str(made.get("sid", ""))

    async def say_to(self, ours: str, to: str, words: str) -> None:
        """Twilio rings this phone and reads these words, given as TwiML. This uses credit."""
        await self._ask("POST", f"{self.base}/Calls.json", To=to, From=ours, Twiml=words, TimeLimit="60")


def keep_number(db: sqlite3.Connection, number: Number, now: datetime) -> bool:
    """Adds a number that answers here to the ones businesses can be given. False when it was already there."""
    full = numbers.to_international(number.number)
    if db.execute("SELECT 1 FROM phone_numbers WHERE number = ?", (full,)).fetchone():
        return False
    db.execute("INSERT INTO phone_numbers (number, provider, provider_id) VALUES (?, 'twilio', ?)", (full, number.sid))
    history.add(db, now, "Phone number added", detail=numbers.last_four(full))
    return True


def _part(data: dict) -> str:
    return base64.urlsafe_b64encode(json.dumps(data, separators=(",", ":")).encode()).decode().rstrip("=")


def browser_token(settings: Settings, identity: str, now: datetime, seconds: int = 600) -> str:
    """Lets one browser make calls through our app for a few minutes, and nothing else. The keys stay here."""
    start = int(now.timestamp())
    head = _part({"typ": "JWT", "alg": "HS256", "cty": "twilio-fpa;v=1"})
    body = _part({"jti": f"{settings.twilio_api_key}-{secrets.token_hex(8)}", "iss": settings.twilio_api_key, "sub": settings.twilio_account_sid, "iat": start, "exp": start + seconds,
                  "grants": {"identity": identity, "voice": {"outgoing": {"application_sid": settings.twilio_app_sid}}}})
    signed = hmac.new(settings.twilio_api_secret.get_secret_value().encode(), f"{head}.{body}".encode(), hashlib.sha256).digest()
    return f"{head}.{body}.{base64.urlsafe_b64encode(signed).decode().rstrip('=')}"
