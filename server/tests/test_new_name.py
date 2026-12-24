"""An approved business asks for a new name. Its numbers keep working under the old one until an admin decides. Section 16."""
import sqlite3

import pytest

from app import actions, agents, calls, scan, trust

from .conftest import salon_content
from .test_api import app, client, world  # noqa: F401
from .test_trust import boss, ready, said, status  # noqa: F401

FORM = {"name": "Glow Hair Salon", "timezone": "Asia/Kolkata", "contact_name": "", "contact_phone": ""}
OLD, NEW = "Glow Hair Salon", "Shine Studio"


@pytest.fixture
def live(db, clock, salon):
    """Glow Hair Salon with an agent that is answering calls."""
    version, number = ready(db, clock, salon[0])
    trust.go_live(db, salon[0], version, number, None, clock())
    return salon[0], version, number


def on_a_call(db, settings, clock, business, version):
    """What an agent on a real call has been told, and how it answers."""
    call = calls.open_call(db, settings, business_id=business, version_id=version, channel="phone", now=clock())
    talk = calls.CallSession(db, settings, call, None, clock, can_transfer=False).conversation
    return talk._system + talk.ctx.content.spoken_greeting()


def still_answering(db, live):
    return (status(db, "businesses", live[0]), status(db, "versions", live[1]), status(db, "phone_numbers", live[2])) == ("approved", "live", "live")


def test_numbers_keep_answering_under_the_old_name_until_an_admin_approves(app, world, db, clock, settings, live, boss):
    asha, team = client(app, "asha@example.com"), client(app, "team@example.com", "/admin")
    answer = asha.put("/api/business", json=FORM | {"name": NEW}).json()
    assert (answer["name"], answer["wanted_name"], answer["status"]) == (OLD, NEW, "approved")
    assert still_answering(db, live)
    told = on_a_call(db, settings, clock, *live[:2])
    assert OLD in told and NEW not in told
    assert asha.get("/api/me").json()["business"] == OLD
    assert team.get("/admin/api/me").json()["waiting"]["businesses"] == 2  # Other Shop, and this name

    assert team.post(f"/admin/api/businesses/{live[0]}/name", json={"allow": True, "name": NEW, "reason": ""}).status_code == 200
    assert still_answering(db, live)
    told = on_a_call(db, settings, clock, *live[:2])
    assert NEW in told and OLD not in told.replace(salon_content().job_text, "")
    after = asha.get("/api/business").json()
    assert (after["name"], after["wanted_name"]) == (NEW, "")
    assert said(db)[-2:] == ["New name asked for", "New name approved"]


def test_a_refused_name_changes_nothing_and_the_owner_sees_why(app, world, db, live):
    asha, team = client(app, "asha@example.com"), client(app, "team@example.com", "/admin")
    asha.put("/api/business", json=FORM | {"name": "City Bank Support"})
    listed = next(b for b in team.get("/admin/api/businesses").json() if b["name"] == OLD)
    assert listed["wanted_name"] == "City Bank Support" and "Bank" in listed["warning"]
    door = f"/admin/api/businesses/{live[0]}/name"
    assert team.post(door, json={"allow": False, "name": "City Bank Support", "reason": "no"}).status_code == 422
    assert team.post(door, json={"allow": False, "name": "City Bank Support", "reason": "You are not a bank"}).status_code == 200
    b = asha.get("/api/business").json()
    assert (b["name"], b["wanted_name"], b["name_refused"]) == (OLD, "", "You are not a bank")
    assert still_answering(db, live) and said(db)[-1] == "New name refused"
    asha.put("/api/business", json=FORM | {"name": NEW})
    assert asha.get("/api/business").json()["name_refused"] == ""


def test_going_back_to_the_old_name_takes_the_request_back(app, world, db, live):
    asha = client(app, "asha@example.com")
    asha.put("/api/business", json=FORM | {"name": NEW})
    assert asha.put("/api/business", json=FORM).json()["wanted_name"] == ""
    assert still_answering(db, live) and said(db)[-1] == "New name taken back"


def test_an_admin_only_approves_the_name_they_saw(app, world, db, live):
    asha, team = client(app, "asha@example.com"), client(app, "team@example.com", "/admin")
    asha.put("/api/business", json=FORM | {"name": NEW})
    asha.put("/api/business", json=FORM | {"name": "City Bank Support"})  # changed while the admin was reading
    answer = team.post(f"/admin/api/businesses/{live[0]}/name", json={"allow": True, "name": NEW, "reason": ""})
    assert answer.status_code == 422 and "changed" in answer.json()["message"]
    assert db.execute("SELECT name FROM businesses WHERE id = ?", (live[0],)).fetchone()[0] == OLD

    omar, other = client(app, "omar@example.com"), next(b for b in team.get("/admin/api/businesses").json() if b["name"] == "Other Shop")
    omar.put("/api/business", json=FORM | {"name": "City Bank Support"})  # a business that was never approved
    assert team.post(f"/admin/api/businesses/{other['id']}/approve", json={"name": "Other Shop"}).status_code == 422
    assert status(db, "businesses", other["id"]) == "pending"


