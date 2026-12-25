"""Real phone calls through Twilio, tested with messages in the format its documentation shows. No real call has been made yet."""
import base64
import hashlib
import hmac
import json
import xml.etree.ElementTree as ET

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from starlette.websockets import WebSocketDisconnect

from app import accounts, agents, limits, phone
from app.api import create_app
from app.model import ScriptedModel, Tool

from .conftest import confirmed, salon_content

HOME = "https://calls.example.com"
TOKEN, SID, CALL = "twilio-test-token", "AC" + "a" * 32, "CA" + "1" * 32
OURS, CALLER = "+14155550199", "+919876543210"


def sign(url, params=None, token=TOKEN):
    """Exactly as Twilio describes it: the address, then every parameter by name, then HMAC-SHA1 and base64."""
    text = url + "".join(k + v for k, v in sorted((params or {}).items()))
    return base64.b64encode(hmac.new(token.encode(), text.encode(), hashlib.sha1).digest()).decode()


class Line:
    """The app with a live number, and Twilio's side of a call."""

    def __init__(self, settings, clock, db, salon):
        settings.twilio_account_sid, settings.twilio_auth_token, settings.twilio_url = SID, SecretStr(TOKEN), HOME
        settings.anthropic_api_key = SecretStr("ai-secret-key")
        self.db, self.salon, self.settings, self.clock = db, salon, settings, clock
        self.app = create_app(settings, clock)
        self.script = [["We open at ten."]]
        self.app.state.phone.make_model = lambda *_: ScriptedModel(self.script)
        self.app.state.phone.pace = phone.Pace(quiet=60, speaks=100_000)  # speech takes no time in these tests
        db.execute("UPDATE versions SET status = 'live' WHERE id = ?", (salon[1],))
        db.execute("INSERT INTO phone_numbers (number, provider, status, business_id, version_id) VALUES (?, 'twilio', 'live', ?, ?)", (OURS, *salon))

    def post(self, c, path, signature=None, **params):
        params = {"AccountSid": SID, "CallSid": CALL, "From": CALLER, "To": OURS, "Direction": "inbound"} | params
        return c.post(path, data=params, headers={"X-Twilio-Signature": signature or sign(HOME + path, params)})

    def ring(self, c, **params):
        answer = self.post(c, "/twilio/voice", **params)
        assert answer.status_code == 200, answer.text
        return ET.fromstring(answer.text)

    def open(self, c, signature=None, address="wss://calls.example.com/twilio/relay"):
        return c.websocket_connect("/twilio/relay", headers={"X-Twilio-Signature": signature or sign(address)})


@pytest.fixture
def line(settings, clock, db, salon):
    made = Line(settings, clock, db, salon)
    with TestClient(made.app, base_url="http://calls.example.com") as c:
        made.client = c
        yield made


def setup(**more):
    return {"type": "setup", "sessionId": "VX" + "2" * 32, "accountSid": SID, "callSid": CALL, "from": CALLER, "to": OURS, "direction": "inbound", "callStatus": "RINGING", "customParameters": {}} | more


def reply(ws):
    """Everything the agent says until it marks the end of its turn."""
    said = ""
    while True:
        m = ws.receive_json()
        if m["type"] != "text":
            return said.strip(), m
        said += m["token"]
        if m["last"]:
            return said.strip(), None


def relay(answer):
    return answer.find("./Connect/ConversationRelay")


