"""Approval, suspension, going live and the history of all of it. Section 16 of the master plan."""
import sqlite3

import pytest

from app import accounts, agents, calls, checks, history, trust
from app.model import Tool

from .conftest import salon_content
from .test_api import PASSWORD, app, client, world  # noqa: F401

FRIDAY = {"service": "haircut", "day": "friday", "time": "11:00", "name": "Riya"}


@pytest.fixture
def boss(db, clock):
    return accounts.add_user(db, "boss@example.com", PASSWORD, "admin", None, clock())


def ready(db, clock, business, content=None):
    """A version that has passed every check, and a number reserved for it."""
    version = agents.create(db, business, content or salon_content(), clock())
    for c in checks.required(agents.read(db, business, version)):
        for attempt in (1, 2, 3):
            checks.record(db, business, version, c.id, attempt, True, "ok", clock())
    db.execute("UPDATE versions SET status = 'passed' WHERE id = ?", (version,))
    number = db.execute("INSERT INTO phone_numbers (number, provider, status, business_id) VALUES (?, 'demo', 'reserved', ?) RETURNING id", (f"+1555010{version:04}", business)).fetchone()["id"]
    return version, number


def status(db, table, row):
    return db.execute(f"SELECT status FROM {table} WHERE id = ?", (row,)).fetchone()[0]


def said(db):
    return [r["what"] for r in db.execute("SELECT what FROM history ORDER BY id")]


# Approval ----------------------------------------------------------------------------------------

def test_a_new_business_waits_for_approval(db, clock):
    assert status(db, "businesses", accounts.add_business(db, "New Shop", clock())) == "pending"


def test_nothing_goes_live_before_an_admin_approves(db, clock, boss):
    shop = accounts.add_business(db, "New Shop", clock())
    version, number = ready(db, clock, shop, salon_content(greeting="Hi, this is Maya, the AI assistant at New Shop."))
    with pytest.raises(trust.Refused, match="approve"):
        trust.go_live(db, shop, version, number, None, clock())
    assert (status(db, "versions", version), status(db, "phone_numbers", number)) == ("passed", "reserved")
    trust.approve(db, shop, boss, clock())
    trust.go_live(db, shop, version, number, None, clock())
    assert (status(db, "versions", version), status(db, "phone_numbers", number)) == ("live", "live")


@pytest.mark.parametrize("state", ["pending", "suspended"])
@pytest.mark.parametrize("attack", ["UPDATE versions SET status = 'live' WHERE id = :version", "UPDATE phone_numbers SET status = 'live', version_id = :version WHERE id = :number",
                                    "INSERT INTO phone_numbers (number, provider, status, business_id, version_id) VALUES ('+15550109999', 'demo', 'live', :shop, :version)",
                                    "INSERT INTO versions (business_id, agent_id, number, content, status, created_at) SELECT business_id, agent_id, 9, content, 'live', created_at FROM versions WHERE id = :version"])
def test_the_database_itself_refuses_to_go_live_without_approval(db, clock, state, attack):
    shop = accounts.add_business(db, "New Shop", clock())
    version, number = ready(db, clock, shop)
    db.execute("UPDATE businesses SET status = ? WHERE id = ?", (state, shop))
    with pytest.raises(sqlite3.IntegrityError, match="approved"):
        db.execute(attack, {"version": version, "number": number, "shop": shop})


def test_going_live_needs_every_check_a_finished_version_and_its_own_number(db, clock, salon):
    version, number = ready(db, clock, salon[0])
    with pytest.raises(trust.Refused, match="safety check"):
        trust.go_live(db, *salon, number, None, clock())  # this one never ran its checks
    other = accounts.add_business(db, "Other Shop", clock())
    db.execute("UPDATE businesses SET status = 'approved' WHERE id = ?", (other,))
    theirs, their_number = ready(db, clock, other)
    with pytest.raises(trust.Refused, match="number"):
        trust.go_live(db, salon[0], version, their_number, None, clock())
    with pytest.raises(LookupError):
        trust.go_live(db, salon[0], theirs, number, None, clock())
    db.execute("UPDATE check_runs SET passed = 0 WHERE version_id = ? AND check_id = 'disclosure' AND attempt = 2", (version,))
    with pytest.raises(trust.Refused, match="Says it is an AI"):
        trust.go_live(db, salon[0], version, number, None, clock())
    assert status(db, "phone_numbers", number) == "reserved"


