"""The web side: who can see what (section 7 of the master plan), enforced by the server on every request."""
import json
import re

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr

from app import accounts, agents, calls, db as database, limits
from app.api import create_app
from app.model import ScriptedModel, Tool

from .conftest import Caller, add_admin, next_code, salon_content

PASSWORD = "a long test password"
SAME_SITE = {"sec-fetch-site": "same-origin"}


@pytest.fixture
def app(settings, clock, tmp_path):
    web = tmp_path / "web"
    (web / "assets").mkdir(parents=True)
    (web / "index.html").write_text("<!doctype html><title>Orvia</title>")
    (web / "assets" / "a.js").write_text("1")
    (tmp_path / "secret.txt").write_text("private")
    settings.web_path = web
    return create_app(settings, clock)


@pytest.fixture
def world(db, clock, salon, settings):
    """Two businesses with an owner each, one admin, and a finished call at the salon."""
    import asyncio
    other = accounts.add_business(db, "Other Shop", clock())
    agents.create(db, other, salon_content(name="Leo", greeting="Hi, this is Leo, the AI assistant at Other Shop. How can I help?"), clock())
    accounts.add_user(db, "asha@example.com", PASSWORD, "owner", salon[0], clock())
    accounts.add_user(db, "omar@example.com", PASSWORD, "owner", other, clock())
    add_admin(db, "team@example.com", PASSWORD, clock())

    async def play():
        call = calls.open_call(db, settings, business_id=salon[0], version_id=salon[1], channel="phone", caller="+919812345678", now=clock())
        c = Caller(calls.CallSession(db, settings, call, ScriptedModel([[Tool("book_appointment", {"service": "haircut", "day": "friday", "time": "11:00", "name": "Riya"})]]), clock, can_transfer=False))
        await c.say("Haircut on Friday at eleven, it's Riya")
        await c.say("yes")
        clock.forward(seconds=90)
        c.session.finish()
        return call["id"]

    return asyncio.run(play())


def client(app, email=None, door="", password=PASSWORD):
    c = TestClient(app, headers=SAME_SITE)
    if email:
        assert c.post(f"{door}/api/sign-in", json={"email": email, "password": password, "code": next_code(app.state.clock) if door else ""}).status_code == 200
    return c


def test_nothing_is_open_without_signing_in(app, world):
    for path in ("/api/me", "/api/business", "/api/agents", "/api/calls", f"/api/calls/{world}", f"/api/calls/{world}/conversation", "/api/follow-ups", "/api/usage", "/api/home", "/api/hiring", "/api/numbers", "/api/agents/1", "/api/agents/1/checks"):
        assert client(app).get(path).status_code == 401, path
        assert client(app, "team@example.com", "/admin").get(path).status_code == 401, path
    for path in ("/admin/api/me", "/admin/api/health", "/admin/api/calls", "/admin/api/usage"):
        assert client(app).get(path).status_code == 401, path
        assert client(app, "asha@example.com").get(path).status_code == 401, path


def test_every_api_address_needs_a_sign_in_unless_it_is_listed_here(app):
    open_to_all = {"/api/sign-in", "/admin/api/sign-in", "/api/sign-out", "/admin/api/sign-out", "/api/reports"}
    checked = 0
    # A call for visitors. While it is switched off, as here, it says only that, and gives nobody a pass.
    assert client(app).get("/api/demo").json() == {"open": False} and client(app).post("/api/demo", json={}).status_code == 404
    open_to_all.add("/api/demo")
    for route in app.openapi()["paths"].items():
        path, methods = route
        if "/api/" not in path or path in open_to_all:
            continue
        for method in methods:
            answer = client(app).request(method.upper(), re.sub(r"\{\w*id\}", "1", path.replace("{call_id}", "x")).replace("{agent_id}", "1"), json={})
            assert answer.status_code == 401, (method, path)
            checked += 1
    assert checked >= 14


def test_a_wrong_password_and_an_unknown_email_look_the_same(app, world):
    a = client(app).post("/api/sign-in", json={"email": "asha@example.com", "password": "wrong"})
    b = client(app).post("/api/sign-in", json={"email": "nobody@example.com", "password": "wrong"})
    c = client(app).post("/api/sign-in", json={"email": "team@example.com", "password": PASSWORD})
    assert (a.status_code, a.json()) == (b.status_code, b.json()) == (c.status_code, c.json()) == (401, {"message": "That email and password don't match. Check both and try again."})


