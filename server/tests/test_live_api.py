"""The live connection: who may open it, with what, and how much they may send. The attacks are here too."""
import contextlib
import json
import time

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from starlette.websockets import WebSocketDisconnect

from app import accounts, agents, live_api, speech
from app.api import create_app
from app.model import ScriptedModel

from .conftest import salon_content
from .test_stopping import Ears, Voice

PASSWORD = "a long test password"
HOME = "http://localhost:8000"
ORIGIN = {"origin": HOME, "sec-fetch-site": "same-origin"}
SOUND = b"\1\0" * 1280  # 80 milliseconds


class Desk:
    """The app with hand-worked speech, and a demo salon, a real salon and someone else's demo salon."""

    def __init__(self, settings, clock, db):
        settings.deepgram_api_key = SecretStr("dg-secret-key")
        settings.anthropic_api_key = SecretStr("ai-secret-key")
        self.settings, self.db, self.clock, self.ears, self.voices = settings, db, clock, [], []
        self.app = create_app(settings, clock)
        self.calls = self.app.state.live
        self.calls.make_model = lambda *_: ScriptedModel([["We open at ten."]] * 5)
        self.words = []  # what each listener was told to expect
        self.calls.make_ears = lambda words: self.words.append(words) or self.ears.append(Ears()) or self.ears[-1]
        self.calls.make_voice = lambda: self.voices.append(Voice()) or self.voices[-1]
        self.agent = {}
        for who, demo in (("asha", True), ("omar", False), ("ravi", True)):
            business = accounts.add_business(db, f"{who} Salon", clock(), is_demo=demo)
            db.execute("UPDATE businesses SET status = 'approved' WHERE id = ?", (business,))
            version = agents.create(db, business, salon_content(greeting=f"Hi, this is Maya, the AI assistant at {who} Salon. How can I help?"), clock())
            self.agent[who] = db.execute("SELECT agent_id FROM versions WHERE id = ?", (version,)).fetchone()["agent_id"]
            accounts.add_user(db, f"{who}@example.com", PASSWORD, "owner", business, clock())

    def client(self, who=None, base=HOME, address="127.0.0.1", **headers):
        c = TestClient(self.app, base_url=base, client=(address, 5000), headers={"origin": base, "sec-fetch-site": "same-origin"} | headers)
        c.portal = self.portal  # one event loop for every connection, as on the real server
        if who:
            assert c.post("/api/sign-in", json={"email": f"{who}@example.com", "password": PASSWORD}).status_code == 200
        return c

    def ask(self, c, who="asha", **more):
        return c.post("/api/preview", json={"agent": self.agent[who]} | more)


@pytest.fixture
def desk(settings, clock, db):
    made = Desk(settings, clock, db)
    with TestClient(made.app) as running:
        made.portal = running.portal
        yield made


def line(c, path="/api/live", **headers):
    """A browser says which computer it is calling and which website it is on. The test client has to be told."""
    return c.websocket_connect(str(c.base_url).rstrip("/").replace("http", "ws", 1) + path, headers=ORIGIN | headers)


@contextlib.contextmanager
def talking(c, token, **headers):
    with line(c, **headers) as ws:
        ws.send_json({"type": "start", "pass": token})
        yield ws


def until(ws, kind):
    """Reads until this message. Sound is skipped."""
    while True:
        message = ws.receive()
        if message["type"] == "websocket.close":
            raise WebSocketDisconnect(message["code"])
        if message.get("text") and (m := json.loads(message["text"]))["type"] == kind:
            return m


def refused(c, first=None, **headers):
    """True when the connection is closed without a call."""
    try:
        with line(c, **headers) as ws:
            if first is not None:
                (ws.send_bytes if isinstance(first, bytes) else ws.send_text)(first if isinstance(first, (bytes, str)) else json.dumps(first))
            until(ws, "ready")
    except WebSocketDisconnect:
        return True
    return False


