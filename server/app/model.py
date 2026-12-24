"""The AI behind a small interface, so it can be swapped. Tests use a scripted stand-in that costs nothing."""
import logging
from collections.abc import AsyncIterator, Sequence
from dataclasses import dataclass, field
from typing import Any, Protocol

import anthropic

log = logging.getLogger(__name__)


# What a conversation is made of
@dataclass(frozen=True)
class Caller:
    text: str


@dataclass(frozen=True)
class Agent:
    text: str


@dataclass(frozen=True)
class Note:
    """Something the system knows, such as "that booking was not saved"."""

    text: str


@dataclass(frozen=True)
class Tool:
    name: str
    given: dict
    id: str = "t1"


@dataclass(frozen=True)
class Used:
    """Tools the AI asked for, and what the system answered."""

    calls: list[Tool]
    answers: list[str]
    raw: Any = field(default=None, compare=False)  # the provider's own copy, only needed until the turn ends


Item = Caller | Agent | Note | Used


# What the AI sends back
@dataclass(frozen=True)
class Tokens:
    fresh: int = 0
    cache_read: int = 0
    cache_write: int = 0
    out: int = 0


@dataclass(frozen=True)
class Raw:
    content: Any


Piece = str | Tool | Tokens | Raw


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    schema: dict


class ModelDown(Exception):
    """The AI could not answer."""


class Model(Protocol):
    name: str

    def reply(self, system: str, items: Sequence[Item], tools: Sequence[ToolSpec]) -> AsyncIterator[Piece]: ...


class Down:
    """In a script: the AI fails here."""


class ScriptedModel:
    """Says exactly what a test tells it to, one entry for each time it is asked."""

    name = "scripted"

    def __init__(self, script: Sequence[Sequence[Piece] | Down]) -> None:
        self.script = list(script)
        self.seen: list[list[Item]] = []
        self.systems: list[str] = []
        self.tools: list[list[str]] = []

    async def reply(self, system, items, tools):
        self.seen.append(list(items))
        self.systems.append(system)
        self.tools.append([t.name for t in tools])
        if not self.script:
            raise AssertionError(f"The AI was asked for something this script does not cover, after: {items[-1]}")
        entry = self.script.pop(0)
        if isinstance(entry, Down):
            raise ModelDown
        for piece in entry:
            yield piece


def to_messages(items: Sequence[Item]) -> list[dict]:
    """Turns our conversation into Claude's format.

    Claude needs the caller first, and accepts a system note only straight after a caller's turn
    and before its own. Notes that fall anywhere else are folded into the next caller turn.
    """
    messages: list[dict] = [{"role": "user", "content": [{"type": "text", "text": "(The call has connected.)"}]}]

    def user(blocks: list[dict]) -> None:
        if messages[-1]["role"] == "user":
            messages[-1]["content"] += blocks
        else:
            messages.append({"role": "user", "content": blocks})

    for i, item in enumerate(items):
        match item:
            case Caller(text):
                user([{"type": "text", "text": text}])
            case Agent(text):
                if messages[-1]["role"] == "assistant":
                    messages[-1]["content"] = [*messages[-1]["content"], {"type": "text", "text": text}]
                else:
                    messages.append({"role": "assistant", "content": [{"type": "text", "text": text}]})
            case Note(text):
                after_caller = i > 0 and isinstance(items[i - 1], Caller)
                before_agent = i + 1 == len(items) or isinstance(items[i + 1], Agent | Used)
                if after_caller and before_agent:
                    messages.append({"role": "system", "content": f"From the booking system: {text}"})
                else:
                    user([{"type": "text", "text": f"(From the system, not the caller: {text})"}])
            case Used(calls, answers, raw):
                messages.append({"role": "assistant", "content": raw or [{"type": "tool_use", "id": c.id, "name": c.name, "input": c.given} for c in calls]})
                messages.append({"role": "user", "content": [{"type": "tool_result", "tool_use_id": c.id, "content": a} for c, a in zip(calls, answers, strict=True)]})
    return messages


class ClaudeModel:
    """Claude, streamed, so the first sentence can be spoken before the reply is finished."""

    MAX_TOKENS = 1024  # short spoken replies, with room for a little thinking first

    def __init__(self, name: str, api_key: str, **options: Any) -> None:
        self.name = name
        self._client = anthropic.AsyncAnthropic(api_key=api_key, base_url="https://api.anthropic.com", timeout=15, max_retries=1, **options)

    async def reply(self, system, items, tools):
        used = Tokens()
        try:
            async with self._client.messages.stream(
                model=self.name,
                max_tokens=self.MAX_TOKENS,
                output_config={"effort": "low"},  # a caller is waiting, so think as little as possible
                system=[{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
                tools=[{"name": t.name, "description": t.description, "input_schema": t.schema} for t in tools],
                messages=to_messages(items),
            ) as stream:
                async for event in stream:
                    if event.type == "message_start":
                        u = event.message.usage
                        yield Tokens(u.input_tokens, u.cache_read_input_tokens or 0, u.cache_creation_input_tokens or 0)  # counted now, in case the caller cuts in
                    elif event.type == "message_delta":
                        used = Tokens(out=event.usage.output_tokens)
                    elif event.type == "text":
                        yield event.text
                final = await stream.get_final_message()
        except (anthropic.APIError, ValueError) as e:  # ValueError: a tool request that is not valid JSON
            log.warning("The AI did not answer: %s", type(e).__name__)
            yield used
            raise ModelDown from e
        yield used
        if final.stop_reason in ("refusal", "max_tokens"):
            log.warning("The AI stopped early: %s", final.stop_reason)
            raise ModelDown
        calls = [b for b in final.content if b.type == "tool_use"]
        if calls:
            yield Raw([b.model_dump(exclude_none=True) for b in final.content])
            for b in calls:
                yield Tool(b.name, dict(b.input), b.id)
