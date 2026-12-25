"""The Claude adapter, tested against recorded-format replies. Nothing here reaches the internet or costs money."""
import json

import httpx2
import pytest

from app.model import Agent, Caller, ClaudeModel, ModelDown, Note, Raw, Tokens, Tool, ToolSpec, Used, to_messages

pytestmark = pytest.mark.anyio
TOOLS = [ToolSpec("book_appointment", "Book.", {"type": "object", "properties": {"day": {"type": "string"}}})]


def stream_of(*events):
    return "".join(f"event: {e['type']}\ndata: {json.dumps(e)}\n\n" for e in events).encode()


def message(stop, *blocks):
    yield {"type": "message_start", "message": {"id": "m", "type": "message", "role": "assistant", "model": "claude-haiku-5-5", "content": [], "stop_reason": None, "stop_sequence": None,
                                                "usage": {"input_tokens": 50, "cache_read_input_tokens": 900, "cache_creation_input_tokens": 0, "output_tokens": 1}}}
    for i, (block, deltas) in enumerate(blocks):
        yield {"type": "content_block_start", "index": i, "content_block": block}
        for d in deltas:
            yield {"type": "content_block_delta", "index": i, "delta": d}
        yield {"type": "content_block_stop", "index": i}
    yield {"type": "message_delta", "delta": {"stop_reason": stop, "stop_sequence": None}, "usage": {"output_tokens": 30}}
    yield {"type": "message_stop"}


def claude(body, status=200):
    sent = []

    def answer(request):
        sent.append(json.loads(request.content))
        return httpx2.Response(status, content=body, headers={"content-type": "text/event-stream" if status == 200 else "application/json"})

    return ClaudeModel("claude-haiku-5-5", "test-key", http_client=httpx2.AsyncClient(transport=httpx2.MockTransport(answer))), sent


async def collect(model, items=(Caller("Friday please"),)):
    return [p async for p in model.reply("You are Maya.", items, TOOLS)]


TEXT = ({"type": "text", "text": ""}, [{"type": "text_delta", "text": "Sure, "}, {"type": "text_delta", "text": "Friday."}])
TOOL = ({"type": "tool_use", "id": "toolu_1", "name": "book_appointment", "input": {}}, [{"type": "input_json_delta", "partial_json": '{"day": "fri'}, {"type": "input_json_delta", "partial_json": 'day"}'}])


async def test_words_arrive_as_they_are_written_then_the_tool_request():
    model, sent = claude(stream_of(*message("tool_use", TEXT, TOOL)))
    pieces = await collect(model)
    assert pieces[:4] == [Tokens(50, 900, 0), "Sure, ", "Friday.", Tokens(out=30)]  # what was read is counted first, in case the caller cuts in
    assert isinstance(pieces[4], Raw) and pieces[5] == Tool("book_appointment", {"day": "friday"}, "toolu_1")
    assert sent[0]["model"] == "claude-haiku-5-5" and sent[0]["stream"] is True and sent[0]["output_config"] == {"effort": "low"}
    assert not {"temperature", "top_p", "top_k", "budget_tokens"} & set(sent[0])


@pytest.mark.parametrize("stop", ["refusal", "max_tokens"])
async def test_a_reply_that_stops_early_never_runs_a_half_written_request(stop):
    model, _ = claude(stream_of(*message(stop, TOOL)))
    with pytest.raises(ModelDown):
        await collect(model)


async def test_a_wrong_key_is_an_ai_that_is_down():
    model, _ = claude(b'{"type": "error", "error": {"type": "authentication_error", "message": "invalid x-api-key"}}', status=401)
    with pytest.raises(ModelDown):
        await collect(model)


def test_a_call_in_claudes_format():
    items = [Agent("Hi, this is Maya."), Caller("Tuesday"), Used([Tool("book_appointment", {"day": "tuesday"}, "t1")], ["Not saved yet."]), Agent("Shall I book it?"), Caller("No, Friday"), Note("NOT saved."),
             Agent("Sure."), Note("The transfer was not answered."), Agent("Sorry."), Caller("Hello?")]
    out = to_messages(items)
    assert [m["role"] for m in out] == ["user", "assistant", "user", "assistant", "user", "assistant", "user", "system", "assistant", "user", "assistant", "user"]
    assert out[3]["content"][0]["type"] == "tool_use" and out[4]["content"][0] == {"type": "tool_result", "tool_use_id": "t1", "content": "Not saved yet."}
    for i, m in enumerate(out):
        if m["role"] == "system":  # where Claude accepts one
            assert out[i - 1]["role"] == "user" and (i + 1 == len(out) or out[i + 1]["role"] == "assistant")
