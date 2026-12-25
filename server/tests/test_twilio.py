"""Setting up Twilio: it can be run twice, never spends anything, and never shows a key."""
import asyncio
import base64
import hashlib
import hmac
import json
from urllib.parse import parse_qs

import httpx2
import pytest
from pydantic import SecretStr

from app import cli, health, twilio

from .test_api import app, client, world  # noqa: F401

SID, TOKEN, HOME = "AC" + "a" * 32, "very-secret-token", "https://calls.example.com"


class Company:
    """Twilio's side of the setup, in the shapes its documentation shows. It remembers everything it was asked to do."""

    def __init__(self, numbers=("+14155550123",), status="active", india=True, refuse=False):
        self.asked, self.status, self.india, self.refuse = [], status, india, refuse
        self.numbers = [{"sid": f"PN{i}", "phone_number": n, "voice_url": "", "capabilities": {"voice": True, "sms": True}} for i, n in enumerate(numbers)]
        self.apps = []

    def __call__(self, request):
        path, form = request.url.path, {k: v[0] for k, v in parse_qs(request.content.decode()).items()}
        self.asked.append((request.method, str(request.url), form))
        if self.refuse or request.headers["authorization"] != "Basic " + base64.b64encode(f"{SID}:{TOKEN}".encode()).decode():
            return httpx2.Response(401, json={"message": "Authenticate"})
        if path == f"/2010-04-01/Accounts/{SID}.json":
            return httpx2.Response(200, json={"status": self.status, "type": "Trial", "auth_token": TOKEN})
        if path.endswith("/Balance.json"):
            return httpx2.Response(200, json={"balance": "14.35", "currency": "USD"})
        if path.endswith("/IncomingPhoneNumbers.json") and request.method == "GET":
            return httpx2.Response(200, json={"incoming_phone_numbers": self.numbers})
        if "/IncomingPhoneNumbers/" in path and request.method == "POST":
            number = next(n for n in self.numbers if n["sid"] in path)
            number["voice_url"] = form["VoiceUrl"]
            return httpx2.Response(200, json=number)
        if path.endswith("/Applications.json"):
            if request.method == "GET":
                return httpx2.Response(200, json={"applications": self.apps})
            self.apps.append({"sid": "AP1", "friendly_name": form["FriendlyName"], "voice_url": form["VoiceUrl"]})
            return httpx2.Response(201, json=self.apps[-1])
        if path == "/v1/DialingPermissions/Countries/IN":
            return httpx2.Response(200, json={"low_risk_numbers_enabled": self.india})
        if path == "/v2/Voice/Countries/IN":
            return httpx2.Response(200, json={"price_unit": "USD", "outbound_prefix_prices": [{"friendly_name": "India - Mobile", "current_price": "0.0496"}, {"friendly_name": "India", "current_price": "0.0699"}]})
        return httpx2.Response(404, json={"message": "Not found"})

    @property
    def changes(self):
        return [a for a in self.asked if a[0] != "GET"]


@pytest.fixture
def ready(settings):
    settings.twilio_account_sid, settings.twilio_auth_token, settings.twilio_url = SID, SecretStr(TOKEN), HOME
    return settings


def setup(settings, company, capsys, **more):
    cli.set_up_twilio(settings, transport=httpx2.MockTransport(company), **more)
    said = capsys.readouterr().out
    assert TOKEN not in said
    return said


def test_it_reports_everything_and_changes_nothing_without_a_yes(ready, db, capsys):
    company = Company()
    said = setup(ready, company, capsys, answer=lambda _: "no")
    for words in ("Trial account, active", "14.35 USD", "+1 415-555-0123", "Calls to India are allowed", "0.0496 USD a minute", "addendum"):
        assert words in said, words
    assert company.changes == [] and db.execute("SELECT count(*) FROM phone_numbers").fetchone()[0] == 0


def test_with_a_yes_the_number_answers_here_and_running_it_again_changes_nothing(ready, db, capsys):
    company = Company()
    setup(ready, company, capsys, answer=lambda _: "yes")
    method, url, form = company.changes[0]
    assert url.endswith(f"/{SID}/IncomingPhoneNumbers/PN0.json") and form == {"VoiceUrl": f"{HOME}/twilio/voice", "VoiceMethod": "POST", "StatusCallback": f"{HOME}/twilio/status", "StatusCallbackMethod": "POST"}
    row = db.execute("SELECT number, provider, provider_id, status, is_demo FROM phone_numbers").fetchone()
    assert tuple(row) == ("+14155550123", "twilio", "PN0", "free", 0)
    before = len(company.changes)
    said = setup(ready, company, capsys, answer=lambda _: pytest.fail("Nothing is left to ask"))
    assert "already" in said and len(company.changes) == before
    assert db.execute("SELECT count(*) FROM phone_numbers").fetchone()[0] == 1


