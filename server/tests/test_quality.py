"""What the platform team sees: how fast calls answer, what failed, who has which number, and what it cost."""
import json

import pytest

from app import accounts, calls, numbers

from .test_api import app, client, world  # noqa: F401
from .test_home import play


def test_a_call_keeps_how_fast_it_answered_and_what_went_wrong(db, settings, clock, salon):
    from app.model import ScriptedModel
    row = calls.open_call(db, settings, business_id=salon[0], version_id=salon[1], channel="preview", now=clock())
    session = calls.CallSession(db, settings, row, ScriptedModel([]), clock, can_transfer=False)
    for words, sound in ((0.4, 0.9), (0.5, 1.0), (2.5, 3.0)):
        session.answered(words, sound)
    session.interruptions, session.trouble = 2, "The voice service did not answer."
    session.finish(error=True)
    kept = db.execute("SELECT replies, words_typical_ms, words_slowest_ms, typical_ms, slowest_ms, interruptions, trouble FROM calls").fetchone()
    assert tuple(kept) == (3, 500, 2500, 1000, 3000, 2, "The voice service did not answer.")


def test_a_call_without_a_reply_has_no_times(db, settings, clock, salon):
    play(db, settings, clock, *salon, [], [])
    assert tuple(db.execute("SELECT replies, typical_ms, slowest_ms FROM calls").fetchone()) == (0, None, None)


@pytest.fixture
def admin(app, world):  # noqa: F811
    return client(app, "team@example.com", "/admin")


def test_one_call_shows_its_events_and_cost_and_no_personal_detail(admin, world, db):  # noqa: F811
    db.execute("UPDATE calls SET replies = 2, typical_ms = 1200, slowest_ms = 1800, words_typical_ms = 700, words_slowest_ms = 900, interruptions = 1")
    call = admin.get(f"/admin/api/calls/{world}").json()
    assert (call["typical_ms"], call["words_slowest_ms"], call["interruptions"]) == (1200, 900, 1)
    assert [(e["what"], e["decision"]) for e in call["events"]] == [("Book appointments", "saved")]
    assert set(call["cost"]) == {"phone", "speech", "ai", "total"}
    everything = json.dumps(call)
    for private in ("Riya", "98123", "Haircut on Friday", "haircut, Friday"):
        assert private not in everything, private
    assert admin.get("/admin/api/calls/nothing").status_code == 404


def test_the_system_page_shows_calls_going_on_and_calls_that_failed(admin, db, settings, clock, salon):
    going = calls.open_call(db, settings, business_id=salon[0], version_id=salon[1], channel="phone", caller="+919812345678", now=clock())
    failed = play(db, settings, clock, *salon, ["Hello"], [["Hi."]])
    db.execute("UPDATE calls SET outcome = 'error', trouble = 'Twilio said 64101' WHERE id = ?", (failed,))
    now = admin.get("/admin/api/now").json()
    assert [c["id"] for c in now["live"]] == [going["id"]] and [(c["id"], c["trouble"]) for c in now["failed"]] == [(failed, "Twilio said 64101")]
    assert "98123" not in json.dumps(now)


def test_every_number_says_who_has_it_and_when_it_can_be_used_again(admin, db, clock, salon):
    db.execute("INSERT INTO phone_numbers (number, provider, provider_id) VALUES ('+14155550123', 'twilio', 'PN0'), ('+14155550124', 'twilio', 'PN1')")
    held = numbers.reserve(db, salon[0], clock(), None)
    page = admin.get("/admin/api/numbers").json()
    assert page["free"] == 1
    mine = next(n for n in page["numbers"] if n["id"] == held["id"])
    assert (mine["status"], mine["business"], mine["agent"]) == ("reserved", "Glow Hair Salon", "")
    numbers.release(db, salon[0], held["id"], clock(), None)
    resting = next(n for n in admin.get("/admin/api/numbers").json()["numbers"] if n["id"] == held["id"])
    assert resting["status"] == "resting" and resting["rests_until"]


def test_cost_is_split_by_business_and_by_agent(admin, db, salon):
    db.execute("UPDATE usage SET phone_micros = 130000, speech_micros = 20000, ai_micros = 5000")
    usage = admin.get("/admin/api/usage").json()
    [shop] = usage["businesses"]
    assert (shop["name"], shop["calls"], shop["phone"], shop["speech"], shop["ai"], shop["cost"]) == ("Glow Hair Salon", 1, 0.13, 0.02, 0.005, 0.155)
    assert [(a["name"], a["cost"]) for a in shop["agents"]] == [("Maya", 0.155)]


def test_only_admins_see_any_of_it(app, world, db, salon):  # noqa: F811
    for path in (f"/admin/api/calls/{world}", "/admin/api/now", "/admin/api/numbers", "/admin/api/usage"):
        assert client(app).get(path).status_code == 401 and client(app, "asha@example.com").get(path).status_code == 401, path
