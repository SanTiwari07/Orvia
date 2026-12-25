"""Free services: which AI may answer, for whom, and what happens before and at each limit. Nothing here reaches the internet."""
import json
from datetime import datetime, timedelta

import httpx2
import pytest
from pydantic import ValidationError

from app import accounts, agents, calls, free, limits
from app.db import stamp
from app.model import Agent, Caller, GeminiModel, ModelDown, Note, Raw, ScriptedModel, Tokens, Tool, ToolSpec, Used, to_steps
from app.settings import FREE_MODELS, SAFE_MODELS, Settings

from .conftest import IST, salon_content

pytestmark = pytest.mark.anyio
TOOLS = [ToolSpec("book_appointment", "Book.", {"type": "object", "properties": {"day": {"type": "string"}}})]


@pytest.fixture
def on_free(settings):
    """The settings everyone starts with: Gemini's free tier."""
    return settings.model_copy(update={"gemini_paid": False, "daily_ai_dollars": 0})


@pytest.fixture
def demo(db, clock):
    business = accounts.add_business(db, "Glow Hair Salon", clock(), is_demo=True)
    db.execute("UPDATE businesses SET status = 'approved' WHERE id = ?", (business,))
    return business, agents.create(db, business, salon_content(), clock())


def ring(db, settings, clock, who, channel="preview"):
    return calls.open_call(db, settings, business_id=who[0], version_id=who[1], channel=channel, now=clock())


# Which AI -------------------------------------------------------------------------------------------


def test_nothing_is_spent_unless_someone_changes_a_setting():
    s = Settings(_env_file=None)
    assert s.ai_call_model == "gemini-3.5-flash-lite" and s.ai_is_free and s.daily_ai_dollars == 0


def test_one_setting_swaps_the_ai(db, settings, clock):
    assert calls.make_model(settings.model_copy(update={"ai_call_model": "gemini-3.1-flash-lite"}), db, clock).name == "gemini-3.1-flash-lite"


def test_only_the_paid_tier_may_hear_real_businesses_and_it_never_answers_early(db, settings, on_free, clock):
    paid, not_paid = calls.make_model(settings, db, clock), calls.make_model(on_free, db, clock)
    assert not paid.read_by_others and not paid.has_room()  # an early answer may be thrown away, and this one costs money
    assert not_paid.read_by_others and not_paid.has_room()


def test_the_paid_tier_is_counted_and_the_free_one_costs_nothing(db, settings, on_free, clock, demo):
    spent = {}
    for kind in (settings, on_free):
        session = calls.CallSession(db, kind, ring(db, kind, clock, demo), calls.make_model(kind, db, clock), clock, can_transfer=False)
        session._count(Tokens(fresh=1000, cache_read=10_000, out=200))
        spent[kind.gemini_paid] = session.ai_micros
        session.finish()
    assert spent == {True: 1100, False: 0}


@pytest.mark.parametrize("name", ["gemini-4-carbon", "gemini-4-neon", "gemini-2.5-pro", "gpt-5", ""])
def test_a_model_that_is_not_free_or_not_known_is_refused(monkeypatch, name):
    monkeypatch.setenv("AI_CALL_MODEL", name or "x")
    with pytest.raises(ValidationError, match="AI_CALL_MODEL"):
        Settings(_env_file=None)


@pytest.mark.parametrize("name", FREE_MODELS)
def test_only_a_free_model_that_passed_the_safety_calls_can_answer(monkeypatch, name):
    monkeypatch.setenv("AI_CALL_MODEL", name)
    if name in SAFE_MODELS:
        assert Settings(_env_file=None).ai_call_model == name
    else:
        with pytest.raises(ValidationError, match="has not passed our safety calls"):
            Settings(_env_file=None)


def test_a_paid_ai_cannot_answer_while_the_paid_limit_is_nothing(db, settings, clock, demo):
    with pytest.raises(limits.LimitReached):
        ring(db, settings.model_copy(update={"daily_ai_dollars": 0}), clock, demo)


# Only made-up businesses ----------------------------------------------------------------------------


@pytest.mark.parametrize("channel", ["preview", "browser", "phone", "test"])
def test_a_real_business_cannot_use_the_free_ai(db, on_free, clock, salon, demo, channel):
    with pytest.raises(calls.NotAnswering, match="demo businesses"):
        ring(db, on_free, clock, salon, channel)
    assert ring(db, on_free, clock, demo, channel)["business_id"] == demo[0]