def test_a_call_to_a_live_number_connects_to_the_right_agent_in_its_own_voice(line):
    twiml = line.ring(line.client)
    r = relay(twiml)
    assert r.get("url") == "wss://calls.example.com/twilio/relay" and twiml.find("./Connect").get("action") == f"{HOME}/twilio/after-relay"
    assert "AI" in r.get("welcomeGreeting") and r.get("welcomeGreetingInterruptible") == "any"
    assert (r.get("ttsProvider"), r.get("voice"), r.get("language"), r.get("transcriptionProvider"), r.get("dtmfDetection")) == ("Google", "en-IN-Chirp3-HD-Zephyr", "en-IN", "Deepgram", "true")
    assert (r.get("transcriptionLanguage"), r.get("speechModel")) == ("multi", "flux")
    assert [(x.get("code"), x.get("voice")) for x in r.findall("Language")] == [("en-IN", "en-IN-Chirp3-HD-Zephyr"), ("hi-IN", "hi-IN-Chirp3-HD-Zephyr"), ("mr-IN", "mr-IN-Chirp3-HD-Zephyr")]
    call = line.db.execute("SELECT * FROM calls").fetchone()
    assert (call["channel"], call["provider_id"], call["caller"], call["version_id"]) == ("phone", CALL, CALLER, line.salon[1])


@pytest.mark.parametrize("bad", ["", "AAAA", sign(HOME + "/twilio/voice", {"CallSid": CALL}), "not base64 \N{SNOWMAN}".encode()])
def test_a_request_that_twilio_did_not_sign_is_refused(line, bad):
    params = {"AccountSid": SID, "CallSid": CALL, "From": CALLER, "To": OURS}
    assert line.client.post("/twilio/voice", data=params, headers={"X-Twilio-Signature": bad}).status_code == 403
    assert line.client.post("/twilio/voice", data=params).status_code == 403
    assert line.db.execute("SELECT count(*) FROM calls").fetchone()[0] == 0


def test_without_keys_nothing_answers(settings, clock, db, salon):
    with TestClient(create_app(settings, clock)) as c:
        assert c.post("/twilio/voice", data={"CallSid": CALL}, headers={"X-Twilio-Signature": sign(HOME + "/twilio/voice", {"CallSid": CALL}, "")}).status_code == 403


def test_another_twilio_account_is_refused(line):
    assert line.post(line.client, "/twilio/voice", AccountSid="AC" + "b" * 32).status_code == 403


def test_twilio_asking_twice_opens_one_call(line):
    line.ring(line.client)
    line.ring(line.client)
    assert line.db.execute("SELECT count(*) FROM calls").fetchone()[0] == 1


def test_a_number_nobody_answers_gets_a_polite_message(line):
    twiml = line.ring(line.client, To="+14155550111")
    assert "isn't taking calls" in twiml.findtext("Say") and twiml.find("Hangup") is not None and relay(twiml) is None


def test_a_suspended_business_does_not_answer(line):
    line.db.execute("UPDATE businesses SET status = 'suspended'")
    assert relay(line.ring(line.client)) is None


def test_a_conversation_in_the_documented_messages(line):
    line.script = [["We open at ten, ", "and close at eight."]]
    line.ring(line.client)
    with line.open(line.client) as ws:
        ws.send_json(setup())
        ws.send_json({"type": "prompt", "voicePrompt": "When do you open?", "lang": "en-IN", "last": True})
        said, _ = reply(ws)
        assert said == "We open at ten, and close at eight."
    line.post(line.client, "/twilio/after-relay", SessionStatus="ended", CallStatus="completed")
    row = line.db.execute("SELECT c.outcome, t.lines FROM calls c JOIN transcripts t ON t.call_id = c.id").fetchone()
    assert row["outcome"] == "answered" and [who for who, _ in json.loads(row["lines"])] == ["agent", "caller", "agent"]


def test_words_still_being_said_are_not_an_answer(line):
    line.ring(line.client)
    with line.open(line.client) as ws:
        ws.send_json(setup())
        ws.send_json({"type": "prompt", "voicePrompt": "When do", "lang": "en-IN", "last": False})
        ws.send_json({"type": "prompt", "voicePrompt": "When do you open?", "lang": "en-IN", "last": True})
        assert reply(ws)[0] == "We open at ten."
    line.post(line.client, "/twilio/status", CallStatus="completed")
    assert [who for who, _ in json.loads(line.db.execute("SELECT lines FROM transcripts").fetchone()[0])] == ["agent", "caller", "agent"]


