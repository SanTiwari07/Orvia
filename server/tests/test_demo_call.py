""" "Talk to it yourself": a call for anyone who opens the website. Switched off until the team says so."""
import json

import pytest
from pydantic import SecretStr
from starlette.websockets import WebSocketDisconnect

from app import accounts, forget, hosting, samples
from app.practice import settings as practice_settings
from app.settings import Settings

from .test_live_api import Desk, HOME, SOUND, TestClient, talking, until, wait, works


@pytest.fixture
def open_desk(settings, clock, db):
    settings.public_demo = True
    made = Desk(settings, clock, db)
    with TestClient(made.app) as running:
        made.portal = running.portal
        yield made


@pytest.fixture
def desk(settings, clock, db):
    made = Desk(settings, clock, db)
    with TestClient(made.app) as running:
        made.portal = running.portal
        yield made


def salon_of(db):
    return db.execute("SELECT id, name FROM businesses b WHERE is_demo = 1 AND NOT EXISTS (SELECT 1 FROM users WHERE business_id = b.id)").fetchall()


def test_it_is_off_until_someone_switches_it_on(monkeypatch):
    monkeypatch.delenv("PUBLIC_DEMO", raising=False)
    assert Settings(_env_file=None).public_demo is False


def test_while_it_is_off_nobody_can_see_or_use_it(desk):
    c = desk.client()
    assert c.get("/api/demo").json() == {"open": False}
    assert c.post("/api/demo", json={}).status_code == 404
    assert salon_of(desk.db) == [] and desk.calls.going == {}
    with pytest.raises(WebSocketDisconnect), talking(c, "a" * 43) as ws:
        until(ws, "ready")


def test_when_it_is_on_a_visitor_talks_to_maya_without_signing_in(open_desk, db):
    c = open_desk.client()
    room = c.get("/api/demo").json()
    assert room == {"open": True, "agent": "Maya", "role": "receptionist", "business": "Glow Hair Salon", "practice": False, "voice": "Temporary voice"}
    with talking(c, c.post("/api/demo", json={}).json()["pass"]) as ws:
        assert until(ws, "ready")["longest"] == 180
        assert "Glow Hair Salon" in until(ws, "say")["text"]
        ws.send_bytes(SOUND)
        ws.send_json({"type": "end"})
        assert until(ws, "ended")["why"] == "you"
    call = db.execute("SELECT * FROM calls").fetchone()
    assert call["audience"] == "demo" and call["business_id"] == salon_of(db)[0]["id"]


def test_the_salon_is_made_once_and_nobody_can_sign_in_to_it(open_desk, db, clock):
    c = open_desk.client()
    for _ in range(2):
        assert works(c, c.post("/api/demo", json={}).json()["pass"])
    assert samples.public_salon(db, clock()) == samples.public_salon(db, clock())
    assert len(salon_of(db)) == 1


def test_a_visitor_gets_five_calls_a_day(open_desk, clock):
    c = open_desk.client()
    for _ in range(5):
        assert works(c, c.post("/api/demo", json={}).json()["pass"])
    answer = c.post("/api/demo", json={})
    assert answer.status_code == 429 and "come back tomorrow" in answer.json()["message"]
    clock.forward(days=1)
    assert works(c, c.post("/api/demo", json={}).json()["pass"])


def test_nothing_a_visitor_said_is_kept_and_their_time_is_free_again(open_desk, db, clock):
    c = open_desk.client()
    with talking(c, c.post("/api/demo", json={}).json()["pass"]) as ws:
        call = until(ws, "ready")["call"]
        business = db.execute("SELECT business_id FROM calls WHERE id = ?", (call,)).fetchone()[0]
        with db:
            made = db.execute("INSERT INTO appointments (business_id, call_id, service, starts_at, minutes, name, phone) VALUES (?, ?, 'Haircut', '2027-01-01T05:30:00+00:00', 30, 'Zubaida', '+919812345678')", (business, call)).lastrowid
            db.execute("INSERT INTO appointment_slots (business_id, starts_at, appointment_id) VALUES (?, '2027-01-01T05:30:00+00:00', ?)", (business, made))
            db.execute("INSERT INTO actions (business_id, call_id, action, details, decision, unique_key, result, at) VALUES (?, ?, 'book_appointment', ?, 'saved', 'one', 'Booked: haircut, for Zubaida', ?)", (business, call, json.dumps({"service": "Haircut", "name": "Zubaida"}), "2027-01-01"))
        ws.send_json({"type": "end"})
        until(ws, "ended")
    wait(lambda: db.execute("SELECT forgotten_at FROM calls").fetchone()[0])
    assert db.execute("SELECT (SELECT count(*) FROM appointments) + (SELECT count(*) FROM appointment_slots) + (SELECT count(*) FROM transcripts)").fetchone()[0] == 0
    assert "Zubaida" not in "".join(str(tuple(r)) for t in ("actions", "calls", "follow_ups") for r in db.execute(f"SELECT * FROM {t}"))
    assert db.execute("SELECT seconds FROM usage").fetchone() is not None  # its length still counts


