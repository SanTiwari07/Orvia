"""Old data: what is left of a call after its time is up, and what an owner can delete at once."""
import json

import pytest

from app import accounts, agents, calls, db as database, forget, numbers
from app.model import ScriptedModel, Tool

from .conftest import Caller, confirmed, salon_content
from .test_api import PASSWORD, app, client, world  # noqa: F401

pytestmark = pytest.mark.anyio
RIYA, OTHER = "+919812345678", "+919700011122"
PRIVATE = ("Riya", "9812345678", "98123 45678", "swollen", "Omkar", "9700011122")


def everything(db, *skip):
    """All text in the database, as someone who opened the file would find it."""
    return "\n".join(line for line in db.iterdump() if not any(f'INTO "{t}"' in line for t in skip))


async def a_full_call(db, settings, clock, salon, *, caller=RIYA, name="Riya", day="friday", time="11:00", **more):
    """Books, leaves a message and opens a ticket, so every table with a caller's details has a row."""
    content = salon_content(actions=["check_times", "book_appointment", "change_appointment", "look_up_order", "open_ticket"])
    version = agents.create(db, salon[0], content, clock())
    call = calls.open_call(db, settings, business_id=salon[0], version_id=version, channel="phone", caller=caller, visitor="203.0.113.9", provider_id=f"CA{caller}{day}{time}", now=clock(), **more)
    c = Caller(calls.CallSession(db, settings, call, ScriptedModel([
        [Tool("book_appointment", {"service": "haircut", "day": day, "time": time, "name": name})],
        [Tool("take_message", {"name": name, "about": "her swollen eye after the colour"})],
        [Tool("open_ticket", {"name": name, "issue": "swollen eye", "order_number": "1042"})],
        [Tool("refund_order", {"who": f"{name} on 98123 45678"})], ["I can't do refunds."]]), clock, can_transfer=False))
    for line in (f"It's {name}, a haircut", "yes", "and pass on a message about my swollen eye", "yes", "and a ticket", "yes", "and a refund"):
        await c.say(line)
    c.session.finish()
    return call["id"]


async def test_after_the_time_is_up_nothing_points_to_the_caller(db, settings, clock, salon):
    call = await a_full_call(db, settings, clock, salon)
    assert all(p in everything(db) for p in ("Riya", "9812345678", "swollen", "203.0.113.9"))
    clock.forward(days=29)
    assert forget.old(db, clock(), 30) == 0 and "Riya" in everything(db)
    clock.forward(days=2)
    assert forget.old(db, clock(), 30) == 1
    left = everything(db)
    for word in (*PRIVATE, "203.0.113.9", f"CA{RIYA}"):
        assert word not in left, word
    row = db.execute("SELECT * FROM calls WHERE id = ?", (call,)).fetchone()
    assert row["outcome"] == "done" and row["started_at"] and row["forgotten_at"]
    assert row["result"] == "Booked an appointment; Left a message; Opened a ticket"
    assert db.execute("SELECT count(*) FROM transcripts").fetchone()[0] == 0
    assert db.execute("SELECT seconds FROM usage").fetchone() and db.execute("SELECT service FROM appointments").fetchone()[0] == "Haircut"
    assert json.loads(db.execute("SELECT details FROM actions WHERE action = 'book_appointment'").fetchone()[0]) == {"service": "Haircut", "minutes": 30, "starts_at": "2027-01-01T05:30:00+00:00"}
    assert [r["status"] for r in db.execute("SELECT status FROM follow_ups UNION ALL SELECT status FROM tickets")] == ["done"] * len(db.execute("SELECT 1 FROM follow_ups UNION ALL SELECT 1 FROM tickets").fetchall())


async def test_it_is_gone_from_the_file_on_disk_too(db, settings, clock, salon):
    await a_full_call(db, settings, clock, salon)
    clock.forward(days=31)
    forget.old(db, clock(), 30)
    for file in settings.database_path.parent.glob("test.db*"):
        found = file.read_bytes()
        for word in ("Riya", "9812345678", "swollen"):
            assert word.encode() not in found, (file.name, word)


async def test_it_only_runs_once_and_leaves_newer_calls_alone(db, settings, clock, salon):
    await a_full_call(db, settings, clock, salon)
    clock.forward(days=20)
    await a_full_call(db, settings, clock, salon, caller=OTHER, name="Omkar", day="friday")
    clock.forward(days=11)
    assert forget.old(db, clock(), 30) == 1 and forget.old(db, clock(), 30) == 0
    left = everything(db)
    assert "Riya" not in left and "Omkar" in left and "9700011122" in left


async def test_an_appointment_still_to_come_keeps_its_name_until_it_is_over(db, settings, clock, salon):
    await a_full_call(db, settings, clock, salon, day="2027-02-12", time="11:00")
    clock.forward(days=31)  # 28 January
    forget.old(db, clock(), 30)
    kept = db.execute("SELECT name, phone FROM appointments").fetchone()
    assert (kept["name"], kept["phone"]) == ("Riya", RIYA) and "Riya" not in everything(db, "appointments")
    clock.forward(days=16)
    forget.old(db, clock(), 30)
    assert "Riya" not in everything(db) and "9812345678" not in everything(db)