def book():
    return Tool("book_appointment", {"service": "haircut", "day": "friday", "time": "11:00", "name": "Riya"})


def test_an_interruption_keeps_only_what_was_heard_and_a_yes_then_saves_nothing(line):
    line.script = [[book()], ["Which day would you like?"]]
    line.ring(line.client)
    with line.open(line.client) as ws:
        ws.send_json(setup())
        ws.send_json({"type": "prompt", "voicePrompt": "A haircut on Friday at eleven. It's Riya.", "lang": "en-IN", "last": True})
        said, _ = reply(ws)
        assert said.endswith("?")
        ws.send_json({"type": "interrupt", "utteranceUntilInterrupt": "So that's a", "durationUntilInterruptMs": 640})
        ws.send_json({"type": "prompt", "voicePrompt": "Yes.", "lang": "en-IN", "last": True})
        reply(ws)
    assert line.db.execute("SELECT count(*) FROM appointments").fetchone()[0] == 0


def test_the_keypad_confirms_a_booking(line):
    line.script = [[book()]]
    line.ring(line.client)
    with line.open(line.client) as ws:
        ws.send_json(setup())
        ws.send_json({"type": "prompt", "voicePrompt": "A haircut on Friday at eleven. It's Riya.", "lang": "en-IN", "last": True})
        reply(ws)
        ws.send_json({"type": "dtmf", "digit": "1"})
        reply(ws)
    assert line.db.execute("SELECT count(*) FROM appointments").fetchone()[0] == 1


def with_handover(line):
    line.db.execute("UPDATE businesses SET contact_name = 'Asha', contact_phone = '+919811112222' WHERE id = ?", (line.salon[0],))
    confirmed(line.db, line.salon[0], "+919811112222")


def ask_for_a_person(line):
    line.ring(line.client)
    with line.open(line.client) as ws:
        ws.send_json(setup())
        ws.send_json({"type": "prompt", "voicePrompt": "Can I talk to a real person please?", "lang": "en-IN", "last": True})
        said, _ = reply(ws)
        assert ws.receive_json()["type"] == "end"
    return said


def test_a_caller_who_asks_is_put_through_from_our_number_for_a_limited_time(line):
    with_handover(line)
    ask_for_a_person(line)
    dial = ET.fromstring(line.post(line.client, "/twilio/after-relay", SessionStatus="ended", CallStatus="in-progress").text).find("Dial")
    assert dial.findtext("Number") == "+919811112222" and (dial.get("callerId"), dial.get("timeLimit"), dial.get("action")) == (OURS, "300", f"{HOME}/twilio/after-transfer")
    done = ET.fromstring(line.post(line.client, "/twilio/after-transfer", DialCallStatus="completed", DialCallDuration="42").text)
    assert done.find("Hangup") is not None
    assert line.db.execute("SELECT outcome FROM calls").fetchone()[0] == "transferred"


@pytest.mark.parametrize("status", ["busy", "no-answer", "failed", "canceled"])
def test_when_nobody_picks_up_the_same_agent_takes_a_message(line, status):
    with_handover(line)
    ask_for_a_person(line)
    line.post(line.client, "/twilio/after-relay", SessionStatus="ended", CallStatus="in-progress")
    again = ET.fromstring(line.post(line.client, "/twilio/after-transfer", DialCallStatus=status).text)
    assert relay(again) is not None and relay(again).get("welcomeGreeting") is None
    with line.open(line.client) as ws:
        ws.send_json(setup())
        said, _ = reply(ws)
        assert "message" in said.lower()
    assert line.db.execute("SELECT count(*) FROM calls").fetchone()[0] == 1