def works(c, token):
    """The other half of a refusal: the same pass is fine when it is used properly."""
    with talking(c, token) as ws:
        until(ws, "ready")
        ws.send_json({"type": "end"})
        until(ws, "ended")
    return True


def wait(ready):
    end = time.monotonic() + 3
    while not ready():
        assert time.monotonic() < end, "took too long"
        time.sleep(0.005)


# A call ------------------------------------------------------------------------------------------------


def test_a_signed_in_demo_owner_can_talk_and_the_call_is_kept(desk):
    c = desk.client("asha")
    room = c.get("/api/preview").json()
    assert room == {"open": True, "why": "", "practice": False, "voice": "Temporary voice", "twilio": False, "dictation": True}
    with talking(c, desk.ask(c).json()["pass"]) as ws:
        assert until(ws, "ready")["agent"] == "Maya"
        assert until(ws, "say")["text"].startswith("Hi, this is Maya, the AI assistant at asha Salon")
        ws.send_bytes(SOUND)
        ws.send_json({"type": "end"})
        assert until(ws, "ended")["why"] == "you"
    call = c.get("/api/calls").json()[0]
    assert call["preview"] is True and call["agent"] == "Maya" and call["seconds"] == 0
    assert desk.ears[0].got == SOUND


def test_a_lost_caller_comes_back_to_the_same_call_with_a_new_pass(desk):
    c = desk.client("asha")
    with talking(c, desk.ask(c).json()["pass"]) as ws:
        call = until(ws, "ready")["call"]
        ws.close(1006)
    with talking(c, desk.ask(c, call=call).json()["pass"]) as ws:
        assert until(ws, "ready")["call"] == call
        ws.send_json({"type": "end"})
        until(ws, "ended")
    assert desk.db.execute("SELECT count(*) FROM calls").fetchone()[0] == 1
    assert desk.ask(c, call=call).status_code == 409


def test_a_new_call_replaces_one_that_was_lost_and_two_at_once_are_refused(desk):
    c = desk.client("asha")
    with talking(c, desk.ask(c).json()["pass"]) as ws:
        until(ws, "ready")
        again = desk.ask(c)
        assert again.status_code == 409 and "already" in again.json()["message"]
        ws.close(1006)
        wait(lambda: not any(g.live.line for g in desk.calls.going.values()))
    with talking(c, desk.ask(c).json()["pass"]) as ws:
        until(ws, "ready")
        ws.send_json({"type": "end"})
        until(ws, "ended")
    assert desk.db.execute("SELECT count(*) FROM calls WHERE ended_at IS NULL").fetchone()[0] == 0


def test_only_a_few_calls_at_once(desk, monkeypatch):
    monkeypatch.setattr(live_api, "MOST_AT_ONCE", 1)
    a, b = desk.client("asha"), desk.client("ravi")
    with talking(a, desk.ask(a).json()["pass"]) as ws:
        until(ws, "ready")
        assert desk.ask(b, "ravi").status_code == 429


@pytest.mark.parametrize("missing, says", [("deepgram_api_key", "DEEPGRAM_API_KEY"), ("anthropic_api_key", "AI")])
def test_without_a_key_the_page_says_so_and_no_call_starts(desk, missing, says):
    setattr(desk.settings, missing, SecretStr(""))
    c = desk.client("asha")
    room = c.get("/api/preview").json()
    assert room["open"] is False and room["why"] and desk.ask(c).status_code == 409


def test_a_reached_limit_is_said_politely(desk):
    from app import limits
    limits.add(desk.db, "voice_characters", 30_000, desk.clock())
    c = desk.client("asha")
    answer = desk.ask(c)
    assert answer.status_code == 429 and "start again at midnight" in answer.json()["message"]


def test_the_listener_is_told_the_names_and_services_of_this_business_only(desk):
    works(desk.client("asha"), desk.ask(desk.client("asha")).json()["pass"])
    assert desk.words[0][:3] == ["asha Salon", "Maya", "Haircut"]
    assert set(desk.words[0][3:]) == set(speech.INDIAN_NAMES)  # the same list for everyone, so no business hears about another's callers


