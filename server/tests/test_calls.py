"""What is kept after a call, what it cost, and when new calls stop."""
import pytest

from app import calls, limits
from app.model import Tokens, Tool

pytestmark = pytest.mark.anyio
FRIDAY = {"service": "haircut", "day": "friday", "time": "11:00", "name": "Riya"}


def row(db, table="calls"):
    return db.execute(f"SELECT * FROM {table}").fetchone()


async def test_the_result_comes_from_what_was_saved(ring, db, clock):
    call = ring([[Tool("book_appointment", FRIDAY)]])
    await call.greet()
    await call.say("Haircut on Friday at eleven, it's Riya")
    await call.say("yes")
    clock.forward(seconds=102)
    call.session.finish()
    call.session.finish()  # twice is harmless
    assert (row(db)["outcome"], row(db)["result"]) == ("done", "Booked: haircut, Friday 1 January, 11 am, for Riya")
    assert row(db, "usage")["seconds"] == 102
    assert '"Haircut on Friday at eleven, it\'s Riya"' in row(db, "transcripts")["lines"]


async def test_a_booking_that_was_not_confirmed_is_not_in_the_result(ring, db):
    call = ring([[Tool("book_appointment", FRIDAY)]])
    await call.say("Haircut on Friday at eleven, it's Riya")
    call.session.finish()
    assert (row(db)["outcome"], row(db)["result"]) == ("answered", "Asked a question. Nothing was saved")
    assert [r["decision"] for r in db.execute("SELECT decision FROM actions")] == ["call ended"]


async def test_someone_who_wanted_a_person_and_hung_up_is_not_forgotten(ring, db):
    call = ring([])
    await call.say("I want to speak to a person")
    call.session.finish()
    assert row(db)["outcome"] == "message"
    assert (row(db, "follow_ups")["phone"], row(db, "follow_ups")["status"]) == ("+919812345678", "open")


async def test_ai_cost_is_kept_for_the_call_and_for_the_day(ring, db, clock):
    call = ring([[Tokens(fresh=1000, cache_read=10_000, cache_write=0, out=200), "Hi."]])
    call.session.model.name = "claude-haiku-5-5"
    await call.say("hello")
    call.session.finish()
    assert row(db, "usage")["ai_micros"] == 300  # 100 + 100 + 100
    assert limits.used(db, "ai_micros", clock()) == 300


async def test_the_daily_ai_limit_stops_the_next_call_but_not_this_one(ring, db, clock):
    call = ring([["Hi."]])
    limits.add(db, "ai_micros", 500_000, clock())
    assert await call.say("hello") == "Hi."
    with pytest.raises(limits.LimitReached, match="midnight, India time"):
        ring([])
    clock.forward(hours=15)  # past midnight in India
    ring([])


async def test_public_demo_limits_do_not_touch_judges(ring, db, clock):
    for _ in range(5):
        ring([], audience="demo", visitor="v1")
    with pytest.raises(limits.LimitReached, match="5 demo calls"):
        ring([], audience="demo", visitor="v1")
    ring([], audience="demo", visitor="v2")
    limits.add(db, "demo_seconds", 3600, clock())
    with pytest.raises(limits.LimitReached, match="resting"):
        ring([], audience="demo", visitor="v3")
    ring([], audience="judge")


async def test_demo_calls_are_shorter(ring):
    assert ring([]).session.longest.total_seconds() == 300
    assert ring([], audience="demo", visitor="v1").session.longest.total_seconds() == 180


async def test_conversations_are_deleted_after_the_set_time(ring, db, clock):
    ring([]).session.finish()
    assert calls.delete_old_transcripts(db, clock()) == 0
    clock.forward(days=31)
    assert calls.delete_old_transcripts(db, clock()) == 1
    assert row(db)  # the result stays