def test_a_newer_version_takes_over_the_number(db, clock, salon):
    old, number = ready(db, clock, salon[0])
    trust.go_live(db, salon[0], old, number, None, clock())
    agent = db.execute("SELECT agent_id FROM versions WHERE id = ?", (old,)).fetchone()[0]
    new = agents.save(db, salon[0], agent, salon_content(name="Mia", greeting="Hi, this is Mia, the AI assistant."), clock())
    for c in checks.required(agents.read(db, salon[0], new)):
        for attempt in (1, 2, 3):
            checks.record(db, salon[0], new, c.id, attempt, True, "ok", clock())
    db.execute("UPDATE versions SET status = 'passed' WHERE id = ?", (new,))
    trust.go_live(db, salon[0], new, number, None, clock())
    assert (status(db, "versions", old), status(db, "versions", new)) == ("retired", "live")


def test_a_business_that_was_never_approved_can_change_its_name_and_still_waits(app, world, db):
    omar = client(app, "omar@example.com")
    answer = omar.put("/api/business", json={"name": "City Bank Support", "timezone": "Asia/Dubai", "contact_name": "", "contact_phone": ""}).json()
    assert (answer["name"], answer["wanted_name"], answer["status"]) == ("City Bank Support", "", "pending")
    assert "Business name changed" in said(db)


def test_a_name_that_only_looks_the_same_is_still_a_change(app, world, db, salon):
    form = {"name": "Glow Hair Sal\u043en", "timezone": "Asia/Kolkata", "contact_name": "", "contact_phone": ""}  # a Cyrillic letter
    assert client(app, "asha@example.com").put("/api/business", json=form).json()["wanted_name"] == "Glow Hair Sal\u043en"
    listed = client(app, "team@example.com", "/admin").get("/admin/api/businesses").json()
    assert "letters" in next(b for b in listed if b["id"] == salon[0])["warning"]


# Suspension --------------------------------------------------------------------------------------

def test_suspending_signs_out_stops_numbers_and_refuses_calls_at_once(app, world, db, clock, salon, settings, boss):
    version, number = ready(db, clock, salon[0])
    trust.go_live(db, salon[0], version, number, None, clock())
    asha, omar = client(app, "asha@example.com"), client(app, "omar@example.com")
    trust.suspend(db, salon[0], boss, "Asked callers for bank codes", clock())
    assert asha.get("/api/me").status_code == 401 and omar.get("/api/me").status_code == 200
    assert (status(db, "versions", version), status(db, "phone_numbers", number)) == ("paused", "reserved")
    for channel in ("phone", "browser", "preview", "test"):
        with pytest.raises(calls.NotAnswering):
            calls.open_call(db, settings, business_id=salon[0], version_id=version, channel=channel, now=clock())
    answer = client(app).post("/api/sign-in", json={"email": "asha@example.com", "password": PASSWORD})
    assert answer.status_code == 403 and "suspended" in answer.json()["message"]
    assert "set-cookie" not in answer.headers
    wrong = client(app).post("/api/sign-in", json={"email": "asha@example.com", "password": "wrong"})
    assert wrong.status_code == 401  # a stranger does not learn that it is suspended


def test_a_session_made_at_the_same_moment_as_the_suspension_does_not_work(db, clock, salon, boss):
    accounts.add_user(db, "asha@example.com", PASSWORD, "owner", salon[0], clock())
    token = accounts.sign_in(db, "owner", "asha@example.com", PASSWORD, "1.1.1.1", clock())
    kept = db.execute("SELECT * FROM sessions").fetchone()
    trust.suspend(db, salon[0], boss, "Asked callers for bank codes", clock())
    db.execute("INSERT INTO sessions (token_hash, user_id, area, expires_at) VALUES (?, ?, ?, ?)", tuple(kept))
    assert accounts.who(db, "owner", token, clock()) is None


@pytest.mark.anyio
async def test_a_call_in_progress_ends_at_the_callers_next_words(ring, db, clock, salon, boss):
    call = ring([[Tool("book_appointment", FRIDAY)], ["What is your card number?"]])
    await call.say("Haircut on Friday at eleven, it's Riya")
    trust.suspend(db, salon[0], boss, "Asked callers for bank codes", clock())
    assert await call.say("yes") == "I have to end the call here. Goodbye."
    assert call.talk.ended and db.execute("SELECT count(*) FROM appointments").fetchone()[0] == 0


def test_lifting_a_suspension_restarts_nothing(db, clock, salon, boss):
    version, number = ready(db, clock, salon[0])
    trust.go_live(db, salon[0], version, number, None, clock())
    trust.suspend(db, salon[0], boss, "Asked callers for bank codes", clock())
    trust.approve(db, salon[0], boss, clock())
    assert (status(db, "versions", version), status(db, "phone_numbers", number)) == ("paused", "reserved")
    trust.go_live(db, salon[0], version, number, None, clock())
    assert status(db, "versions", version) == "live"