def test_a_line_that_drops_goes_on_where_it_was(line):
    line.script = [["We open at ten."], ["And we close at eight."]]
    line.ring(line.client)
    with line.open(line.client) as ws:
        ws.send_json(setup())
        ws.send_json({"type": "prompt", "voicePrompt": "When do you open?", "lang": "en-IN", "last": True})
        reply(ws)
    with line.open(line.client) as ws:
        ws.send_json(setup(connectionType="reconnect", reconnectAttempt=1))
        assert reply(ws)[0]
        ws.send_json({"type": "prompt", "voicePrompt": "And when do you close?", "lang": "en-IN", "last": True})
        assert reply(ws)[0] == "And we close at eight."
    assert line.db.execute("SELECT count(*) FROM calls").fetchone()[0] == 1


def refused(line, first, signature=None):
    with pytest.raises(WebSocketDisconnect) as no, line.open(line.client, signature) as ws:
        ws.send_text(first if isinstance(first, str) else json.dumps(first))
        ws.receive_json()
    return no.value.code == 1008


def test_the_connection_is_only_for_twilio_and_only_for_a_call_that_is_ringing(line):
    assert refused(line, setup(), "AAAA")
    assert refused(line, setup())  # nobody is ringing
    line.ring(line.client)
    assert refused(line, setup(callSid="CA" + "9" * 32))
    assert refused(line, setup(accountSid="AC" + "b" * 32))
    assert refused(line, "not json")
    assert refused(line, {"type": "prompt", "voicePrompt": "Hello", "last": True})


def test_private_numbers_on_the_phone_are_never_kept(line):
    line.ring(line.client)
    with line.open(line.client) as ws:
        ws.send_json(setup())
        ws.send_json({"type": "prompt", "voicePrompt": "My card is 4111 1111 1111 1111", "lang": "en-IN", "last": True})
        reply(ws)
    line.post(line.client, "/twilio/status", CallStatus="completed", CallDuration="61")
    assert "4111" not in line.db.execute("SELECT lines FROM transcripts").fetchone()[0]


def test_twilio_says_how_long_it_was_and_the_cost_is_counted(line):
    line.ring(line.client)
    line.post(line.client, "/twilio/status", CallStatus="completed", CallDuration="61")
    row = line.db.execute("SELECT seconds, phone_micros FROM usage").fetchone()
    assert row["seconds"] == 61 and row["phone_micros"] == round(2 * phone.IN_MINUTE * 1_000_000)  # started minutes are charged in full
    line.post(line.client, "/twilio/status", CallStatus="completed", CallDuration="61")
    assert line.db.execute("SELECT count(*) FROM usage").fetchone()[0] == 1


def test_a_call_that_breaks_tries_the_other_voice_once_and_then_ends_politely(line):
    line.ring(line.client)
    again = relay(ET.fromstring(line.post(line.client, "/twilio/after-relay", SessionStatus="failed", CallStatus="in-progress", ErrorCode="64102").text))
    assert (again.get("ttsProvider"), again.get("voice"), again.get("welcomeGreeting")) == ("Amazon", "Kajal-Generative", None)
    assert again.get("transcriptionLanguage") is None and again.findall("Language") == []  # only what surely works
    twiml = ET.fromstring(line.post(line.client, "/twilio/after-relay", SessionStatus="failed", CallStatus="in-progress", ErrorCode="64102").text)
    assert twiml.findtext("Say") and twiml.find("Hangup") is not None
    assert line.db.execute("SELECT outcome FROM calls").fetchone()[0] in ("error", "left")


def test_suspending_a_business_ends_its_phone_calls(line):
    line.app.state.phone.pace = phone.Pace(quiet=60, speaks=100_000, look=0.05)
    line.ring(line.client)
    with line.open(line.client) as ws:
        ws.send_json(setup())
        ws.send_json({"type": "prompt", "voicePrompt": "When do you open?", "lang": "en-IN", "last": True})
        reply(ws)
        line.db.execute("UPDATE businesses SET status = 'suspended'")
        while (m := ws.receive_json())["type"] == "text":
            pass
        assert m["type"] == "end"


