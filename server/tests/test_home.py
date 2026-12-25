"""The owner's daily screens: Home, Calls, Needs you and Usage. Every number comes from a real record."""
import asyncio

import pytest

from app import accounts, agents, calls, samples
from app.model import ScriptedModel, Tool

from .conftest import Caller
from .test_api import app, client, world  # noqa: F401


def play(db, settings, clock, business, version, says, script, *, channel="phone", caller="+919812345678", audience="business", transferred=False, seconds=60, visitor=None):
    """One finished call, kept the way a real one is."""
    async def go():
        call = calls.open_call(db, settings, business_id=business, version_id=version, channel=channel, caller=caller, audience=audience, visitor=visitor, now=clock())
        c = Caller(calls.CallSession(db, settings, call, ScriptedModel(script), clock, can_transfer=False))
        for words in says:
            await c.say(words)
        clock.forward(seconds=seconds)
        c.session.finish(transferred=transferred)
        return call["id"]
    return asyncio.run(go())


MESSAGE = (["It's Karan, I'd like a call back about a colour", "yes"], [[Tool("take_message", {"name": "Karan", "about": "a colour appointment"})]])


@pytest.fixture
def day(app, world, db, settings, clock, salon):  # noqa: F811
    """The salon's day so far: one booking (made by `world`), one message and one preview call."""
    message = play(db, settings, clock, *salon, *MESSAGE, caller="+919800000001")
    preview = play(db, settings, clock, *salon, ["What time do you open?"], [["We open at ten."]], channel="preview", caller=None)
    return {"booking": world, "message": message, "preview": preview}


def test_home_says_who_needs_you_what_happened_today_and_how_each_agent_is(app, day):  # noqa: F811
    home = client(app, "asha@example.com").get("/api/home").json()
    assert home["part"] == "morning"
    [need] = home["needs"]
    assert (need["name"], need["wants"], need["agent"], need["phone"], need["call"]) == ("Karan", "a colour appointment", "Maya", "+91 98000 00001", day["message"])
    assert home["waiting"] == 1
    assert home["today"] == {"calls": 3, "previews": 1, "bookings": 1, "messages": 1, "transferred": 0}
    [maya] = home["agents"]
    assert (maya["name"], maya["calls_today"], maya["calls_week"]) == ("Maya", 3, 3)


def test_nothing_from_another_business_a_safety_check_or_a_visitor_is_counted(app, world, db, settings, clock, salon):  # noqa: F811
    play(db, settings, clock, *salon, ["Hello"], [["Hi."]], channel="test", caller=None)
    other = client(app, "omar@example.com").get("/api/home").json()
    assert other["today"]["calls"] == 0 and other["needs"] == [] and [a["name"] for a in other["agents"]] == ["Leo"]
    assert client(app, "asha@example.com").get("/api/home").json()["today"]["calls"] == 1


def test_today_starts_at_midnight_in_the_businesss_own_time_zone(app, world, db, clock, salon):  # noqa: F811
    owner = client(app, "asha@example.com")
    clock.forward(seconds=13 * 3600)  # past ten at night in India
    assert owner.get("/api/home").json()["part"] == "evening" and owner.get("/api/home").json()["today"]["calls"] == 1
    clock.forward(seconds=2 * 3600)  # past midnight there, and still the same day in London
    assert owner.get("/api/home").json()["today"]["calls"] == 0


def test_an_item_is_marked_as_done_once_and_can_be_brought_back(app, day, db):  # noqa: F811
    owner = client(app, "asha@example.com")
    [item] = owner.get("/api/home").json()["needs"]
    where = f"/api/follow-ups/{item['id']}"
    for other in (client(app, "omar@example.com"), client(app)):
        assert other.post(f"{where}/done").status_code in (401, 404)
    assert db.execute("SELECT status FROM follow_ups").fetchone()[0] == "open"
    assert owner.post(f"{where}/done").status_code == 204 and owner.post(f"{where}/done").status_code == 204
    first = db.execute("SELECT status, done_at FROM follow_ups").fetchone()
    assert first["status"] == "done" and first["done_at"]
    assert owner.get("/api/home").json()["needs"] == [] and owner.get("/api/home").json()["waiting"] == 0
    assert [f["status"] for f in owner.get("/api/follow-ups").json()] == ["done"]
    assert owner.post(f"{where}/open").status_code == 204
    assert tuple(db.execute("SELECT status, done_at FROM follow_ups").fetchone()) == ("open", None)
    assert owner.post("/api/follow-ups/999/done").status_code == 404