def test_it_never_asks_twilio_to_buy_or_upgrade_anything(ready, db, capsys):
    company = Company(numbers=())
    said = setup(ready, company, capsys, answer=lambda _: "yes")
    assert "$1.15 a month" in said and "never buys" in said
    for method, url, _ in company.asked:
        assert method == "GET" or "/Applications" in url or "/IncomingPhoneNumbers/PN" in url, url  # a new number would be a POST to the list itself


def test_what_is_missing_is_said_in_words_to_act_on(settings, db, capsys):
    with pytest.raises(SystemExit) as no:
        cli.set_up_twilio(settings)
    assert "TWILIO_ACCOUNT_SID" in str(no.value) and "TWILIO_AUTH_TOKEN" in str(no.value)


def test_refused_keys_and_a_closed_country_are_explained(ready, db, capsys):
    with pytest.raises(SystemExit) as no:
        setup(ready, Company(refuse=True), capsys)
    assert "refused the keys" in str(no.value) and TOKEN not in str(no.value)
    assert "Geo permissions" in setup(ready, Company(india=False), capsys, answer=lambda _: "no")


def test_a_browser_gets_a_short_token_for_calls_only(ready, clock):
    ready.twilio_api_key, ready.twilio_api_secret, ready.twilio_app_sid = "SK1", SecretStr("app-secret"), "AP1"
    token = twilio.browser_token(ready, "owner_7", clock())
    head, body, signed = token.split(".")
    read = lambda part: json.loads(base64.urlsafe_b64decode(part + "=" * (-len(part) % 4)))
    assert read(head) == {"typ": "JWT", "alg": "HS256", "cty": "twilio-fpa;v=1"}
    body = read(body)
    assert (body["iss"], body["sub"], body["exp"] - body["iat"]) == ("SK1", SID, 600)
    assert body["grants"] == {"identity": "owner_7", "voice": {"outgoing": {"application_sid": "AP1"}}}
    good = hmac.new(b"app-secret", token.rpartition(".")[0].encode(), hashlib.sha256).digest()
    assert base64.urlsafe_b64decode(signed + "=" * (-len(signed) % 4)) == good and "app-secret" not in token


# The System page ------------------------------------------------------------------------------------

def _part(settings, company, clock):
    service = health.Health(settings, clock, httpx2.MockTransport(company))
    return asyncio.run(service.phone())


def test_the_system_page_says_what_is_wrong_and_how_to_fix_it(settings, clock, db):
    part = _part(settings, Company(), clock)
    assert (part.state, "run.py twilio" in part.fix) == ("not connected", True)
    settings.twilio_account_sid, settings.twilio_auth_token = SID, SecretStr(TOKEN)
    assert "TWILIO_URL" in _part(settings, Company(), clock).fix
    settings.twilio_url = HOME
    assert "refused the keys" in _part(settings, Company(refuse=True), clock).fix
    assert _part(settings, Company(status="suspended"), clock).detail == "The account is suspended."
    assert _part(settings, Company(), clock).detail == "No number sends its calls here."


def test_connected_never_claims_that_calls_work_before_a_real_one(ready, clock, db):
    company = Company()
    company.numbers[0]["voice_url"] = f"{HOME}/twilio/voice"
    part = _part(ready, company, clock)
    assert part.state == "connected" and "No real call has been answered yet" in part.detail and "test call" in part.fix


def test_a_test_call_needs_a_live_number_and_a_clear_yes(app, world, ready, db, monkeypatch):  # noqa: F811
    rung = []

    async def call_me(self, ours, to):
        rung.append((ours, to))
        return "CA1"
    monkeypatch.setattr(twilio.Twilio, "call_me", call_me)
    admin = client(app, "team@example.com", "/admin")
    ask = lambda **form: admin.post("/admin/api/test-call", json={"to": "98111 12222", "agree": True} | form)
    assert admin.get("/admin/api/test-call").json()["ready"] is False and ask().status_code == 409
    db.execute("INSERT INTO phone_numbers (number, provider, provider_id) VALUES ('+14155550123', 'twilio', 'PN0')")
    db.execute("UPDATE phone_numbers SET status = 'live', business_id = 1, version_id = 1 WHERE provider = 'twilio'")
    about = admin.get("/admin/api/test-call").json()
    assert about["ready"] and about["agent"] == "Maya" and about["india"] > about["us"] > 0
    assert ask(agree=False).status_code == 422 and ask(to="911").status_code == 422 and rung == []
    assert ask().status_code == 200 and rung == [("+14155550123", "+919811112222")]
    assert db.execute("SELECT detail FROM history WHERE what = 'Test call started'").fetchone()[0] == "ends in 2222"
    for other in (client(app), client(app, "asha@example.com")):
        assert other.get("/admin/api/test-call").status_code == 401 and other.post("/admin/api/test-call", json={"to": "+919811112222", "agree": True}).status_code == 401