def test_common_indian_names_are_only_for_businesses_that_charge_in_rupees(desk):
    with desk.db:
        desk.db.execute("UPDATE businesses SET currency = 'USD'")
    works(desk.client("asha"), desk.ask(desk.client("asha")).json()["pass"])
    assert desk.words == [["asha Salon", "Maya", "Haircut"]]


@pytest.mark.parametrize("place, address", [("india", "wss://api.in.deepgram.com/v2/"), ("us", "wss://api.deepgram.com/v2/")])
def test_sound_goes_to_the_chosen_deepgram_address(settings, clock, place, address):
    calls = live_api.LiveCalls(settings.model_copy(update={"deepgram_place": place}), clock)
    assert (calls.make_ears([])._address, calls.make_voice()._address) == (address + "listen", address + "speak")


def test_the_line_to_the_ai_is_opened_while_the_call_rings_and_a_failure_there_is_harmless(desk):
    class Warm(ScriptedModel):
        async def warm(self):
            warmed.append(1)
            raise RuntimeError("no internet")

    warmed = []
    desk.calls.make_model = lambda *_: Warm([])
    c = desk.client("asha")
    assert works(c, desk.ask(c).json()["pass"]) and warmed == [1]


def test_a_refused_speech_service_ends_the_call_and_rests_it(desk):
    broken = Ears()
    broken.refuse = 402
    desk.calls.make_ears = lambda _: broken
    c = desk.client("asha")
    with talking(c, desk.ask(c).json()["pass"]) as ws:
        ended = until(ws, "ended")
    assert ended["why"] == "speech" and "free speech credit" in ended["text"]
    assert desk.ask(c).status_code == 429


def test_suspending_the_business_ends_the_call_in_progress(desk):
    c = desk.client("asha")
    with talking(c, desk.ask(c).json()["pass"]) as ws:
        until(ws, "say")
        desk.db.execute("UPDATE businesses SET status = 'suspended' WHERE name = 'asha Salon'")
        started = time.monotonic()
        assert until(ws, "ended")["why"] == "stopped" and time.monotonic() - started < 2
    assert desk.ask(c).status_code == 401  # suspended owners are signed out


def test_signing_out_ends_the_call_in_progress(desk):
    c = desk.client("asha")
    with talking(c, desk.ask(c).json()["pass"]) as ws:
        until(ws, "say")
        c.post("/api/sign-out")
        assert until(ws, "ended")["why"] == "stopped"


# Who may call ------------------------------------------------------------------------------------------


def test_only_signed_in_owners_of_demo_businesses_get_a_pass(desk):
    assert desk.ask(desk.client()).status_code == 401
    real = desk.client("omar")
    assert real.get("/api/preview").json()["open"] is False and "demo businesses" in real.get("/api/preview").json()["why"]
    assert desk.ask(real, "omar").status_code == 403


def test_nobody_gets_a_pass_for_someone_elses_agent_or_call(desk):
    asha, ravi = desk.client("asha"), desk.client("ravi")
    assert desk.ask(asha, "ravi").status_code == 404
    with talking(asha, desk.ask(asha).json()["pass"]) as ws:
        call = until(ws, "ready")["call"]
        assert desk.ask(ravi, "ravi", call=call).status_code == 409
    assert desk.ask(ravi, "ravi", call=call).status_code == 409