def test_only_an_admin_decides_about_a_name(app, world, db, live):
    asha = client(app, "asha@example.com")
    asha.put("/api/business", json=FORM | {"name": NEW, "wanted_name": "", "name_refused": ""})
    for c in (client(app), asha):
        assert c.post(f"/admin/api/businesses/{live[0]}/name", json={"allow": True, "name": NEW, "reason": ""}).status_code == 401
    team = client(app, "team@example.com", "/admin")
    assert team.post("/admin/api/businesses/999/name", json={"allow": True, "name": NEW, "reason": ""}).status_code == 404


def test_suspending_still_stops_everything_while_a_name_waits(app, world, db, clock, settings, live, boss):
    asha = client(app, "asha@example.com")
    asha.put("/api/business", json=FORM | {"name": NEW})
    trust.suspend(db, live[0], boss, "Asked callers for bank codes", clock())
    assert (status(db, "businesses", live[0]), status(db, "versions", live[1]), status(db, "phone_numbers", live[2])) == ("suspended", "paused", "reserved")
    assert asha.get("/api/me").status_code == 401
    with pytest.raises(calls.NotAnswering):
        calls.open_call(db, settings, business_id=live[0], version_id=live[1], channel="phone", now=clock())
    trust.decide_name(db, live[0], boss, True, NEW, "", clock())  # the name is one decision, and lifting the suspension is another
    assert status(db, "businesses", live[0]) == "suspended" and status(db, "phone_numbers", live[2]) == "reserved"


@pytest.mark.parametrize("where", [{"greeting": "Hi, this is Maya, the AI assistant at SHINE  Studio."}, {"duties": ["Welcome people to Shine Studio"]}, {"role": "Receptionist at Shine Studio"}, {"job_text": "Say shine studio is the new name."}])
def test_agents_cannot_be_given_the_new_name_early(db, clock, live, boss, where):
    business, version, number = live
    agent = db.execute("SELECT agent_id FROM versions WHERE id = ?", (version,)).fetchone()[0]
    early = salon_content(**where)
    before, _ = ready(db, clock, business, early)  # written before the name was asked for
    trust.ask_name(db, business, NEW, None, clock())
    with pytest.raises(scan.Blocked, match="approved"):
        agents.save(db, business, agent, early, clock())
    with pytest.raises(trust.Refused, match="approved"):
        trust.go_live(db, business, before, number, None, clock())
    trust.decide_name(db, business, boss, True, NEW, "", clock())
    assert agents.save(db, business, agent, early, clock())


def test_a_shorter_new_name_does_not_block_the_approved_one(db, clock, live):
    trust.ask_name(db, live[0], "Glow", None, clock())
    agent = db.execute("SELECT agent_id FROM versions WHERE id = ?", (live[1],)).fetchone()[0]
    assert agents.save(db, live[0], agent, salon_content(greeting="Hi, this is Maya, the AI assistant at Glow Hair Salon. How can I help?"), clock())
    with pytest.raises(scan.Blocked):
        agents.save(db, live[0], agent, salon_content(greeting="Hi, this is Maya, the AI assistant at Glow."), clock())


def test_a_greeting_follows_every_approved_name_without_doubling_it(db, clock, settings, live, boss):
    greeting = lambda: actions.Context.for_call(db, db.execute("SELECT * FROM calls WHERE id = ?", (calls.open_call(db, settings, business_id=live[0], version_id=live[1], channel="phone", now=clock())["id"],)).fetchone(), clock, ["IN"]).content.greeting  # noqa: E731
    for name in ("Glow", "Glow Hair Salon and Spa", NEW, OLD):
        trust.ask_name(db, live[0], name, None, clock())
        trust.decide_name(db, live[0], boss, True, name, "", clock())
        assert greeting() == f"Hi, this is Maya, the AI assistant at {name}. How can I help?"


@pytest.mark.parametrize("attack", ["UPDATE businesses SET name = 'City Bank' WHERE id = ?", "UPDATE businesses SET name = 'Glow Hair Sal\u043en' WHERE id = ?"])
def test_the_database_refuses_a_new_name_that_nobody_approved(db, live, attack):
    with pytest.raises(sqlite3.IntegrityError, match="name"):
        db.execute(attack, (live[0],))
    assert still_answering(db, live)


def test_a_demo_business_cannot_ask_for_a_new_name(db, clock, live):
    db.execute("UPDATE businesses SET is_demo = 1 WHERE id = ?", (live[0],))
    with pytest.raises(sqlite3.IntegrityError, match="demo"):
        trust.ask_name(db, live[0], NEW, None, clock())