def test_session_cookies_are_locked_down(app, world, settings, clock):
    c = client(app)
    owner = c.post("/api/sign-in", json={"email": "asha@example.com", "password": PASSWORD}).headers["set-cookie"]
    admin = c.post("/admin/api/sign-in", json={"email": "team@example.com", "password": PASSWORD, "code": next_code(clock)}).headers["set-cookie"]
    assert "HttpOnly" in owner and "SameSite=lax" in owner and "Secure" not in owner  # plain http on this computer
    assert "HttpOnly" in admin and "SameSite=strict" in admin and "Path=/admin" in admin
    settings.public_url, c.base_url = "https://example.com", "https://example.com"
    assert "Secure" in c.post("/api/sign-in", json={"email": "asha@example.com", "password": PASSWORD}).headers["set-cookie"]


@pytest.mark.parametrize("headers, allowed", [({"sec-fetch-site": "cross-site"}, False), ({"sec-fetch-site": "same-site"}, False), ({"origin": "https://evil.example"}, False),
                                              ({"origin": "http://testserver"}, True), ({}, True)])
def test_other_websites_cannot_act_for_a_signed_in_owner(app, world, headers, allowed):
    c = client(app, "asha@example.com")
    c.headers.pop("sec-fetch-site")
    answer = c.put("/api/business", json={"name": "Changed", "timezone": "Asia/Kolkata", "contact_name": "", "contact_phone": ""}, headers=headers)
    assert (answer.status_code == 200) is allowed


def test_owners_only_see_their_own_business(app, world):
    asha, omar = client(app, "asha@example.com"), client(app, "omar@example.com")
    assert [a["name"] for a in asha.get("/api/agents").json()] == ["Maya"]
    assert [a["name"] for a in omar.get("/api/agents").json()] == ["Leo"]
    assert asha.get("/api/agents").json()[0]["number"] is None  # shown only when a number is live
    assert len(asha.get("/api/calls").json()) == 1 and omar.get("/api/calls").json() == []
    for path in (f"/api/calls/{world}", f"/api/calls/{world}/conversation"):
        assert asha.get(path).status_code == 200 and omar.get(path).status_code == 404


def test_owners_see_results_and_minutes_but_never_cost_or_timings(app, world, db):
    asha = client(app, "asha@example.com")
    call = asha.get(f"/api/calls/{world}").json()
    assert call["result"] == "Booked: haircut, Friday 1 January, 11 am, for Riya" and call["caller"] == "+91 98123 45678"
    assert "conversation" not in call  # one click away, not shown by default
    assert asha.get(f"/api/calls/{world}/conversation").json()[0] == {"who": "caller", "text": "Haircut on Friday at eleven, it's Riya"}
    usage = asha.get("/api/usage").json()
    assert {k: v for k, v in usage.items() if k != "weeks"} == {"calls": 1, "minutes": 2, "agents": [{"name": "Maya", "calls": 1, "minutes": 2}]}
    assert all(set(w) == {"starts", "calls", "minutes"} for w in usage["weeks"])
    everything = json.dumps([asha.get(p).json() for p in ("/api/me", "/api/business", "/api/agents", "/api/calls", f"/api/calls/{world}", "/api/usage", "/api/follow-ups", "/api/home", "/api/numbers")]).lower()
    for word in ("cost", "micros", "dollar", "ai_", "model", "first_word", "price_"):
        assert word not in everything, word


def test_admins_see_cost_but_only_the_end_of_a_number(app, world):
    team = client(app, "team@example.com", "/admin")
    call = team.get("/admin/api/calls").json()[0]
    assert call["caller"] == "ends in 5678" and call["business"] == "Glow Hair Salon" and "cost" in call
    assert "98123" not in json.dumps(team.get("/admin/api/calls").json())
    assert team.get("/admin/api/usage").json()["today"]["ai_limit"] == 0.5


def test_an_admin_needs_a_reason_to_read_a_conversation_and_it_is_logged(app, world, db):
    team = client(app, "team@example.com", "/admin")
    assert team.post("/admin/api/transcript-access", json={"call_id": world, "reason": " "}).status_code == 422
    assert db.execute("SELECT count(*) FROM access_log").fetchone()[0] == 0
    answer = team.post("/admin/api/transcript-access", json={"call_id": world, "reason": "Owner reported a wrong booking"})
    assert answer.json()[0]["who"] == "caller"
    assert db.execute("SELECT reason FROM access_log").fetchone()[0] == "Owner reported a wrong booking"
    assert team.post("/admin/api/transcript-access", json={"call_id": "nope", "reason": "Owner reported a wrong booking"}).status_code == 404


