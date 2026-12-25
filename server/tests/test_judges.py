"""Invite only. Judges get a demo salon of their own that cannot be renamed, reach real numbers or show real callers."""
import os
import sqlite3

import pytest

from app import accounts, agents, calls, numbers, samples
from app.model import ScriptedModel

from .conftest import Caller, salon_content
from .test_api import PASSWORD, app, client, world  # noqa: F401

FORM = {"name": "Glow Hair Salon", "timezone": "Asia/Kolkata", "contact_name": "", "contact_phone": ""}


@pytest.fixture
def judge(app, world, db, clock):  # noqa: F811
    business, version = samples.add_salon(db, clock())
    accounts.add_user(db, "judge@example.com", PASSWORD, "owner", business, clock())
    return client(app, "judge@example.com"), business, version


@pytest.mark.parametrize("path", ["/api/sign-up", "/api/signup", "/api/register", "/api/users", "/api/accounts", "/api/businesses", "/admin/api/users", "/admin/api/businesses", "/admin/api/two-step"])
def test_there_is_no_way_to_sign_up(app, world, db, path):  # noqa: F811
    for c in (client(app), client(app, "asha@example.com")):
        assert c.post(path, json={"email": "new@example.com", "password": PASSWORD, "name": "New"}).status_code in (401, 404, 405)
    assert db.execute("SELECT count(*) FROM users").fetchone()[0] == 3


def test_a_demo_business_cannot_be_renamed(judge, db):
    c, business, _ = judge
    answer = c.put("/api/business", json=FORM | {"name": "State Bank Helpline"})
    assert answer.status_code == 403 and "demo account" in answer.json()["message"]
    with pytest.raises(sqlite3.IntegrityError, match="demo"):  # nor by a mistake in our own code
        db.execute("UPDATE businesses SET name = 'State Bank Helpline' WHERE id = ?", (business,))
    assert c.get("/api/business").json()["name"] == "Glow Hair Salon"
    assert c.put("/api/business", json=FORM | {"timezone": "Asia/Dubai"}).json()["timezone"] == "Asia/Dubai"


def test_a_demo_account_cannot_enter_a_phone_number_anywhere(judge, db):
    c, business, _ = judge
    assert c.put("/api/business", json=FORM | {"contact_name": "Me", "contact_phone": "98765 43210"}).status_code == 403
    agent = c.get("/api/agents").json()[0]["id"]
    with_number = salon_content().model_dump(mode="json") | {"handover": [{"when": "angry", "to": "manager", "phone": "+919876543210"}]}
    assert c.post(f"/api/agents/{agent}/versions", json=with_number).status_code == 403
    assert "9876543210" not in "\n".join(db.iterdump())


def test_a_demo_account_cannot_take_a_real_number(judge, db, clock, salon):
    _, business, _ = judge
    db.execute("INSERT INTO phone_numbers (number, provider) VALUES ('+14155552671', 'twilio')")
    assert numbers.reserve(db, business, clock()) is None
    with pytest.raises(sqlite3.IntegrityError, match="demo"):
        db.execute("UPDATE phone_numbers SET status = 'reserved', business_id = ?", (business,))
    assert numbers.reserve(db, salon[0], clock())["number"] == "+14155552671"  # a real business can
    db.execute("INSERT INTO phone_numbers (number, provider, is_demo) VALUES ('+14155552672', 'demo', 1)")
    assert numbers.reserve(db, salon[0], clock()) is None  # and does not get a made-up one
    assert numbers.reserve(db, business, clock())["number"] == "+14155552672"


def test_a_demo_account_cannot_be_deleted_by_a_judge(judge, db):
    assert judge[0].post("/api/account/delete", json={"password": PASSWORD}).status_code == 403
    assert db.execute("SELECT count(*) FROM businesses").fetchone()[0] == 3


def test_a_judge_sees_nothing_from_real_businesses_or_the_admin_area(judge, world):  # noqa: F811
    c = judge[0]
    seen = "".join(c.get(p).text for p in ("/api/agents", "/api/calls", "/api/follow-ups", "/api/usage", "/api/business"))
    assert "Riya" not in seen and "98123" not in seen
    assert c.get(f"/api/calls/{world}").status_code == 404 and c.get(f"/api/calls/{world}/conversation").status_code == 404
    for path in ("me", "businesses", "calls", "history", "reports", "reviews", "usage"):
        assert c.get(f"/admin/api/{path}").status_code == 401
    assert c.post("/api/callers/delete", json={"phone": "+919812345678"}).json()["calls"] == 0


@pytest.mark.anyio
@pytest.mark.parametrize("audience, channel, shown", [("demo", "preview", 0), ("judge", "preview", 0), ("business", "test", 0), ("business", "phone", 1)])
async def test_messages_from_public_demos_and_checks_are_not_in_an_owner_s_list(app, db, settings, clock, salon, world, audience, channel, shown):  # noqa: F811
    """Found while writing these tests: calls were filtered this way, but messages were not."""
    call = calls.open_call(db, settings, business_id=salon[0], version_id=salon[1], channel=channel, audience=audience, visitor="v", caller="+919700011122", now=clock())
    c = Caller(calls.CallSession(db, settings, call, ScriptedModel([]), clock, can_transfer=False))
    await c.say("I want to speak to a person")
    c.session.finish()
    assert len(client(app, "asha@example.com").get("/api/follow-ups").json()) == shown


def test_each_judge_gets_their_own_salon(settings, clock, db, capsys):
    from app import cli
    for _ in range(2):
        cli.add_judge(settings, clock())
    judges = db.execute("SELECT u.email, u.business_id, b.is_demo, b.status, u.role FROM users u JOIN businesses b ON b.id = u.business_id").fetchall()
    assert [j["email"] for j in judges] == ["judge1@demo.test", "judge2@demo.test"] and len({j["business_id"] for j in judges}) == 2
    assert all((j["is_demo"], j["status"], j["role"]) == (1, "approved", "owner") for j in judges)
    file = settings.database_path.parent / "judge-logins.txt"
    lines = [x.split() for x in file.read_text().splitlines() if "judge" in x and "@" in x]
    assert (os.name == "nt" or file.stat().st_mode & 0o777 == 0o600) and len(lines) == 2
    assert all(password not in capsys.readouterr().out for *_, password in lines)
    for *_, email, password in lines:
        assert accounts.sign_in(db, "owner", email, password, "1.1.1.1", clock())


def test_taking_and_returning_a_number_is_in_the_history(db, salon, clock):
    db.execute("INSERT INTO phone_numbers (number, provider) VALUES ('+14155552671', 'twilio')")
    number = numbers.reserve(db, salon[0], clock())
    numbers.release(db, salon[0], number["id"], clock())
    assert [(r["what"], r["detail"]) for r in db.execute("SELECT what, detail FROM history ORDER BY id")] == [("Number reserved", "Ends in 2671"), ("Number returned", "Ends in 2671")]


def test_a_returned_number_rests_for_thirty_days(db, salon, clock):
    db.execute("INSERT INTO phone_numbers (number, provider) VALUES ('+14155552671', 'twilio')")
    numbers.release(db, salon[0], numbers.reserve(db, salon[0], clock())["id"], clock())
    clock.forward(days=29)
    numbers.wake(db, clock())
    assert numbers.reserve(db, salon[0], clock()) is None
    clock.forward(days=2)
    numbers.wake(db, clock())
    assert numbers.reserve(db, salon[0], clock())