@pytest.mark.parametrize("change", ["another computer", "through a tunnel", "another name for this computer", "a public server"])
def test_preview_calls_work_only_on_this_computer(desk, change):
    c = desk.client("asha")
    token = desk.ask(c).json()["pass"]
    owner, cookies = c, c.cookies
    headers = {}
    match change:
        case "another computer":
            c = desk.client(address="192.168.1.20")
        case "through a tunnel":
            headers = {"x-forwarded-for": "203.0.113.5"}
            c = desk.client(**headers)
        case "another name for this computer":  # a website can point its own name at 127.0.0.1
            c = desk.client(base="http://evil.example:8000")
        case "a public server":
            desk.settings.public_url = "https://orvia.example"
            c = desk.client(base="https://orvia.example")
    c.cookies = cookies
    for name, value in cookies.items():
        headers["cookie"] = f"{name}={value}"
    assert c.post("/api/preview", json={"agent": desk.agent["asha"]}, headers=headers).status_code in ((404,) if change == "through a tunnel" else (401, 403))
    assert refused(c, {"type": "start", "pass": token}, **headers, origin=str(c.base_url).rstrip("/"))
    assert not desk.db.execute("SELECT 1 FROM calls").fetchone()
    desk.settings.public_url = HOME
    assert works(owner, token)


@pytest.mark.parametrize("origin", ["http://evil.example", "http://localhost:9999", "https://localhost:8000", "null", ""])
def test_another_website_cannot_open_the_connection_with_the_owners_cookie(desk, origin):
    c = desk.client("asha")
    token = desk.ask(c).json()["pass"]
    assert refused(c, {"type": "start", "pass": token}, origin=origin) and works(c, token)


# The pass ----------------------------------------------------------------------------------------------


def test_a_pass_works_once_even_when_two_use_it_together(desk):
    c = desk.client("asha")
    token = desk.ask(c).json()["pass"]
    with talking(c, token) as ws:
        until(ws, "ready")
        assert refused(c, {"type": "start", "pass": token})
    assert refused(c, {"type": "start", "pass": token})


def test_a_pass_runs_out_after_thirty_seconds(desk):
    c = desk.client("asha")
    token = desk.ask(c).json()["pass"]
    desk.clock.forward(seconds=31)
    assert refused(c, {"type": "start", "pass": token})
    token = desk.ask(c).json()["pass"]
    desk.clock.forward(seconds=29)
    assert works(c, token)


def test_a_stolen_pass_is_no_use_to_anyone_else(desk):
    asha, ravi = desk.client("asha"), desk.client("ravi")
    token = desk.ask(asha).json()["pass"]
    assert refused(ravi, {"type": "start", "pass": token}) and refused(desk.client(), {"type": "start", "pass": token})
    assert works(asha, token)


def test_the_pass_is_not_kept_as_it_is_and_never_goes_in_an_address(desk):
    c = desk.client("asha")
    token = desk.ask(c).json()["pass"]
    assert len(token) >= 40 and token not in str([tuple(r) for r in desk.db.execute("SELECT * FROM call_passes")])
    with pytest.raises(WebSocketDisconnect), line(c, f"/api/live?pass={token}") as ws:
        ws.send_json({"type": "start"})
        until(ws, "ready")
    assert works(c, token)


def test_old_passes_do_not_pile_up(desk):
    c = desk.client("asha")
    for _ in range(5):
        desk.ask(c)
        desk.clock.forward(seconds=40)
    assert desk.db.execute("SELECT count(*) FROM call_passes").fetchone()[0] == 1


@pytest.mark.parametrize("first", ["", "not json", "[]", "null", "{}", {"type": "start"}, {"type": "start", "pass": None}, {"type": "start", "pass": ["x"]}, {"type": "start", "pass": "x" * 5000}, {"type": "end"}, SOUND, '{"type":"start","pass":"\\ud800"}'])
def test_nothing_but_a_good_pass_opens_a_call(desk, first):
    c = desk.client("asha")
    assert refused(c, first) and not desk.db.execute("SELECT 1 FROM calls").fetchone()
    assert works(c, desk.ask(c).json()["pass"])


def test_a_connection_that_says_nothing_is_closed(desk, monkeypatch):
    monkeypatch.setattr(live_api, "FIRST_WORD", 0.05)
    assert refused(desk.client("asha"))


# During the call ---------------------------------------------------------------------------------------