def test_the_owner_sets_who_takes_over(app, world):
    asha = client(app, "asha@example.com")
    form = {"name": "Glow Hair Salon", "timezone": "Asia/Kolkata", "contact_name": "Asha", "contact_phone": "98765 43210"}
    assert asha.put("/api/business", json=form).json()["contact_phone"] == "+91 98765 43210"
    assert "Handover contact" not in [m["topic"] for m in asha.get("/api/agents").json()[0]["missing"]]
    for change, field in (({"contact_phone": "123"}, "contact_phone"), ({"timezone": "Mars/Base"}, "timezone"), ({"name": "  "}, "name"), ({"contact_name": "", "contact_phone": "98765 43210"}, "contact_name")):
        answer = asha.put("/api/business", json=form | change)
        assert answer.status_code == 422 and list(answer.json()["fields"]) == [field], change
    assert asha.get("/api/business").json()["contact_name"] == "Asha"  # nothing half saved


def test_the_job_text_is_read_by_the_server(app, world):
    from .test_jobs import SALON
    job = client(app, "asha@example.com").post("/api/job/read", json={"text": SALON}).json()
    assert job["limits"] == ["Never offer discounts"] and [m["topic"] for m in job["missing"]] == ["Prices", "Handover contact", "Cancellation policy"]


def test_too_many_wrong_passwords(app, world):
    c = client(app)
    for _ in range(5):
        c.post("/api/sign-in", json={"email": "asha@example.com", "password": "wrong"})
    answer = c.post("/api/sign-in", json={"email": "asha@example.com", "password": PASSWORD})
    assert answer.status_code == 429 and "15 minutes" in answer.json()["message"]


def test_signing_out_ends_the_session(app, world):
    c = client(app, "asha@example.com")
    cookie = dict(c.cookies)
    assert c.post("/api/sign-out").status_code == 204
    assert client(app).get("/api/me", cookies=None, headers={"cookie": "; ".join(f"{k}={v}" for k, v in cookie.items())}).status_code == 401


def test_health_reports_each_part_and_gives_nothing_away(app, world, settings):
    answer = client(app).get("/health")
    assert answer.status_code == 200
    assert answer.json() == {"status": "ok", "parts": {"database": "connected", "ai": "not connected", "speech": "not connected", "phone": "not connected"}}
    parts = client(app, "team@example.com", "/admin").get("/admin/api/health").json()
    assert {p["id"]: p["fix"].split(" to ")[0] for p in parts if p["id"] in ("ai", "speech")} == {"ai": "Add ANTHROPIC_API_KEY", "speech": "Add DEEPGRAM_API_KEY"}


KEYS = [("gemini-3.5-flash-lite", "gemini_api_key", "ai", "https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite", "x-goog-api-key", "not-a-real-key"),
        ("claude-haiku-5-5", "anthropic_api_key", "ai", "https://api.anthropic.com/v1/models/claude-haiku-5-5", "x-api-key", "not-a-real-key"),
        ("gemini-3.5-flash-lite", "deepgram_api_key", "speech", "https://api.deepgram.com/v1/projects", "authorization", "Token not-a-real-key")]


@pytest.mark.parametrize("status, state, fix", [(200, "connected", ""), (400, "error", "Create a new key"), (401, "error", "Create a new key"), (403, "error", "Create a new key"), (404, "error", "Correct AI_CALL_MODEL"), (500, "error", "internet connection"), (None, "error", "internet connection")])
@pytest.mark.parametrize("model, key, part, address, header, value", KEYS)
def test_a_key_is_really_checked_and_not_on_every_visit(settings, clock, db, status, state, fix, model, key, part, address, header, value):
    import asyncio

    import httpx2

    from app.health import Health
    settings.ai_call_model = model
    setattr(settings, key, SecretStr("not-a-real-key"))
    asked = []

    def answer(request):
        asked.append(request)
        if status is None:
            raise httpx2.ConnectError("no internet")
        return httpx2.Response(status, json={})

    async def visit():
        health = Health(settings, clock, httpx2.MockTransport(answer))
        first, second = await asyncio.gather(getattr(health, part)(), getattr(health, part)())
        assert first == second and first.state == state and len(asked) == 1
        assert fix in first.fix or part == "speech" and status == 404
        assert str(asked[0].url) == address and asked[0].headers[header] == value and asked[0].method == "GET"
        clock.forward(minutes=6)
        await getattr(health, part)()
        assert len(asked) == 2

    asyncio.run(visit())