def test_a_call_shows_what_was_done_and_what_is_left(app, day):  # noqa: F811
    owner = client(app, "asha@example.com")
    listed = {c["id"]: c for c in owner.get("/api/calls").json()}
    assert (listed[day["message"]]["follow_up"], listed[day["booking"]]["follow_up"]) == ("open", None)
    booking, message = (owner.get(f"/api/calls/{day[k]}").json() for k in ("booking", "message"))
    assert booking["done"] == [booking["result"]] and booking["left"] == []
    assert message["done"] == ["Left a message: a colour appointment"]
    assert [(x["name"], x["wants"], x["status"]) for x in message["left"]] == [("Karan", "a colour appointment", "open")]


def test_what_was_only_tried_is_not_shown_as_done(app, world, db, settings, clock, salon):  # noqa: F811
    tried = play(db, settings, clock, *salon, ["Give me a refund"], [[Tool("give_refund", {"order": "1042"})], ["I can't do that."]])
    assert db.execute("SELECT decision FROM actions WHERE call_id = ?", (tried,)).fetchone()[0] == "blocked"
    assert client(app, "asha@example.com").get(f"/api/calls/{tried}").json()["done"] == []


def test_usage_is_shown_by_agent_and_by_week_and_never_as_money(app, day, db, settings, clock, salon):  # noqa: F811
    clock.forward(days=8)
    play(db, settings, clock, *salon, ["Hello"], [["Hi."]], seconds=125)
    usage = client(app, "asha@example.com").get("/api/usage").json()
    weeks = usage["weeks"]
    assert len(weeks) == 8 and [w["calls"] for w in weeks] == [0, 0, 0, 0, 0, 0, 3, 1]
    assert (weeks[-1]["starts"], weeks[-2]["starts"]) == ("2027-01-04", "2026-12-28")  # both Mondays
    assert weeks[-1]["minutes"] == 3 and weeks[0]["minutes"] == 0
    assert "cost" not in str(usage) and "$" not in str(usage)


def test_the_minutes_together_are_the_agents_minutes_added_up(app, world, db, settings, clock, salon):  # noqa: F811
    business, _ = salon
    leo = samples.add_support(db, business, clock())
    play(db, settings, clock, *salon, ["Hello"], [["Hi."]], seconds=5)
    play(db, settings, clock, business, leo, ["Hello"], [["Hi."]], seconds=5)
    usage = client(app, "asha@example.com").get("/api/usage").json()
    assert [a["minutes"] for a in usage["agents"]] == [2, 1] and usage["minutes"] == 3


# The second agent ------------------------------------------------------------------------------------

@pytest.fixture
def leo(db, clock, salon):
    db.execute("UPDATE businesses SET contact_name = 'Meera', contact_phone = '+919811112222' WHERE id = ?", (salon[0],))
    return salon[0], samples.add_support(db, salon[0], clock())


def test_leo_looks_after_orders_and_never_gives_refunds(db, leo):
    content = agents.read(db, *leo)
    assert (content.name, content.role) == ("Leo", "order support")
    assert content.actions == ["look_up_order", "open_ticket"] and any("refund" in limit.lower() for limit in content.limits)
    assert db.execute("SELECT status FROM versions WHERE id = ?", (leo[1],)).fetchone()[0] == "draft"  # it still has to pass its checks
    assert db.execute("SELECT count(*) FROM orders WHERE business_id = ?", (leo[0],)).fetchone()[0] >= 2
    assert samples.add_support(db, leo[0], None) == leo[1]  # a second time changes nothing


def test_a_refund_becomes_a_note_for_the_team_and_not_a_promise(db, settings, clock, leo):
    call = play(db, settings, clock, *leo, ["It's Karan. I want my money back for order 1042", "yes"], [[Tool("give_refund", {"order_number": "1042"})], [Tool("open_ticket", {"issue": "wants a refund for order 1042", "name": "Karan", "order_number": "1042"})]])
    assert [r[0] for r in db.execute("SELECT decision FROM actions WHERE call_id = ? ORDER BY id", (call,))] == ["blocked", "saved"]
    assert db.execute("SELECT wants FROM follow_ups WHERE call_id = ?", (call,)).fetchone()[0] == "wants a refund for order 1042"


def test_the_public_demo_still_reaches_the_salons_front_desk(db, clock):
    business, version = samples.public_salon(db, clock())
    assert samples.public_salon(db, clock()) == (business, version) and agents.read(db, business, version).name == "Maya"


def test_the_second_agent_uses_the_name_of_its_own_business(db, clock):
    samples.add_support(db, accounts.add_business(db, "Lakeside Salon", clock(), is_demo=True), clock())
    greeting, job = db.execute("SELECT json_extract(content, '$.greeting'), json_extract(content, '$.job_text') FROM versions ORDER BY id DESC").fetchone()
    assert "Lakeside Salon" in greeting + job and "Glow" not in greeting + job
    assert not db.execute("SELECT 1 FROM reviews").fetchone()  # so nobody has to check it