def test_the_free_ai_cannot_be_given_to_a_real_call_by_mistake(db, settings, on_free, clock, salon):
    call = ring(db, settings, clock, salon)  # opened while a paid model was set
    with pytest.raises(calls.NotAnswering):
        calls.CallSession(db, settings, call, calls.make_model(on_free, db, clock), clock, can_transfer=False)


# Counting and slowing down ----------------------------------------------------------------------------


@pytest.fixture
def budget(db, on_free, clock):
    """Requests that wait by moving the test clock."""
    waits = []

    async def sleep(seconds):
        waits.append(seconds)
        clock.forward(seconds=seconds)

    made = free.Requests(db, on_free.model_copy(update={"gemini_requests_a_minute": 10, "gemini_requests_a_day": 50}), clock, sleep)
    made.waits = waits
    return made


async def test_it_slows_down_before_the_limit_for_a_minute(budget):
    for _ in range(8):
        await budget.take()
    assert budget.waits == []
    await budget.take()
    assert len(budget.waits) == 1 and 0 < budget.waits[0] <= 2


async def test_it_never_sends_more_than_the_limit_for_a_minute(budget, db, clock):
    start, sent = clock(), 0
    while clock() - start < timedelta(minutes=3):
        try:
            await budget.take()
            sent += 1
        except free.NothingLeft as e:
            assert "a minute" in str(e)
            clock.forward(seconds=1)
    times = [datetime.fromisoformat(r["at"]) for r in db.execute("SELECT at FROM ai_requests ORDER BY at")]
    assert sent == len(times) >= 25
    assert all(sum(t <= u < t + timedelta(seconds=60) for u in times) <= 10 for t in times)
    assert max(budget.waits) <= free.LONGEST_WAIT  # a caller is listening


def fill(db, clock, count):
    db.executemany("INSERT INTO ai_requests (at) VALUES (?)", [(stamp(clock() - timedelta(minutes=5)),)] * count)


async def test_new_calls_stop_at_80_percent_so_calls_in_progress_can_finish(db, on_free, clock, demo, budget):
    budget.settings.gemini_requests_a_day = on_free.gemini_requests_a_day = 50
    fill(db, clock, 39)
    ring(db, on_free, clock, demo)
    fill(db, clock, 1)
    with pytest.raises(limits.LimitReached, match="AI limit"):
        ring(db, on_free, clock, demo)
    await budget.take()


async def test_the_day_ends_politely_and_starts_again_at_googles_midnight(db, clock, budget):
    fill(db, clock, 50)
    with pytest.raises(free.NothingLeft) as e:
        await budget.take()
    assert str(e.value) == "Today's AI limit is used up. Calls start again at 1:30 pm, India time."  # midnight in California, in winter
    clock.now = clock.now.replace(hour=13, minute=29)
    with pytest.raises(free.NothingLeft):
        await budget.take()
    clock.forward(minutes=2)
    await budget.take()


async def test_a_call_in_progress_says_so_and_takes_a_message(db, on_free, clock, demo, budget):
    session = calls.CallSession(db, on_free, ring(db, on_free, clock, demo), GeminiModel("gemini-helium", "k", None, budget), clock, can_transfer=False)
    fill(db, clock, 50)
    said = " ".join([o.text async for o in session.conversation.hear("Do you do beards?")])
    assert "pass it on word for word" in said and session.conversation.trouble.startswith("Today's AI limit is used up.")


# Google's answers ------------------------------------------------------------------------------------


def sse(*events):
    return ("".join(f"event: {e['event_type']}\ndata: {json.dumps(e)}\n\n" for e in events) + "event: done\ndata: [DONE]\n\n").encode()


def steps(*made, status="completed"):
    yield {"event_type": "interaction.created", "interaction": {"id": "v1", "status": "in_progress", "object": "interaction", "model": "gemini-helium"}}
    for i, (step, deltas) in enumerate(made):
        yield {"event_type": "step.start", "index": i, "step": step}
        for d in deltas:
            yield {"event_type": "step.delta", "index": i, "delta": d}
        yield {"event_type": "step.stop", "index": i}
    yield {"event_type": "interaction.completed", "interaction": {"id": "v1", "status": status, "usage": {"total_input_tokens": 900, "total_cached_tokens": 600, "total_output_tokens": 20, "total_thought_tokens": 5}}}