def test_only_phone_addresses_answer_through_the_public_address(line):
    """With a tunnel open, nothing but Twilio's own addresses may be reached from outside."""
    for path in ("/", "/api/me", "/admin/api/me", "/sign-in", "/demo"):
        assert line.client.get(path).status_code == 404, path
    assert line.client.get("/health").status_code == 200


def test_the_agents_version_is_the_live_one_even_when_a_newer_draft_exists(line):
    agents.save(line.db, line.salon[0], 1, salon_content(name="Mia"), line.clock())
    line.ring(line.client)
    assert line.db.execute("SELECT version_id FROM calls").fetchone()[0] == line.salon[1]


def test_a_call_from_the_browser_reaches_the_chosen_agent_once(line):
    """The owner's browser gets a pass. Twilio brings it back, and the call is the same as one from a phone."""
    line.settings.twilio_api_key, line.settings.twilio_api_secret, line.settings.twilio_app_sid = "SK1", SecretStr("app-secret"), "AP1"
    accounts.add_user(line.db, "asha@example.com", "a long test password", "owner", line.salon[0], line.clock())
    with TestClient(line.app, base_url="http://localhost:8000", headers={"sec-fetch-site": "same-origin"}) as owner:
        assert owner.post("/api/sign-in", json={"email": "asha@example.com", "password": "a long test password"}).status_code == 200
        given = owner.post("/api/calls/token", json={"agent": 1}).json()
    assert "app-secret" not in json.dumps(given)
    browser = {"From": "client:owner_1", "To": "", "pass": given["pass"]}
    assert relay(line.ring(line.client, **browser)).get("welcomeGreeting")
    assert line.db.execute("SELECT channel, caller FROM calls").fetchone()["channel"] == "browser"
    assert relay(line.ring(line.client, **browser | {"CallSid": "CA" + "7" * 32})) is None  # the pass is used up
    assert relay(line.ring(line.client, **browser | {"CallSid": "CA" + "8" * 32, "pass": "made up"})) is None


def test_a_forwarded_call_is_the_only_proof_that_forwarding_works(line):
    assert line.db.execute("SELECT forwarded_from FROM phone_numbers").fetchone()[0] is None
    line.ring(line.client, ForwardedFrom="+912222334455")
    assert line.db.execute("SELECT forwarded_from FROM phone_numbers").fetchone()[0] == "+912222334455"


def test_the_day_stops_at_our_own_limit(line):
    limits.add(line.db, "phone_seconds", 60 * line.settings.daily_phone_minutes, line.clock())
    assert relay(line.ring(line.client)) is None and line.db.execute("SELECT count(*) FROM calls").fetchone()[0] == 0


def test_a_hidden_caller_is_still_answered(line):
    assert relay(line.ring(line.client, From="anonymous")) is not None
    assert line.db.execute("SELECT caller FROM calls").fetchone()[0] is None


def test_the_browser_can_follow_its_own_call_and_nobody_elses(line):
    """The sound goes straight to Twilio, so the captions come from here."""
    line.settings.twilio_api_key, line.settings.twilio_api_secret, line.settings.twilio_app_sid = "SK1", SecretStr("app-secret"), "AP1"
    accounts.add_user(line.db, "asha@example.com", "a long test password", "owner", line.salon[0], line.clock())
    accounts.add_user(line.db, "omar@example.com", "a long test password", "owner", accounts.add_business(line.db, "Other Shop", line.clock()), line.clock())
    people = []
    for email in ("asha@example.com", "omar@example.com"):
        c = TestClient(line.app, base_url="http://localhost:8000", headers={"sec-fetch-site": "same-origin"})
        assert c.post("/api/sign-in", json={"email": email, "password": "a long test password"}).status_code == 200
        people.append(c)
    asha, omar = people
    line.ring(line.client, **{"From": "client:owner_1", "To": "", "pass": asha.post("/api/calls/token", json={"agent": 1}).json()["pass"]})
    with line.open(line.client) as ws:
        ws.send_json(setup())
        ws.send_json({"type": "prompt", "voicePrompt": "When do you open?", "lang": "en-IN", "last": True})
        reply(ws)
        seen = asha.get(f"/api/calls/live/{CALL}").json()
        assert not seen["over"] and {"who": "caller", "text": "When do you open?"} in seen["lines"]
        assert omar.get(f"/api/calls/live/{CALL}").status_code == 404 and line.client.get(f"/api/calls/live/{CALL}").status_code == 404
    line.post(line.client, "/twilio/status", CallStatus="completed", CallDuration="42")
    assert asha.get(f"/api/calls/live/{CALL}").json() == {"over": True, "result": "Asked a question. Nothing was saved", "lines": [], "reply": "", "notice": ""}
    assert line.db.execute("SELECT replies, typical_ms IS NOT NULL FROM calls").fetchone()[:] == (1, 1)