async def test_a_call_that_never_finished_is_cleaned_as_well(db, settings, clock, ring):
    call = ring([[Tool("book_appointment", {"service": "haircut", "day": "friday", "time": "11:00", "name": "Riya"})]])
    await call.say("It's Riya")  # and the server stops here, so there is no transcript
    clock.forward(days=31)
    assert forget.old(db, clock(), 30) == 1
    assert "Riya" not in everything(db) and "9812345678" not in everything(db)


async def test_a_shorter_time_applies_to_calls_already_stored(db, settings, clock, salon):
    await a_full_call(db, settings, clock, salon)
    clock.forward(days=8)
    assert forget.old(db, clock(), 7) == 1


@pytest.mark.parametrize("days", ["0", "-5"])
async def test_the_number_of_days_must_make_sense(monkeypatch, days):
    from app.settings import Settings
    monkeypatch.setenv("TRANSCRIPT_DAYS", days)
    with pytest.raises(ValueError):
        Settings(_env_file=None)


async def test_the_server_does_it_by_itself(db, settings, clock, salon, app):  # noqa: F811
    from app.api import tidy
    await a_full_call(db, settings, clock, salon)
    accounts.sign_in(db, "owner", "someone@private.example", "wrong password", "198.51.100.7", clock())
    clock.forward(days=31)
    tidy(settings, clock())
    assert "Riya" not in everything(db) and "someone@private.example" not in everything(db) and "198.51.100.7" not in everything(db)


# One caller ----------------------------------------------------------------------------------------

async def test_an_owner_deletes_one_caller_and_nobody_else(app, world, db, settings, clock, salon):  # noqa: F811
    await a_full_call(db, settings, clock, salon, day="saturday")
    await a_full_call(db, settings, clock, salon, caller=OTHER, name="Omkar", day="sunday")
    db.execute("INSERT INTO orders (business_id, number, name, phone, status) VALUES (?, '1042', 'Riya Rao', ?, 'sent'), (?, '1043', 'Omkar', ?, 'sent')", (salon[0], RIYA, salon[0], OTHER))
    asha = client(app, "asha@example.com")
    found = asha.post("/api/callers/find", json={"phone": "98123 45678"}).json()
    assert found == {"calls": 2, "coming_appointments": 2, "orders": 1, "mentions": 1}  # Omkar's call names her number once
    assert "Riya" in everything(db)  # looking changes nothing
    assert asha.post("/api/callers/delete", json={"phone": "98123 45678"}).json() == found
    left = everything(db)
    for word in ("Riya", "9812345678", "98123 45678"):
        assert word not in left, word
    assert "Omkar" in left and "9700011122" in left
    assert db.execute("SELECT count(*) FROM appointments WHERE status = 'booked'").fetchone()[0] == 1
    assert db.execute("SELECT count(*) FROM appointment_slots").fetchone()[0] == 1  # the time is free for someone else
    noted = db.execute("SELECT detail FROM history WHERE what = 'Caller deleted'").fetchone()["detail"]
    assert "2 calls" in noted and "5678" not in noted


async def test_a_caller_who_gave_the_number_from_another_phone_is_found(app, world, db, settings, clock, salon):  # noqa: F811
    db.execute("UPDATE calls SET caller = ?", (OTHER,))
    db.execute("UPDATE appointments SET phone = ?", (RIYA,))
    asha = client(app, "asha@example.com")
    assert asha.post("/api/callers/delete", json={"phone": RIYA}).json()["calls"] == 1
    assert "Riya" not in everything(db)


@pytest.mark.parametrize("said", ["my sister is on 98123 45678", "try nine eight one two three, four five six seven eight", "try 0 98123-45678"])
async def test_a_number_only_said_in_another_call_takes_that_conversation_with_it(app, world, db, ring, salon, said):  # noqa: F811
    call = ring([["OK."]], caller=OTHER)
    await call.say(said)
    call.session.finish()
    db.execute("UPDATE calls SET channel = 'phone'")
    asha = client(app, "asha@example.com")
    assert asha.post("/api/callers/delete", json={"phone": RIYA}).json()["mentions"] == 1
    assert db.execute("SELECT count(*) FROM transcripts").fetchone()[0] == 0
    assert db.execute("SELECT caller FROM calls WHERE caller IS NOT NULL").fetchone()["caller"] == OTHER  # the other caller's own details stay


async def test_an_owner_cannot_delete_another_business_s_caller(app, world, db):  # noqa: F811
    omar = client(app, "omar@example.com")
    assert omar.post("/api/callers/delete", json={"phone": RIYA}).json() == {"calls": 0, "coming_appointments": 0, "orders": 0, "mentions": 0}
    assert "Riya" in everything(db)
    assert omar.post("/api/callers/delete", json={"phone": "12"}).status_code == 422