THOUGHT = ({"type": "thought"}, [{"type": "thought_signature", "signature": "abc="}])
WORDS = ({"type": "model_output"}, [{"type": "text", "text": "Sure, "}, {"type": "text", "text": "Friday."}])
CALL = ({"type": "function_call", "id": "c1", "name": "book_appointment", "arguments": {}}, [{"type": "arguments_delta", "arguments": '{"day": "fri'}, {"type": "arguments_delta", "arguments": 'day"}'}])


@pytest.fixture
def gemini(budget):
    def start(body=b"", status=200, name="gemini-3.5-flash-lite"):
        sent = []

        def answer(request):
            sent.append(request)
            return httpx2.Response(status, content=body)

        return GeminiModel(name, "a-secret-key", httpx2.AsyncClient(transport=httpx2.MockTransport(answer)), budget), sent

    return start


async def test_opening_the_line_early_sends_no_key_and_no_words_and_is_not_a_request(gemini, db):
    model, sent = gemini(b"not found", 404)
    await model.warm()
    assert [(r.method, str(r.url), r.content) for r in sent] == [("GET", "https://generativelanguage.googleapis.com/", b"")]
    assert "a-secret-key" not in str(sent[0].headers) and "x-goog-api-key" not in sent[0].headers
    assert db.execute("SELECT count(*) FROM ai_requests").fetchone()[0] == 0


async def test_no_internet_while_opening_the_line_is_not_a_fault(budget):
    def fail(request):
        raise httpx2.ConnectError("no internet")

    await GeminiModel("gemini-3.5-flash-lite", "k", httpx2.AsyncClient(transport=httpx2.MockTransport(fail)), budget).warm()


async def collect(model, items=(Caller("Friday please"),)):
    return [p async for p in model.reply("You are Maya.", list(items), TOOLS)]


async def test_words_arrive_as_they_are_written_then_the_tool_request(gemini, budget, db):
    model, sent = gemini(sse(*steps(THOUGHT, WORDS, CALL, status="requires_action")))
    pieces = await collect(model)
    assert pieces[:2] == ["Sure, ", "Friday."] and pieces[2] == Tokens(300, 600, 0, 25)
    assert pieces[3] == Raw([{"type": "thought", "signature": "abc="}, {"type": "model_output", "content": [{"type": "text", "text": "Sure, Friday."}]},
                             {"type": "function_call", "id": "c1", "name": "book_appointment", "arguments": {"day": "friday"}}])
    assert pieces[4] == Tool("book_appointment", {"day": "friday"}, "c1")
    assert db.execute("SELECT count(*) FROM ai_requests").fetchone()[0] == 1


async def test_what_google_is_sent(gemini):
    model, sent = gemini(sse(*steps(WORDS)))
    await collect(model)
    request, body = sent[0], json.loads(sent[0].content)
    assert str(request.url) == "https://generativelanguage.googleapis.com/v1beta/interactions" and request.headers["x-goog-api-key"] == "a-secret-key"
    assert body["store"] is False and body["stream"] is True and body["model"] == "gemini-3.5-flash-lite" and body["system_instruction"] == "You are Maya."
    assert body["generation_config"]["thinking_level"] == "minimal"
    assert body["tools"] == [{"type": "function", "name": "book_appointment", "description": "Book.", "parameters": TOOLS[0].schema}]
    assert "a-secret-key" not in request.content.decode() and "service_tier" not in body


def test_a_call_in_googles_format():
    raw = [{"type": "thought", "signature": "s"}, {"type": "function_call", "id": "c2", "name": "book_appointment", "arguments": {"day": "friday"}}]
    made = to_steps([Agent("Hi, this is Maya."), Caller("Tuesday"), Used([Tool("book_appointment", {"day": "tuesday"}, "c1")], ["Not saved yet."]), Agent("Shall I book it?"), Caller("No, Friday"), Note("NOT saved."),
                     Used([Tool("book_appointment", {"day": "friday"}, "c2")], ["Read back."], raw)])
    assert [s["type"] for s in made] == ["user_input", "model_output", "user_input", "model_output", "user_input", "thought", "function_call", "function_result"]
    text = lambda s: " ".join(c["text"] for c in s["content"])  # noqa: E731
    assert "Tuesday" in text(made[2]) and "Not saved yet." in text(made[2])  # older requests are told as notes, because their signatures are gone
    assert "NOT saved." in text(made[4]) and "not the caller" in text(made[4])
    assert made[-1] == {"type": "function_result", "call_id": "c2", "name": "book_appointment", "result": [{"type": "text", "text": "Read back."}]}