def test_the_page_may_reach_twilio_only_when_it_is_set_up(line):
    page = lambda: TestClient(line.app, base_url="http://localhost:8000").get("/health").headers["content-security-policy"]  # noqa: E731
    assert "twilio" not in page()
    line.settings.twilio_api_key, line.settings.twilio_api_secret, line.settings.twilio_app_sid = "SK1", SecretStr("app-secret"), "AP1"
    assert "wss://voice-js.roaming.twilio.com" in page() and "script-src" not in page()


def test_the_call_screen_uses_twilio_as_soon_as_its_keys_are_there(line):
    """Adding the keys is the only step. A free AI still only talks for demo businesses."""
    accounts.add_user(line.db, "asha@example.com", "a long test password", "owner", line.salon[0], line.clock())
    with TestClient(line.app, base_url="http://localhost:8000", headers={"sec-fetch-site": "same-origin"}) as owner:
        assert owner.post("/api/sign-in", json={"email": "asha@example.com", "password": "a long test password"}).status_code == 200
        assert owner.get("/api/preview").json()["twilio"] is False
        line.settings.twilio_api_key, line.settings.twilio_api_secret, line.settings.twilio_app_sid = "SK1", SecretStr("app-secret"), "AP1"
        now = owner.get("/api/preview").json()
        assert (now["twilio"], now["open"], now["practice"]) == (True, True, False)


def test_twilio_is_told_when_the_caller_speaks_another_language(line):
    line.script[:] = [["हाँ, हम खुले हैं।"], ["Yes, we are."]]
    line.ring(line.client)
    with line.open(line.client) as ws:
        ws.send_json(setup())
        ws.send_json({"type": "prompt", "voicePrompt": "क्या आप कल खुले हैं?", "lang": "hi-IN", "last": True})
        assert ws.receive_json() == {"type": "language", "ttsLanguage": "hi-IN", "ttsProvider": "Google", "voice": "hi-IN-Chirp3-HD-Zephyr"}
        assert reply(ws)[0] == "हाँ, हम खुले हैं।"
        ws.send_json({"type": "prompt", "voicePrompt": "And are you open on Friday?", "lang": "en-IN", "last": True})
        assert ws.receive_json() == {"type": "language", "ttsLanguage": "en-IN", "ttsProvider": "Google", "voice": "en-IN-Chirp3-HD-Zephyr"}
        assert reply(ws)[0] == "Yes, we are."


def test_an_agent_that_speaks_only_english_is_set_up_as_before(line, clock):
    from app import agents
    from .conftest import salon_content
    version = agents.create(line.db, line.salon[0], salon_content(languages=["en"]), clock())
    line.db.execute("UPDATE phone_numbers SET version_id = ?", (version,))
    line.db.execute("UPDATE versions SET status = 'live' WHERE id = ?", (version,))
    r = relay(line.ring(line.client))
    assert r.get("transcriptionLanguage") is None and r.findall("Language") == [] and r.get("language") == "en-IN"
