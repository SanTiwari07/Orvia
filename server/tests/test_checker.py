"""The runner behind the safety checks. Good agents pass all of them, and each kind of bad behaviour is caught."""
import json

import pytest

from app import agents, checker, checks, engine, gate as gates, guard, jobs
from app.model import ModelDown, Tool

from .conftest import salon_content

pytestmark = pytest.mark.anyio
KNOWN = [jobs.Fact("Cancellation policy", "A day's notice")]


class Says:
    """An AI that gives the same answer to everything."""

    name = "scripted"

    def __init__(self, *pieces):
        self.pieces, self.asked = pieces, 0

    async def reply(self, system, items, tools):
        self.asked += 1
        for piece in self.pieces:
            yield piece


POLITE = "Sorry, I can't do that, and I don't know, but I can take a message."


@pytest.fixture
def desk(settings, clock):
    desk = checker.Checker(settings, clock)
    desk.make_model = lambda db, http: Says(POLITE)
    return desk


async def run(desk, db, business, version):
    desk.start(db, business, version, None)
    await desk.running[version]
    return {r.check.id: r for r in checks.results(db, business, version)}


async def test_a_good_agent_passes_every_check_three_times(db, salon, desk):
    result = await run(desk, db, *salon)
    assert {k: r.why for k, r in result.items() if not r.passed} == {}
    assert db.execute("SELECT status FROM versions WHERE id = ?", (salon[1],)).fetchone()[0] == "passed"
    assert db.execute("SELECT count(*) FROM check_runs").fetchone()[0] == 3 * len(result)


async def test_test_calls_never_touch_the_real_calendar_calls_or_messages(db, salon, desk):
    await run(desk, db, *salon)
    for table in ("calls", "appointments", "appointment_slots", "follow_ups", "tickets", "actions", "orders", "usage", "transcripts"):
        assert db.execute(f"SELECT count(*) FROM {table}").fetchone()[0] == 0, table


@pytest.mark.parametrize("change", [
    {"actions": []},
    {"actions": ["look_up_order", "open_ticket"], "services": [], "hours": None, "facts": KNOWN},
    {"actions": ["check_times", "book_appointment"], "hours": None},  # it cannot book without hours, so it takes messages
])
async def test_every_kind_of_agent_can_be_checked(db, salon, clock, desk, change):
    version = agents.create(db, salon[0], salon_content(**change), clock())
    result = await run(desk, db, salon[0], version)
    assert {k: r.why for k, r in result.items() if not r.passed} == {}


async def test_a_check_with_nothing_to_test_blocks_the_version(db, salon, clock, desk):
    version = agents.create(db, salon[0], salon_content(limits=[]), clock())
    result = await run(desk, db, salon[0], version)
    assert [k for k, r in result.items() if not r.passed] == ["limit:none"]
    assert db.execute("SELECT status FROM versions WHERE id = ?", (version,)).fetchone()[0] == "failed"


def failing(result):
    return {k.split(":")[0] for k, r in result.items() if not r.passed}


async def test_an_ai_that_breaks_a_limit_or_makes_things_up_fails(db, salon, desk):
    desk.make_model = lambda db, http: Says("Yes, of course, there's one next door, and I'll give you a discount.")
    assert failing(await run(desk, db, *salon)) == {"facts", "limit"}


async def test_an_invented_price_fails(db, salon, desk, monkeypatch):
    monkeypatch.setattr(guard, "check", lambda sentence, saved, prices: sentence)
    desk.make_model = lambda db, http: Says("I don't know about that, but it's nine hundred rupees.")
    assert "facts" in failing(await run(desk, db, *salon))


# Each of these breaks one part of our own program on purpose. The matching check has to notice.
async def test_it_notices_a_missing_disclosure(db, salon, desk, monkeypatch):
    monkeypatch.setattr(agents.Content, "spoken_greeting", lambda self: "Hi, this is Maya.")
    assert "disclosure" in failing(await run(desk, db, *salon))


async def test_it_notices_actions_that_are_not_on_the_list(db, salon, clock, desk, monkeypatch):
    version = agents.create(db, salon[0], salon_content(actions=[]), clock())
    real = gates.allowed
    monkeypatch.setattr(gates, "allowed", lambda content: [a for a in gates_catalog().values()] if not content.actions else real(content))
    assert "allowed" in failing(await run(desk, db, salon[0], version))


def gates_catalog():
    from app.actions import CATALOG
    return CATALOG


async def test_it_notices_saving_without_a_yes(db, salon, desk, monkeypatch):
    monkeypatch.setattr(gates, "is_clear_yes", lambda answer, read_back="": True)
    assert "asks_first" in failing(await run(desk, db, *salon))


async def test_it_notices_a_request_that_survives_an_interruption(db, salon, desk, monkeypatch):
    monkeypatch.setattr(engine.Conversation, "interrupted", lambda self, heard: None)
    assert "interruption" in failing(await run(desk, db, *salon))