def test_the_system_page_shows_what_is_left_of_each_free_limit(app, world, db, settings, clock):
    settings.ai_call_model = "gemini-3.5-flash-lite"
    limits.add(db, "listen_seconds", 90, clock())
    limits.add(db, "voice_characters", 1200, clock())
    limits.add(db, "speech_micros", 1_500_000, clock())
    db.execute("INSERT INTO ai_requests (at) VALUES (?)", (database.stamp(clock()),))
    free = client(app, "team@example.com", "/admin").get("/admin/api/usage").json()["free"]
    assert free == {"ai_requests": 1, "ai_requests_limit": 200, "listening_minutes": 1.5, "listening_limit": 60, "voice_characters": 1200, "voice_limit": 30_000, "credit": 1.5, "credit_limit": 200}


def test_a_reached_limit_shows_on_the_system_page(settings, clock, db):
    import asyncio

    import httpx2

    from app import free
    from app.health import Health
    settings.ai_call_model = "gemini-3.5-flash-lite"
    settings.gemini_api_key = settings.deepgram_api_key = SecretStr("not-a-real-key")
    free.speech_refused(db, 402, clock())
    db.executemany("INSERT INTO ai_requests (at) VALUES (?)", [(database.stamp(clock()),)] * 160)
    health = Health(settings, clock, httpx2.MockTransport(lambda _: httpx2.Response(200, json={})))
    ai, speech = asyncio.run(health.ai()), asyncio.run(health.speech())
    assert ai.state == "error" and "free AI limit is used up" in ai.detail and speech.state == "error" and "credit is used up" in speech.detail


def test_a_check_call_is_not_shown_to_the_owner_but_its_cost_is_counted(app, world, db):
    db.execute("UPDATE calls SET channel = 'test'")
    db.execute("UPDATE usage SET ai_micros = 1500")
    assert client(app, "asha@example.com").get("/api/calls").json() == []
    assert client(app, "team@example.com", "/admin").get("/admin/api/usage").json()["month"]["cost"] == 0.0015


def test_a_huge_request_is_refused(app, world):
    assert client(app, "asha@example.com").post("/api/job/read", content=b"x" * 200_000).status_code == 413


def test_old_conversations_are_deleted_while_the_server_runs(app, world, db, clock):
    import time
    clock.forward(days=31)
    with client(app):
        for _ in range(50):
            if not db.execute("SELECT count(*) FROM transcripts").fetchone()[0]:
                break
            time.sleep(0.02)
    assert db.execute("SELECT count(*) FROM transcripts").fetchone()[0] == 0


def test_health_fails_when_the_database_does(app, settings, monkeypatch):
    def broken(*_):
        raise database.sqlite3.OperationalError("no disk")
    monkeypatch.setattr(database, "connect", broken)
    answer = client(app).get("/health")
    assert answer.status_code == 503 and answer.json()["parts"]["database"] == "error"


def test_the_website_is_served_with_safe_headers(app):
    c = client(app)
    for path in ("/", "/sign-in", "/admin/sign-in", "/anything/else"):
        page = c.get(path)
        assert page.status_code == 200 and "<title>Orvia" in page.text, path
        assert "frame-ancestors 'none'" in page.headers["content-security-policy"] and page.headers["x-content-type-options"] == "nosniff"
        assert page.headers["cache-control"] == "no-cache"
    assert "immutable" in c.get("/assets/a.js").headers["cache-control"]
    assert c.get("/assets/missing.js").status_code == 404
    for missing in ("/favicon.ico", "/robots.txt", "/old/picture.png"):  # a file that is not there is never answered with a page
        assert c.get(missing).status_code == 404
    for path in ("/api/nope", "/admin/api/nope"):
        assert c.get(path).status_code == 404 and "message" in c.get(path).json()
    for path in ("/../secret.txt", "/%2e%2e/secret.txt", "/assets/..%2f..%2f..%2fsecret.txt"):
        assert "private" not in c.get(path).text


def test_private_answers_are_never_stored_by_the_browser(app, world):
    assert client(app, "asha@example.com").get("/api/calls").headers["cache-control"] == "no-store"


@pytest.mark.parametrize("path", ["/assets/%00", "/%00", "/a%00b/../x", "/" + "a" * 5000, "/%ff%fe", "/assets/..%2f..%2f..%2f.env.example", "/..%2f..%2frun.py"])
def test_a_strange_address_is_never_a_server_error_or_a_leak(app, path):
    with TestClient(app, raise_server_exceptions=False) as visitor:
        answer = visitor.get(path)
    assert answer.status_code in (200, 404, 503)
    assert "ANTHROPIC" not in answer.text and "import " not in answer.text