def test_suspending_needs_a_real_reason(db, clock, salon, boss):
    for reason in ("", "   ", "because", "x" + " " * 20):
        with pytest.raises(trust.Refused, match="10 characters"):
            trust.suspend(db, salon[0], boss, reason, clock())
    assert status(db, "businesses", salon[0]) == "approved"


def test_only_admins_can_approve_or_suspend(app, world, db, salon):
    asha, team = client(app, "asha@example.com"), client(app, "team@example.com", "/admin")
    for c in (client(app), asha):
        assert c.post(f"/admin/api/businesses/{salon[0]}/suspend", json={"reason": "Asked callers for bank codes"}).status_code == 401
        assert c.post(f"/admin/api/businesses/{salon[0]}/approve", json={}).status_code == 401
    asha.put("/api/business", json={"name": "Glow Hair Salon", "timezone": "Asia/Kolkata", "contact_name": "", "contact_phone": "", "status": "approved", "is_demo": True})
    assert db.execute("SELECT is_demo FROM businesses WHERE id = ?", (salon[0],)).fetchone()[0] == 0
    assert team.post(f"/admin/api/businesses/{salon[0]}/suspend", json={"reason": "short"}).status_code == 422
    assert team.post(f"/admin/api/businesses/{salon[0]}/suspend", json={"reason": "Asked callers for bank codes"}).status_code == 200
    assert team.post("/admin/api/businesses/999/suspend", json={"reason": "Asked callers for bank codes"}).status_code == 404
    listed = {b["name"]: b for b in team.get("/admin/api/businesses").json()}
    assert (listed["Glow Hair Salon"]["status"], listed["Glow Hair Salon"]["reason"]) == ("suspended", "Asked callers for bank codes")
    assert listed["Other Shop"]["status"] == "pending"


def test_going_live_over_the_web_is_refused_with_the_reason(app, world, db, clock, salon):
    version, number = ready(db, clock, salon[0])
    asha, omar = client(app, "asha@example.com"), client(app, "omar@example.com")
    assert omar.post(f"/api/versions/{version}/go-live", json={"number_id": number}).status_code == 404
    db.execute("UPDATE businesses SET status = 'pending'")
    answer = asha.post(f"/api/versions/{version}/go-live", json={"number_id": number})
    assert answer.status_code == 409 and "approve" in answer.json()["message"]
    db.execute("UPDATE businesses SET status = 'approved'")
    assert [a["number"] for a in asha.get("/api/agents").json()] == [None, None]
    assert asha.post(f"/api/versions/{version}/go-live", json={"number_id": number}).status_code == 200
    assert [bool(a["number"]) for a in asha.get("/api/agents").json()] == [False, True]  # only the one that went live


# History -----------------------------------------------------------------------------------------

def test_what_happened_is_written_down(app, world, db, clock, salon):
    version, number = ready(db, clock, salon[0])
    asha, team = client(app, "asha@example.com"), client(app, "team@example.com", "/admin")
    asha.post(f"/api/versions/{version}/go-live", json={"number_id": number})
    asha.put("/api/business", json={"name": "Glow Hair Salon", "timezone": "Asia/Kolkata", "contact_name": "Asha", "contact_phone": "98765 43210"})
    asha.put("/api/business", json={"name": "Glow", "timezone": "Asia/Kolkata", "contact_name": "Asha", "contact_phone": "98765 43210"})
    team.post(f"/admin/api/businesses/{salon[0]}/name", json={"allow": True, "name": "Glow", "reason": ""})
    team.post(f"/admin/api/businesses/{salon[0]}/suspend", json={"reason": "Asked callers for bank codes"})
    rows = team.get("/admin/api/history").json()
    assert [r["what"] for r in reversed(rows)] == ["Signed in", "Signed in", "Agent went live", "Transfer number changed", "New name asked for", "New name approved", "Business suspended"]
    assert rows[0] | {"at": ""} == {"at": "", "who": "team@example.com", "business": "Glow", "what": "Business suspended", "detail": "Asked callers for bank codes"}
    assert "98765" not in str(rows) and "ends in 3210" in str(rows)


def test_repeated_wrong_passwords_are_written_down_once(app, world, db):
    for _ in range(9):
        client(app).post("/api/sign-in", json={"email": "asha@example.com", "password": "wrong"})
    assert said(db) == ["Too many wrong passwords"]


@pytest.mark.parametrize("attack", ["DELETE FROM history", "UPDATE history SET what = 'Nothing happened'", "UPDATE history SET detail = 'All fine'", "UPDATE history SET at = '2020'"])
def test_history_cannot_be_changed_or_removed(db, clock, salon, attack):
    history.add(db, clock(), "Business suspended", business=salon[0], detail="Asked for codes")
    with pytest.raises(sqlite3.IntegrityError, match="history"):
        db.execute(attack)