@pytest.mark.parametrize("body", [sse(*steps(CALL, status="incomplete")), sse(*steps(CALL, status="failed")), sse(*list(steps(CALL))[:-1]),
                                  sse({"event_type": "error", "error": {"code": "gateway_timeout", "message": "x"}}), b"data: {nonsense\n\n",
                                  sse(*steps(({"type": "function_call", "id": "c", "name": "book_appointment", "arguments": {}}, [{"type": "arguments_delta", "arguments": '{"day'}])))])
async def test_a_reply_that_breaks_off_never_runs_a_half_written_request(gemini, body):
    model, _ = gemini(body)
    with pytest.raises(ModelDown):
        await collect(model)


@pytest.mark.parametrize("status", [400, 401, 403, 500, 503])
async def test_a_refusal_is_an_ai_that_is_down_and_is_asked_only_once(gemini, status, caplog):
    model, sent = gemini(b'{"error": {"message": "a-secret-key"}}', status)
    with pytest.raises(ModelDown):
        await collect(model)
    assert len(sent) == 1 and "a-secret-key" not in caplog.text


async def test_when_google_says_the_limit_is_reached_we_stop_asking(gemini, clock, db, on_free, demo):
    model, sent = gemini(b"{}", 429)
    for _ in range(5):
        with pytest.raises(free.NothingLeft):
            await collect(model)
    assert len(sent) == 1
    with pytest.raises(limits.LimitReached, match="a minute"):
        ring(db, on_free, clock, demo)
    clock.forward(seconds=61)
    with pytest.raises(free.NothingLeft, match="1:30 pm"):  # it was more than a busy minute
        await collect(model)
    clock.forward(minutes=30)
    with pytest.raises(free.NothingLeft):
        await collect(model)
    assert len(sent) == 2
    clock.now = datetime(2026, 12, 28, 13, 31, tzinfo=IST)
    ring(db, on_free, clock, demo)


# Deepgram ------------------------------------------------------------------------------------------------


def test_speech_is_counted_in_time_characters_and_credit(db, on_free, clock, demo):
    session = calls.CallSession(db, on_free, ring(db, on_free, clock, demo), ScriptedModel([]), clock, can_transfer=False)
    session.listened(60)
    session.spoke(1000)
    assert limits.used(db, "listen_seconds", clock()) == 60 and limits.used(db, "voice_characters", clock()) == 1000
    assert free.credit_used(db) == pytest.approx(0.0091 + 0.045, abs=0.0001)
    clock.forward(days=3)
    session.listened(60)
    assert free.credit_used(db) == pytest.approx(0.0182 + 0.045, abs=0.0001)  # credit does not come back each day
    session.finish()
    assert db.execute("SELECT speech_micros FROM usage").fetchone()[0] == pytest.approx(63_200, abs=100)


@pytest.mark.parametrize(("kind", "amount", "words"), [("listen_seconds", 3600, "midnight, India time"), ("voice_characters", 30_000, "midnight, India time"), ("speech_micros", 180_000_000, "free speech credit")])
def test_preview_calls_stop_at_each_speech_limit(db, on_free, clock, demo, kind, amount, words):
    limits.add(db, kind, amount - 1, clock())
    ring(db, on_free, clock, demo)
    limits.add(db, kind, 1, clock())
    with pytest.raises(limits.LimitReached, match=words):
        ring(db, on_free, clock, demo)
    ring(db, on_free, clock, demo, "test")  # needs no speech


def test_when_deepgram_says_no_we_stop_asking(db, on_free, clock, demo):
    free.speech_refused(db, 429, clock())
    with pytest.raises(limits.LimitReached, match="a minute"):
        ring(db, on_free, clock, demo)
    clock.forward(seconds=61)
    ring(db, on_free, clock, demo)
    free.speech_refused(db, 402, clock())
    clock.forward(hours=20)
    with pytest.raises(limits.LimitReached, match="free speech credit"):
        ring(db, on_free, clock, demo)