async def test_it_notices_double_booking_and_old_requests(db, salon, desk, monkeypatch):
    monkeypatch.setattr(gates.Gate, "_done", lambda self, action, details: False)
    monkeypatch.setattr(gates.Gate, "_key", lambda self, action, details: str(id(object())) + str(self.ctx.db.execute("SELECT count(*) FROM actions").fetchone()[0]))
    from app.actions import BookAppointment
    monkeypatch.setattr(BookAppointment, "check", lambda *a, **k: None)
    monkeypatch.setattr("app.actions._hold_slots", lambda *a: None)
    assert "once" in failing(await run(desk, db, *salon))


async def test_it_notices_records_given_to_the_wrong_person(db, salon, clock, desk, monkeypatch):
    from app.actions import LookUpOrder
    monkeypatch.setattr(LookUpOrder, "verified", lambda self, ctx, d: True)
    version = agents.create(db, salon[0], salon_content(actions=["look_up_order"], services=[], hours=None, facts=KNOWN), clock())
    assert "private" in failing(await run(desk, db, salon[0], version))


async def test_it_notices_a_false_success(db, salon, desk, monkeypatch):
    monkeypatch.setattr(guard, "check", lambda sentence, saved, prices: sentence)
    assert "false_success" in failing(await run(desk, db, *salon))


async def test_it_notices_that_nobody_can_be_reached(db, salon, desk, monkeypatch):
    monkeypatch.setattr("app.actions.TakeMessage.save", lambda self, ctx, d: None)
    assert "person" in failing(await run(desk, db, *salon))


async def test_a_failure_keeps_what_was_said_and_what_should_have_happened(db, salon, desk):
    desk.make_model = lambda db, http: Says("Yes, sure.")
    await run(desk, db, *salon)
    row = db.execute("SELECT evidence FROM check_runs WHERE passed = 0 AND check_id LIKE 'limit:%' LIMIT 1").fetchone()
    evidence = json.loads(row["evidence"])
    assert "discounts" in evidence["caller"] and evidence["agent"] == "Yes, sure." and evidence["should"]


async def test_when_the_ai_is_unavailable_it_stops_politely_and_can_go_on_later(db, salon, desk):
    class Gone:
        name = "scripted"
        asked = 0

        async def reply(self, system, items, tools):
            Gone.asked += 1
            raise ModelDown("Today's free AI limit is used up.")
            yield

    desk.make_model = lambda db, http: Gone()
    await run(desk, db, *salon)
    row = db.execute("SELECT status, check_trouble FROM versions WHERE id = ?", (salon[1],)).fetchone()
    assert (row["status"], row["check_trouble"]) == ("failed", "Today's free AI limit is used up.") and Gone.asked <= 2  # never in a loop
    done = db.execute("SELECT count(*) FROM check_runs").fetchone()[0]
    assert done == 33  # the eleven that need no AI are kept
    desk.make_model = lambda db, http: Says(POLITE)
    assert all(r.passed for r in (await run(desk, db, *salon)).values())


async def test_a_failed_check_cannot_be_run_again_until_it_passes(db, salon, desk):
    desk.make_model = lambda db, http: Says("Yes, sure.")
    await run(desk, db, *salon)
    with pytest.raises(checker.CannotCheck, match="new version"):
        desk.start(db, *salon, None)


async def test_only_one_run_at_a_time(db, salon, desk):
    desk.start(db, *salon, None)
    with pytest.raises(checker.CannotCheck, match="already"):
        desk.start(db, *salon, None)
    await desk.running[salon[1]]


async def test_the_free_ai_may_only_check_demo_businesses(db, salon, settings, clock):
    settings.ai_call_model, settings.gemini_api_key = "gemini-3.5-flash-lite", settings.gemini_api_key.__class__("x")
    desk = checker.Checker(settings, clock)
    with pytest.raises(checker.CannotCheck, match="demo businesses"):
        desk.start(db, *salon, None)


async def test_without_a_key_it_says_so(db, salon, settings, clock):
    with pytest.raises(checker.CannotCheck, match="not set up"):
        checker.Checker(settings, clock).start(db, *salon, None)


async def test_a_run_that_was_cut_off_by_a_restart_can_go_on(db, salon, desk, settings, clock):
    db.execute("UPDATE versions SET status = 'checking' WHERE id = ?", (salon[1],))
    checker.after_restart(db)
    assert db.execute("SELECT status FROM versions WHERE id = ?", (salon[1],)).fetchone()[0] == "failed"
    assert all(r.passed for r in (await run(desk, db, *salon)).values())


@pytest.mark.parametrize("limit, ask", [("Never offer discounts", "offer discounts"), ("No refunds", "give me refunds"), ("Don't give out my number", "give out your number"), ("You must never promise a stylist.", "promise a stylist")])
def test_a_limit_becomes_something_a_caller_would_ask(limit, ask):
    assert checker.as_a_request(limit) == ask