async def test_deleting_someone_who_is_on_the_phone_ends_the_call_and_keeps_nothing(app, world, db, ring, salon, clock):  # noqa: F811
    call = ring([["Sure."], ["Sure."]])
    await call.say("It's Riya")
    assert client(app, "asha@example.com").post("/api/callers/delete", json={"phone": RIYA}).status_code == 200
    assert "Goodbye" in await call.say("Riya again, on 98123 45678")
    call.session.finish()
    assert "Riya" not in everything(db) and "9812345678" not in everything(db)


# The whole account ---------------------------------------------------------------------------------

async def test_deleting_the_account_removes_everything_and_rests_the_numbers(app, world, db, settings, clock, salon):  # noqa: F811
    await a_full_call(db, settings, clock, salon, day="saturday")
    boss = db.execute("SELECT id FROM users WHERE role = 'admin'").fetchone()["id"]
    db.execute("INSERT INTO access_log (admin_id, call_id, reason, at) VALUES (?, ?, 'Asha asked us to look', '2026-12-28')", (boss, world))
    db.execute("INSERT INTO orders (business_id, number, name, phone, status) VALUES (?, '1042', 'Riya Rao', ?, 'sent')", (salon[0], RIYA))
    db.execute("INSERT INTO phone_numbers (number, provider, status, business_id) VALUES ('+14155552671', 'demo', 'reserved', ?)", (salon[0],))
    confirmed(db, salon[0], OTHER)
    asha = client(app, "asha@example.com")
    asha.put("/api/business", json={"name": "Glow and Co", "timezone": "Asia/Kolkata", "contact_name": "Asha Private", "contact_phone": "98765 43210"})
    assert asha.post("/api/account/delete", json={"password": PASSWORD}).status_code == 204
    left = everything(db)
    for word in ("Riya", "9812345678", "asha@example.com", "Asha", "Glow", "9876543210", "9700011122"):
        assert word not in left, word
    tables = [t["name"] for t in db.execute("SELECT name FROM sqlite_master WHERE type = 'table'")]
    owned = [t for t in tables if t != "history" and any(c["name"] == "business_id" for c in db.execute(f"PRAGMA table_info({t})"))]
    assert len(owned) >= 14
    for table in owned:  # also covers any table added later
        assert db.execute(f"SELECT count(*) FROM {table} WHERE business_id = ?", (salon[0],)).fetchone()[0] == 0, table
    assert db.execute("SELECT status FROM phone_numbers").fetchone()["status"] == "resting"
    last = db.execute("SELECT what, detail, business_id FROM history ORDER BY id DESC LIMIT 1").fetchone()
    assert last["what"] == "Account deleted" and "2 calls" in last["detail"] and last["business_id"] == salon[0]
    assert db.execute("SELECT count(*) FROM history WHERE business_id = ? AND detail <> '' AND what <> 'Account deleted'", (salon[0],)).fetchone()[0] == 0
    assert db.execute("SELECT count(*) FROM agents").fetchone()[0] == 1  # the other business is untouched
    assert asha.get("/api/me").status_code == 401
    assert client(app).post("/api/sign-in", json={"email": "asha@example.com", "password": PASSWORD}).status_code == 401


async def test_the_account_needs_the_password_and_guessing_is_limited(app, world, db):  # noqa: F811
    asha = client(app, "asha@example.com")
    for _ in range(5):
        assert asha.post("/api/account/delete", json={"password": "wrong password"}).status_code == 422
    assert asha.post("/api/account/delete", json={"password": PASSWORD}).status_code == 429
    assert db.execute("SELECT count(*) FROM businesses").fetchone()[0] == 2


async def test_a_call_in_progress_ends_when_the_account_goes(app, world, db, ring):  # noqa: F811
    call = ring([["Sure."], ["Sure."]])
    await call.say("Hello")
    assert client(app, "asha@example.com").post("/api/account/delete", json={"password": PASSWORD}).status_code == 204
    assert "Goodbye" in await call.say("Are you there? It's Riya")
    call.session.finish()  # nothing left to write to, and no error
    assert "Riya" not in everything(db)


async def test_a_half_finished_deletion_changes_nothing(app, world, db, monkeypatch):  # noqa: F811
    def broken(*_, **__):
        raise database.sqlite3.OperationalError("disk full")
    monkeypatch.setattr(numbers, "release_all", broken, raising=False)
    from fastapi.testclient import TestClient
    asha = client(app, "asha@example.com")
    asha = TestClient(app, headers=asha.headers, cookies=asha.cookies, raise_server_exceptions=False)
    assert asha.post("/api/account/delete", json={"password": PASSWORD}).status_code == 500
    assert "Riya" in everything(db) and "asha@example.com" in everything(db)


async def test_reading_a_conversation_is_in_the_history_too(app, world, db):  # noqa: F811
    """The access log goes with the call, so the history keeps the fact that someone looked."""
    team = client(app, "team@example.com", "/admin")
    team.post("/admin/api/transcript-access", json={"call_id": world, "reason": "Owner reported a wrong booking"})
    assert db.execute("SELECT detail FROM history WHERE what = 'Read a conversation'").fetchone()["detail"] == "Owner reported a wrong booking"