BAD = ["not json", "[1]", '{"type":"hack"}', '{"type":"press","digit":"12"}', '{"type":"press","digit":5}', '{"type":"stopped","turn":1}', '{"type":"played","ms":"9"}', '{"type":"played","ms":-1}', '{"type":"played","ms":true}',
       '{"type":"played","ms":1e400}', '{"type":"say","text":"yes"}', '{"type":"heard","text":"yes","done":true}', '{"type":"mute","on":"yes"}', '{"type":"start","pass":"x"}', '{"type":"end","x":"' + "y" * 9000 + '"}', b"\1", b"\0" * 9000]


@pytest.mark.parametrize("bad", BAD, ids=lambda b: str(b)[:40])
def test_a_message_we_do_not_know_closes_the_connection(desk, bad):
    c = desk.client("asha")
    with pytest.raises(WebSocketDisconnect), talking(c, desk.ask(c).json()["pass"]) as ws:
        until(ws, "ready")
        ws.send_bytes(bad) if isinstance(bad, bytes) else ws.send_text(bad)
        until(ws, "never")


def test_words_can_only_be_spoken_never_typed(desk):
    """There is no message that carries text to the agent."""
    assert set(live_api.MESSAGES) == {"stopped", "played", "finished", "press", "mute", "end"}
    assert not any(str in kinds.values() for name, kinds in live_api.MESSAGES.items() if name != "press")


def test_more_sound_than_a_person_can_make_is_dropped_and_then_closed(desk):
    c = desk.client("asha")
    with pytest.raises(WebSocketDisconnect), talking(c, desk.ask(c).json()["pass"]) as ws:
        until(ws, "ready")
        wait(lambda: desk.ears)
        started = time.monotonic()
        for _ in range(600):  # 48 seconds of sound at once
            ws.send_bytes(SOUND)
        until(ws, "never")
    assert len(desk.ears[0].got) <= 32_000 * (3.2 + 1.25 * (time.monotonic() - started))  # three seconds to begin with, then a little faster than anyone can talk


def test_a_flood_of_small_messages_is_closed(desk):
    c = desk.client("asha")
    with pytest.raises(WebSocketDisconnect), talking(c, desk.ask(c).json()["pass"]) as ws:
        until(ws, "ready")
        for _ in range(500):
            ws.send_json({"type": "press", "digit": "5"})
        until(ws, "never")


def test_no_key_and_no_inner_detail_reaches_the_browser(desk):
    c = desk.client("asha")
    seen = [c.get("/api/preview").text, desk.ask(c).text]
    with talking(c, json.loads(seen[-1])["pass"]) as ws:
        for _ in range(4):
            seen.append(str(ws.receive()))
        ws.send_json({"type": "end"})
        seen.append(str(until(ws, "ended")))
    assert not any(word in "".join(seen) for word in ("secret-key", "deepgram", "Deepgram", "claude", "gemini", "flux"))


def test_a_fault_inside_the_call_is_not_described_to_the_browser(desk):
    class Broken(Voice):
        async def say(self, text):
            raise RuntimeError("dg-secret-key at /Users/someone")

    desk.calls.make_voice = Broken
    c = desk.client("asha")
    with talking(c, desk.ask(c).json()["pass"]) as ws:
        ended = until(ws, "ended")
    assert ended["why"] == "fault" and "secret" not in str(ended) and "RuntimeError" not in str(ended)
    assert desk.db.execute("SELECT outcome FROM calls").fetchone()[0] == "error"


def test_no_sound_is_written_anywhere(desk, tmp_path):
    marker = b"\x5a\x3c" * 1280
    c = desk.client("asha")
    with talking(c, desk.ask(c).json()["pass"]) as ws:
        until(ws, "ready")
        for _ in range(10):
            ws.send_bytes(marker)
        ws.send_json({"type": "end"})
        until(ws, "ended")
    assert marker in desk.ears[0].got
    for file in tmp_path.rglob("*"):
        assert not file.is_file() or b"\x5a\x3c" * 8 not in file.read_bytes(), file