def test_a_demo_call_cut_off_by_a_crash_is_cleaned_within_the_hour(open_desk, db, clock):
    from app.calls import open_call
    business, version = samples.public_salon(db, clock())
    call = open_call(db, open_desk.settings, business_id=business, version_id=version, channel="preview", audience="demo", visitor="v", now=clock())["id"]
    db.execute("INSERT INTO appointments (business_id, call_id, service, starts_at, minutes, name) VALUES (?, ?, 'Haircut', '2027-01-01T05:30:00+00:00', 30, 'Zubaida')", (business, call))
    forget.old(db, clock(), 30)
    assert db.execute("SELECT count(*) FROM appointments").fetchone()[0] == 1  # still going on, perhaps
    clock.forward(hours=2)
    forget.old(db, clock(), 30)
    assert db.execute("SELECT count(*) FROM appointments").fetchone()[0] == 0


def test_a_visitors_address_is_never_kept(open_desk, db):
    c = open_desk.client()
    works(c, c.post("/api/demo", json={}).json()["pass"])
    kept = db.execute("SELECT visitor FROM calls").fetchone()[0]
    assert kept and "127.0.0.1" not in "".join(db.iterdump()) and accounts.fingerprint("127.0.0.1") != kept


# Attacks ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("client", [{"base": "http://evil.example"}, {"address": "192.168.1.20"}, {"x-forwarded-for": "127.0.0.1"}])
def test_even_when_on_it_answers_only_on_this_computer(open_desk, client):
    c = open_desk.client(**client)
    room = c.get("/api/demo")
    assert room.status_code >= 400 or room.json() == {"open": False}
    assert c.post("/api/demo", json={}).status_code >= 400


def test_the_server_will_not_open_to_the_internet_with_it_on(settings):
    ready = settings.model_copy(update={"public_url": "https://orvia.example", "public_demo": True})
    assert any("PUBLIC_DEMO" in p for p in hosting.problems(ready))
    assert not any("PUBLIC_DEMO" in p for p in hosting.problems(ready.model_copy(update={"public_demo": False})))


def test_a_visitors_pass_and_an_owners_pass_cannot_be_swapped(open_desk):
    visitor, owner = open_desk.client(), open_desk.client("asha")
    theirs, mine = visitor.post("/api/demo", json={}).json()["pass"], open_desk.ask(owner).json()["pass"]
    with talking(owner, mine) as ws:
        assert until(ws, "ready")["agent"] == "Maya"
        ws.send_json({"type": "end"})
        until(ws, "ended")
    assert open_desk.db.execute("SELECT audience FROM calls").fetchone()[0] == "business"
    with pytest.raises(WebSocketDisconnect), talking(visitor, open_desk.ask(owner).json()["pass"]) as ws:
        until(ws, "ready")
    assert works(visitor, theirs)
    with pytest.raises(WebSocketDisconnect), talking(visitor, theirs) as ws:  # once only
        until(ws, "ready")


def test_a_visitor_cannot_choose_another_agent_or_read_anything(open_desk):
    c = open_desk.client()
    assert c.post("/api/demo", json={"agent": open_desk.agent["asha"]}).status_code == 422
    assert c.post("/api/demo", json={"call": "someone-elses"}).status_code == 409
    for path in ("/api/agents", "/api/calls", "/api/preview"):
        assert c.get(path).status_code == 401


def test_another_website_cannot_start_one(open_desk):
    c = open_desk.client(origin="http://evil.example", **{"sec-fetch-site": "cross-site"})
    assert c.post("/api/demo", json={}).status_code == 403
    good = open_desk.client()
    with pytest.raises(WebSocketDisconnect), talking(good, good.post("/api/demo", json={}).json()["pass"], origin="http://evil.example") as ws:
        until(ws, "ready")


def test_without_keys_or_with_the_salon_suspended_it_is_closed(open_desk, db, clock):
    c = open_desk.client()
    business, _ = samples.public_salon(db, clock())
    db.execute("UPDATE businesses SET status = 'suspended' WHERE id = ?", (business,))
    assert c.get("/api/demo").json() == {"open": False} and c.post("/api/demo", json={}).status_code == 404
    db.execute("UPDATE businesses SET status = 'approved' WHERE id = ?", (business,))
    assert c.get("/api/demo").json()["open"]
    open_desk.settings.deepgram_api_key = SecretStr("")
    assert c.get("/api/demo").json() == {"open": False}


def test_practice_mode_keeps_the_switch(settings):
    assert practice_settings(settings).public_demo is False
    assert practice_settings(settings.model_copy(update={"public_demo": True})).public_demo is True and HOME
